import asyncio
import datetime
import logging
import xml.etree.ElementTree as ET
from dataclasses import dataclass

import httpx

logger = logging.getLogger(__name__)

ARXIV_API_URL = "https://export.arxiv.org/api/query"

NS = {"a": "http://www.w3.org/2005/Atom"}


@dataclass
class ArxivPaper:
    arxiv_id: str
    title: str
    authors: list[str]
    abstract: str
    pdf_url: str
    published_date: datetime.datetime
    categories: list[str]


def parse_atom(xml_text: str) -> list[ArxivPaper]:
    root = ET.fromstring(xml_text)
    papers: list[ArxivPaper] = []
    for entry in root.findall("a:entry", NS):
        id_elem = entry.find("a:id", NS)
        if id_elem is None or not id_elem.text:
            raise ValueError("Malformed Atom entry: missing <id>")
        id_text = id_elem.text.strip()
        arxiv_id = id_text.split("/abs/")[-1]

        title_elem = entry.find("a:title", NS)
        if title_elem is None or not title_elem.text:
            raise ValueError("Malformed Atom entry: missing <title>")
        title = title_elem.text.strip().replace("\n", " ")

        authors = []
        for author_elem in entry.findall("a:author", NS):
            name_elem = author_elem.find("a:name", NS)
            if name_elem is not None and name_elem.text:
                authors.append(name_elem.text.strip())

        summary_elem = entry.find("a:summary", NS)
        if summary_elem is None or not summary_elem.text:
            raise ValueError("Malformed Atom entry: missing <summary>")
        abstract = summary_elem.text.strip()

        pdf_url = f"https://arxiv.org/pdf/{arxiv_id}"

        published_elem = entry.find("a:published", NS)
        if published_elem is None or not published_elem.text:
            raise ValueError("Malformed Atom entry: missing <published>")
        published = published_elem.text.strip()

        categories: list[str] = []
        for cat_elem in entry.findall("a:category", NS):
            term = cat_elem.get("term")
            if term:
                categories.append(term)
        papers.append(
            ArxivPaper(
                arxiv_id=arxiv_id,
                title=title,
                authors=authors,
                abstract=abstract,
                pdf_url=pdf_url,
                published_date=datetime.datetime.fromisoformat(published.replace("Z", "+00:00")),
                categories=categories,
            )
        )
    return papers


async def search_category(
    client: httpx.AsyncClient, category: str, max_results: int = 50
) -> list[ArxivPaper]:
    params: dict[str, str | int] = {
        "search_query": f"cat:{category}",
        "sortBy": "submittedDate",
        "sortOrder": "descending",
        "max_results": max_results,
    }
    resp = await client.get(ARXIV_API_URL, params=params)
    resp.raise_for_status()
    return parse_atom(resp.text)


RETRYABLE_STATUS = (429, 500, 502, 503)


async def search_category_with_retry(
    client: httpx.AsyncClient,
    category: str,
    max_results: int = 50,
    retries: int = 3,
) -> list[ArxivPaper]:
    """Fetch a category, retrying transient arXiv errors with backoff.

    arXiv's API guidelines ask for at least 3s between requests and
    exponential backoff on 429; we honour ``Retry-After`` when present.
    """
    for attempt in range(retries + 1):
        try:
            return await search_category(client, category, max_results)
        except httpx.HTTPStatusError as exc:
            if attempt >= retries or exc.response.status_code not in RETRYABLE_STATUS:
                raise
            backoff = 3 * (2**attempt)  # 3s, 6s, 12s
            retry_after = exc.response.headers.get("Retry-After")
            if retry_after:
                try:
                    backoff = max(backoff, int(retry_after))
                except ValueError:
                    pass
            logger.warning(
                "arXiv %s for %s (attempt %d/%d); backing off %.0fs",
                exc.response.status_code,
                category,
                attempt + 1,
                retries,
                backoff,
            )
            await asyncio.sleep(backoff)
    return []


async def fetch_categories(
    categories: list[str],
    max_results: int = 50,
    delay_seconds: float = 3.5,
) -> dict[str, list[ArxivPaper]]:
    results: dict[str, list[ArxivPaper]] = {}
    semaphore = asyncio.Semaphore(1)

    async def fetch_one(category: str) -> None:
        async with semaphore:
            # arXiv API guidelines: identify your client with a descriptive UA.
            async with httpx.AsyncClient(
                timeout=60.0,
                headers={
                    "User-Agent": (
                        "arxiv-morning-brew/0.1 (https://github.com/brunomq/arxiv-morning-brew)"
                    )
                },
            ) as client:
                try:
                    results[category] = await search_category_with_retry(
                        client, category, max_results
                    )
                except Exception:
                    logger.exception("Failed to fetch category %s", category)
                    results[category] = []
                await asyncio.sleep(delay_seconds)

    await asyncio.gather(*(fetch_one(c) for c in categories))
    return results
