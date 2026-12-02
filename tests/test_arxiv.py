import asyncio
from unittest.mock import AsyncMock, patch

import httpx
import pytest

from arxiv_morning_brew.services.arxiv import (
    fetch_categories,
    parse_atom,
    search_category_with_retry,
)

SAMPLE_ATOM = """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <entry>
    <id>http://arxiv.org/abs/2501.12345v1</id>
    <title>Sample Paper Title</title>
    <summary>This is a sample abstract.</summary>
    <author><name>Alice Example</name></author>
    <published>2025-01-15T10:00:00Z</published>
    <category term="quant-ph"/>
  </entry>
</feed>
"""

SAMPLE_ATOM_MULTI = """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <entry>
    <id>http://arxiv.org/abs/2501.12345v1</id>
    <title>Sample Paper Title</title>
    <summary>This is a sample abstract.</summary>
    <author><name>Alice Example</name></author>
    <published>2025-01-15T10:00:00Z</published>
    <category term="quant-ph"/>
  </entry>
  <entry>
    <id>http://arxiv.org/abs/2501.67890v1</id>
    <title>Second Paper Title</title>
    <summary>Another abstract.</summary>
    <author><name>Bob Example</name></author>
    <published>2025-01-16T10:00:00Z</published>
    <category term="cs.AI"/>
  </entry>
</feed>
"""

SAMPLE_ATOM_MISSING_SUMMARY = """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <entry>
    <id>http://arxiv.org/abs/2501.12345v1</id>
    <title>Sample Paper Title</title>
    <author><name>Alice Example</name></author>
    <published>2025-01-15T10:00:00Z</published>
  </entry>
</feed>
"""


def test_parse_atom():
    papers = parse_atom(SAMPLE_ATOM)
    assert len(papers) == 1
    assert papers[0].arxiv_id == "2501.12345v1"
    assert papers[0].title == "Sample Paper Title"
    assert "quant-ph" in papers[0].categories


def test_parse_atom_empty_feed():
    assert parse_atom('<feed xmlns="http://www.w3.org/2005/Atom"></feed>') == []


def test_parse_atom_multiple_entries():
    papers = parse_atom(SAMPLE_ATOM_MULTI)
    assert len(papers) == 2
    assert papers[0].arxiv_id != papers[1].arxiv_id
    assert papers[0].arxiv_id == "2501.12345v1"
    assert papers[1].arxiv_id == "2501.67890v1"


def test_parse_atom_malformed_entry_raises():
    with pytest.raises(ValueError, match="missing <summary>"):
        parse_atom(SAMPLE_ATOM_MISSING_SUMMARY)


@pytest.mark.asyncio
async def test_fetch_categories_rate_limit():
    with patch("arxiv_morning_brew.services.arxiv.search_category", new_callable=AsyncMock) as mock:
        mock.return_value = []
        await fetch_categories(["quant-ph", "cs.AI"], delay_seconds=0.1)
        assert mock.call_count == 2


@pytest.mark.asyncio
async def test_fetch_categories_serialized():
    active = 0
    max_active = 0

    async def fake_search(client, category, max_results=50):
        nonlocal active, max_active
        active += 1
        max_active = max(max_active, active)
        await asyncio.sleep(0.05)
        active -= 1
        return []

    with patch("arxiv_morning_brew.services.arxiv.search_category", side_effect=fake_search):
        await fetch_categories(["a", "b", "c"], delay_seconds=0.01)
    assert max_active == 1


@pytest.mark.asyncio
async def test_fetch_categories_error_isolation():
    async def fake_search(client, category, max_results=50):
        if category == "broken":
            # 400 is non-retryable -> propagates immediately (no backoff sleep)
            raise httpx.HTTPStatusError(
                "400 Bad Request",
                request=httpx.Request("GET", "https://export.arxiv.org/api/query"),
                response=httpx.Response(400),
            )
        return []

    with patch("arxiv_morning_brew.services.arxiv.search_category", side_effect=fake_search):
        results = await fetch_categories(["broken", "ok"], delay_seconds=0.01)
    assert set(results) == {"broken", "ok"}
    assert results["broken"] == []
    assert results["ok"] == []


@pytest.mark.asyncio
async def test_search_category_retry_then_success(httpx_mock):
    # Note: search_category appends query params, so match any request.
    httpx_mock.add_response(status_code=429, text="rate limited")
    httpx_mock.add_response(text=SAMPLE_ATOM)

    async with httpx.AsyncClient() as client:
        papers = await search_category_with_retry(client, "quant-ph", retries=2)
    assert len(papers) == 1


@pytest.mark.asyncio
async def test_search_category_no_retry_on_400(httpx_mock):
    httpx_mock.add_response(status_code=400)

    async with httpx.AsyncClient() as client:
        with pytest.raises(httpx.HTTPStatusError):
            await search_category_with_retry(client, "quant-ph", retries=2)


def test_parse_atom_author_without_name_skipped():
    xml = """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <entry>
    <id>http://arxiv.org/abs/2501.12345v1</id>
    <title>Sample Paper Title</title>
    <summary>This is a sample abstract.</summary>
    <author><name>Alice Example</name></author>
    <author></author>
    <published>2025-01-15T10:00:00Z</published>
    <category term="quant-ph"/>
  </entry>
</feed>
"""
    papers = parse_atom(xml)
    assert papers[0].authors == ["Alice Example"]


def test_parse_atom_category_without_term_filtered():
    xml = """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <entry>
    <id>http://arxiv.org/abs/2501.12345v1</id>
    <title>Sample Paper Title</title>
    <summary>This is a sample abstract.</summary>
    <author><name>Alice Example</name></author>
    <published>2025-01-15T10:00:00Z</published>
    <category/>
    <category term="quant-ph"/>
  </entry>
</feed>
"""
    papers = parse_atom(xml)
    assert papers[0].categories == ["quant-ph"]
