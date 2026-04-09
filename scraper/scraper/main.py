"""Scraper worker entry point. Runs on a schedule or on-demand."""

import asyncio
import logging
import os
import sys

import asyncpg

from scraper.crawler import CrawlResult, download_pdf, search_game
from scraper.ingestion import get_or_create_game, get_or_create_version, ingest_chunks
from scraper.pdf_extractor import extract_from_pdf

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://user:password@localhost:5432/boardgames")
SCRAPER_INTERVAL_HOURS = int(os.getenv("SCRAPER_INTERVAL_HOURS", "24"))

# Default games to scrape on first run
DEFAULT_GAMES = [
    "Catan",
    "Root",
    "Wingspan",
    "Ticket to Ride",
    "Azul",
    "7 Wonders",
    "Pandemic",
    "Terraforming Mars",
]


async def process_game(game_name: str) -> int:
    logger.info("=== Processing game: %s ===", game_name)

    crawl_result = await search_game(game_name)
    if crawl_result.errors:
        for err in crawl_result.errors:
            logger.warning("Crawl error: %s", err)

    if not crawl_result.rules:
        logger.warning("No PDFs found for %s", game_name)
        return 0

    conn = await asyncpg.connect(DATABASE_URL)
    total_chunks = 0

    try:
        game_id = await get_or_create_game(conn, game_name)

        for rule in crawl_result.rules:
            try:
                pdf_path = await download_pdf(rule)

                version_id = await get_or_create_version(
                    conn,
                    game_id=game_id,
                    version_label=rule.version_label,
                    language=rule.language,
                    edition_year=rule.edition_year,
                    pdf_url=rule.pdf_url,
                    pdf_local_path=pdf_path,
                )

                chunks = extract_from_pdf(pdf_path)
                count = await ingest_chunks(version_id, chunks)
                total_chunks += count

            except Exception as e:
                logger.error("Failed to process %s: %s", rule.pdf_url, e)

    finally:
        await conn.close()

    logger.info("Finished %s: %d total chunks ingested", game_name, total_chunks)
    return total_chunks


async def run_scraper(games: list[str] | None = None):
    game_list = games or DEFAULT_GAMES
    logger.info("Starting scraper for %d games", len(game_list))

    for game_name in game_list:
        try:
            await process_game(game_name)
        except Exception as e:
            logger.error("Failed to process %s: %s", game_name, e)

    logger.info("Scraper run complete")


async def run_scheduled():
    while True:
        await run_scraper()
        logger.info("Sleeping for %d hours", SCRAPER_INTERVAL_HOURS)
        await asyncio.sleep(SCRAPER_INTERVAL_HOURS * 3600)


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "--once":
        games = sys.argv[2:] if len(sys.argv) > 2 else None
        asyncio.run(run_scraper(games))
    else:
        asyncio.run(run_scheduled())


if __name__ == "__main__":
    main()
