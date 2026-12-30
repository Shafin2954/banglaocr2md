import asyncio

import httpx
import pytest

pytest.importorskip("apify")

from banglaocr2md import actor  # noqa: E402

PDF = b"%PDF-1.4\n%fake\n"


def _run(url, handler, tmp_path):
    async def go():
        transport = httpx.MockTransport(handler)
        async with httpx.AsyncClient(transport=transport, follow_redirects=True) as client:
            await actor._download_pdf(client, url, str(tmp_path / "in.pdf"))
    asyncio.run(go())
    return (tmp_path / "in.pdf").read_bytes()


def test_uploaded_file_gets_token(monkeypatch, tmp_path):
    monkeypatch.setenv("APIFY_TOKEN", "secret-token")
    seen = {}

    def handler(request):
        seen["auth"] = request.headers.get("authorization")
        if seen["auth"] != "Bearer secret-token":
            return httpx.Response(403)
        return httpx.Response(200, content=PDF)

    url = "https://api.apify.com/v2/key-value-stores/abc/records/scan.pdf"
    assert _run(url, handler, tmp_path) == PDF
    assert seen["auth"] == "Bearer secret-token"


def test_public_url_gets_no_token(monkeypatch, tmp_path):
    monkeypatch.setenv("APIFY_TOKEN", "secret-token")
    seen = {}

    def handler(request):
        seen["auth"] = request.headers.get("authorization")
        return httpx.Response(200, content=PDF)

    assert _run("https://example.com/file.pdf", handler, tmp_path) == PDF
    assert seen["auth"] is None


def test_token_not_sent_on_redirect_to_other_host(monkeypatch, tmp_path):
    monkeypatch.setenv("APIFY_TOKEN", "secret-token")
    seen = []

    def handler(request):
        seen.append((request.url.host, request.headers.get("authorization")))
        if request.url.host == "api.apify.com":
            return httpx.Response(302, headers={"location": "https://storage.example.net/blob.pdf"})
        return httpx.Response(200, content=PDF)

    _run("https://api.apify.com/v2/key-value-stores/abc/records/scan.pdf", handler, tmp_path)
    assert seen[0] == ("api.apify.com", "Bearer secret-token")
    assert seen[1] == ("storage.example.net", None)


def test_platform_api_host_from_env(monkeypatch):
    monkeypatch.setenv("APIFY_TOKEN", "t")
    monkeypatch.setenv("APIFY_API_BASE_URL", "http://10.0.0.5:8010")
    assert actor._auth_headers("http://10.0.0.5:8010/v2/key-value-stores/x/records/a.pdf")
    assert actor._auth_headers("https://evil.example/api.apify.com.pdf") == {}


def test_no_token_no_header(monkeypatch):
    monkeypatch.delenv("APIFY_TOKEN", raising=False)
    assert actor._auth_headers("https://api.apify.com/v2/key-value-stores/x/records/a.pdf") == {}
