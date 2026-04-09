"""Crawl 1jour-1jeu.com to discover game rule PDFs using Playwright."""

import asyncio
import logging
import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urljoin

from playwright.async_api import async_playwright

logger = logging.getLogger(__name__)

BASE_URL = os.getenv("SCRAPER_BASE_URL", "https://www.1jour-1jeu.com")
DATA_DIR = Path(os.getenv("SCRAPER_DATA_DIR", "data/pdfs"))


@dataclass
class DiscoveredRule:
    game_name: str
    pdf_url: str
    language: str = "fr"
    edition_year: int | None = None
    version_label: str = "Base Game"
    local_path: str | None = None


@dataclass
class CrawlResult:
    rules: list[DiscoveredRule] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)


async def search_game(game_name: str) -> CrawlResult:
    result = CrawlResult()
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=True)
        page = await browser.new_page()

        try:
            search_url = f"{BASE_URL}/?s={game_name.replace(' ', '+')}"
            logger.info("Searching: %s", search_url)
            await page.goto(search_url, wait_until="domcontentloaded", timeout=30000)

            game_links = await page.query_selector_all("article a[href*='regle']")
            if not game_links:
                game_links = await page.query_selector_all("article a")

            visited: set[str] = set()
            for link in game_links[:10]:
                href = await link.get_attribute("href")
                if not href or href in visited:
                    continue
                visited.add(href)

                try:
                    await page.goto(href, wait_until="domcontentloaded", timeout=30000)
                    await _extract_pdfs_from_page(page, href, game_name, result)
                except Exception as e:
                    result.errors.append(f"Error visiting {href}: {e}")

        except Exception as e:
            result.errors.append(f"Search failed: {e}")
        finally:
            await browser.close()

    return result


async def _extract_pdfs_from_page(page, page_url: str, game_name: str, result: CrawlResult):
    pdf_links = await page.query_selector_all("a[href$='.pdf']")

    for pdf_link in pdf_links:
        href = await pdf_link.get_attribute("href")
        if not href:
            continue

        pdf_url = urljoin(page_url, href)
        link_text = (await pdf_link.inner_text()).strip().lower()

        language = "en" if any(w in link_text for w in ["english", "anglais", "en"]) else "fr"

        year_match = re.search(r"20\d{2}", link_text)
        edition_year = int(year_match.group()) if year_match else None

        version_label = "Base Game"
        if any(w in link_text for w in ["extension", "expansion", "ext"]):
            version_label = link_text.title()

        rule = DiscoveredRule(
            game_name=game_name,
            pdf_url=pdf_url,
            language=language,
            edition_year=edition_year,
            version_label=version_label,
        )
        result.rules.append(rule)
        logger.info("Found PDF: %s (%s, %s)", pdf_url, language, version_label)


async def download_pdf(rule: DiscoveredRule) -> str:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    safe_name = re.sub(r"[^\w\-.]", "_", rule.game_name.lower())
    filename = f"{safe_name}_{rule.language}_{rule.version_label.replace(' ', '_')}.pdf"
    filepath = DATA_DIR / filename

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=True)
        page = await browser.new_page()

        try:
            response = await page.request.get(rule.pdf_url)
            body = await response.body()
            filepath.write_bytes(body)
            rule.local_path = str(filepath)
            logger.info("Downloaded: %s -> %s", rule.pdf_url, filepath)
        finally:
            await browser.close()

    return str(filepath)
