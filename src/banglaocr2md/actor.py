"""Apify Actor entry point: PDF URLs in, Markdown out, billed per page.

Run on the Apify platform with `python -m banglaocr2md.actor`.

Pay-per-event pricing uses two custom events, charged after each page is
finished so a run that stops early never bills for unfinished work:

- ``digital-page``: a page read straight from its text layer (cheap).
- ``scanned-page``: a page rasterized and OCR'd with Tesseract (CPU heavy).
"""

from __future__ import annotations

import asyncio
import os
import tempfile
import time
from typing import Any
from urllib.parse import urlparse

import httpx
import pypdfium2 as pdfium
from apify import Actor

from banglaocr2md.markdown.builder import build_markdown
from banglaocr2md.models import Document, Page
from banglaocr2md.pipeline import ConvertOptions, iter_pages

MAX_PDF_BYTES = 200 * 1024 * 1024
EVENT_DIGITAL = "digital-page"
EVENT_SCANNED = "scanned-page"


def _collect_urls(actor_input: dict[str, Any]) -> list[str]:
    urls: list[str] = []
    for source in actor_input.get("pdfUrls") or []:
        url = source.get("url") if isinstance(source, dict) else source
        if isinstance(url, str) and url.strip():
            urls.append(url.strip())
    uploaded = actor_input.get("pdfFile")
    if isinstance(uploaded, str) and uploaded.strip():
        urls.append(uploaded.strip())
    return urls


def _apify_hosts() -> set[str]:
    """Hosts of the Apify API, where uploaded files live in private storage."""
    hosts = {"api.apify.com"}
    for var in ("APIFY_API_BASE_URL", "APIFY_API_PUBLIC_BASE_URL"):
        host = urlparse(os.environ.get(var, "")).hostname
        if host:
            hosts.add(host)
    return hosts


def _auth_headers(url: str) -> dict[str, str]:
    """Send the run's own token, but only to the Apify API.

    A file uploaded through the input form is stored in a private key-value
    store, so downloading it without the token gives 403 Forbidden. The token
    never goes to any other host; httpx also drops it on a redirect to another
    host.
    """
    token = os.environ.get("APIFY_TOKEN")
    if token and urlparse(url).hostname in _apify_hosts():
        return {"Authorization": f"Bearer {token}"}
    return {}


async def _download_pdf(client: httpx.AsyncClient, url: str, dest: str) -> None:
    size = 0
    async with client.stream("GET", url, headers=_auth_headers(url)) as response:
        response.raise_for_status()
        with open(dest, "wb") as f:
            async for chunk in response.aiter_bytes():
                size += len(chunk)
                if size > MAX_PDF_BYTES:
                    raise ValueError(f"file is larger than {MAX_PDF_BYTES // (1024 * 1024)} MB")
                f.write(chunk)
    with open(dest, "rb") as f:
        if not f.read(1024).lstrip().startswith(b"%PDF"):
            raise ValueError("the URL did not return a PDF file")


async def main() -> None:
    async with Actor:
        actor_input: dict[str, Any] = await Actor.get_input() or {}
        urls = _collect_urls(actor_input)
        if not urls:
            await Actor.fail(status_message="Add at least one PDF URL or upload a PDF.")
            return

        options = ConvertOptions(
            lang=actor_input.get("language") or "ben+eng",
            dpi=int(actor_input.get("dpi") or 300),
            force_ocr=bool(actor_input.get("forceOcr", False)),
            page_separators=bool(actor_input.get("pageSeparators", False)),
            min_confidence=float(actor_input.get("minConfidence", 30)),
        )
        max_pages = int(actor_input.get("maxPagesPerPdf") or 0)
        Actor.log.info(
            f"{len(urls)} PDF(s) to convert; OCR language {options.lang}, {options.dpi} DPI, "
            f"OCR every page: {options.force_ocr}"
        )

        limit_reached = False
        async with httpx.AsyncClient(follow_redirects=True, timeout=120) as client:
            for number, url in enumerate(urls, start=1):
                if limit_reached:
                    break
                await Actor.set_status_message(f"PDF {number} of {len(urls)}: downloading")
                with tempfile.TemporaryDirectory() as tmp:
                    path = os.path.join(tmp, "input.pdf")
                    started = time.monotonic()
                    try:
                        await _download_pdf(client, url, path)
                        doc = pdfium.PdfDocument(path)
                        page_count = len(doc)
                        doc.close()
                    except Exception as exc:  # noqa: BLE001 - report per-URL errors, keep going
                        Actor.log.warning(f"Skipping {url}: {exc}")
                        await Actor.push_data({"url": url, "error": str(exc)})
                        continue

                    Actor.log.info(
                        f"PDF {number}: downloaded {os.path.getsize(path) / 1024:.0f} KB "
                        f"in {time.monotonic() - started:.1f}s, {page_count} page(s)"
                    )
                    pages: list[Page] = []
                    error: str | None = None
                    page_started = time.monotonic()
                    generator = iter_pages(path, options)
                    try:
                        while True:
                            page = await asyncio.to_thread(next, generator, None)
                            if page is None:
                                break
                            pages.append(page)
                            kind = "text layer" if page.is_digital else "OCR"
                            Actor.log.info(
                                f"PDF {number}: page {len(pages)} of {page_count} done ({kind}) "
                                f"in {time.monotonic() - page_started:.1f}s"
                            )
                            page_started = time.monotonic()
                            await Actor.set_status_message(
                                f"PDF {number} of {len(urls)}: page {len(pages)} done"
                            )
                            event = EVENT_DIGITAL if page.is_digital else EVENT_SCANNED
                            charge = await Actor.charge(event)
                            if charge.event_charge_limit_reached:
                                limit_reached = True
                                break
                            if max_pages and len(pages) >= max_pages:
                                break
                    except Exception as exc:  # noqa: BLE001 - a broken PDF shouldn't stop the run
                        error = f"stopped after {len(pages)} page(s): {exc}"
                        Actor.log.warning(f"{url}: {error}")
                    finally:
                        generator.close()

                markdown = build_markdown(
                    Document(source=url, pages=pages), page_separators=options.page_separators
                )
                key = f"pdf-{number}.md"
                await Actor.set_value(key, markdown, content_type="text/markdown; charset=utf-8")
                item: dict[str, Any] = {
                    "url": url,
                    "markdown": markdown,
                    "markdownFileKey": key,
                    "pages": len(pages),
                    "digitalPages": sum(1 for p in pages if p.is_digital),
                    "scannedPages": sum(1 for p in pages if not p.is_digital),
                }
                if error:
                    item["error"] = error
                if limit_reached:
                    item["note"] = "Stopped early: the run reached your maximum cost per run."
                await Actor.push_data(item)

        await Actor.set_status_message(
            "Stopped at your cost limit." if limit_reached else "Done.", is_terminal=True
        )


if __name__ == "__main__":
    asyncio.run(main())
