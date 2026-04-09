import openai
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.models.database import RuleChunk

settings = get_settings()
_client = openai.AsyncOpenAI(api_key=settings.openai_api_key)


async def embed_text(content: str) -> list[float]:
    response = await _client.embeddings.create(
        input=content,
        model=settings.embedding_model,
    )
    return response.data[0].embedding


async def search_chunks(
    db: AsyncSession,
    query: str,
    version_id: int | None = None,
    game_id: int | None = None,
    top_k: int = 5,
) -> list[RuleChunk]:
    query_embedding = await embed_text(query)
    embedding_literal = f"[{','.join(str(v) for v in query_embedding)}]"

    filters = []
    params: dict = {}
    if version_id is not None:
        filters.append("rc.version_id = :version_id")
        params["version_id"] = version_id
    elif game_id is not None:
        filters.append(
            "rc.version_id IN (SELECT id FROM game_versions WHERE game_id = :game_id)"
        )
        params["game_id"] = game_id

    where_clause = ("WHERE " + " AND ".join(filters)) if filters else ""

    sql = text(f"""
        SELECT rc.id, rc.version_id, rc.page_number, rc.section_title,
               rc.content, rc.image_path,
               rc.embedding <=> '{embedding_literal}'::vector AS distance
        FROM rule_chunks rc
        {where_clause}
        ORDER BY distance ASC
        LIMIT :top_k
    """)
    params["top_k"] = top_k

    result = await db.execute(sql, params)
    rows = result.fetchall()

    chunks = []
    for row in rows:
        chunk = RuleChunk(
            id=row.id,
            version_id=row.version_id,
            page_number=row.page_number,
            section_title=row.section_title,
            content=row.content,
            image_path=row.image_path,
        )
        chunks.append(chunk)
    return chunks


async def store_chunk_embedding(db: AsyncSession, chunk: RuleChunk) -> None:
    embedding = await embed_text(chunk.content)
    chunk.embedding = embedding  # type: ignore[assignment]
    db.add(chunk)
    await db.commit()
