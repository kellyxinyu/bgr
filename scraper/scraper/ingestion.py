"""Ingest extracted chunks into the database with vector embeddings."""

import logging
import os
import re

import asyncpg
import openai

logger = logging.getLogger(__name__)

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://user:password@localhost:5432/boardgames")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")

_client = openai.AsyncOpenAI(api_key=OPENAI_API_KEY)


async def embed_text(content: str) -> list[float]:
    response = await _client.embeddings.create(input=content, model=EMBEDDING_MODEL)
    return response.data[0].embedding


async def get_or_create_game(conn: asyncpg.Connection, game_name: str, source_url: str | None = None) -> int:
    slug = re.sub(r"[^\w]+", "-", game_name.lower()).strip("-")

    row = await conn.fetchrow("SELECT id FROM games WHERE slug = $1", slug)
    if row:
        return row["id"]

    row = await conn.fetchrow(
        "INSERT INTO games (name, slug, source_url) VALUES ($1, $2, $3) RETURNING id",
        game_name, slug, source_url,
    )
    return row["id"]


async def get_or_create_version(
    conn: asyncpg.Connection,
    game_id: int,
    version_label: str,
    language: str = "en",
    edition_year: int | None = None,
    pdf_url: str | None = None,
    pdf_local_path: str | None = None,
) -> int:
    row = await conn.fetchrow(
        "SELECT id FROM game_versions WHERE game_id = $1 AND version_label = $2 AND language = $3",
        game_id, version_label, language,
    )
    if row:
        return row["id"]

    row = await conn.fetchrow(
        """INSERT INTO game_versions (game_id, version_label, language, edition_year, pdf_url, pdf_local_path)
           VALUES ($1, $2, $3, $4, $5, $6) RETURNING id""",
        game_id, version_label, language, edition_year, pdf_url, pdf_local_path,
    )
    return row["id"]


async def ingest_chunks(
    version_id: int,
    chunks: list,  # list[ExtractedChunk]
) -> int:
    conn = await asyncpg.connect(DATABASE_URL)

    try:
        # Clear old chunks for this version
        await conn.execute("DELETE FROM rule_chunks WHERE version_id = $1", version_id)

        count = 0
        for chunk in chunks:
            embedding = await embed_text(chunk.content)
            embedding_str = "[" + ",".join(str(v) for v in embedding) + "]"

            await conn.execute(
                """INSERT INTO rule_chunks (version_id, page_number, section_title, content, image_path, embedding)
                   VALUES ($1, $2, $3, $4, $5, $6::vector)""",
                version_id,
                chunk.page_number,
                chunk.section_title,
                chunk.content,
                chunk.image_path,
                embedding_str,
            )
            count += 1
            if count % 20 == 0:
                logger.info("Ingested %d/%d chunks", count, len(chunks))

        logger.info("Ingestion complete: %d chunks for version_id=%d", count, version_id)
        return count
    finally:
        await conn.close()
