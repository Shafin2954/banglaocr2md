import pytest

fastapi = pytest.importorskip("fastapi")
from fastapi.testclient import TestClient  # noqa: E402

from banglaocr2md.webapp import app  # noqa: E402

client = TestClient(app)


def test_index_page_loads():
    r = client.get("/")
    assert r.status_code == 200
    assert "banglaocr2md" in r.text


def test_convert_md_endpoint(digital_pdf):
    with open(digital_pdf, "rb") as f:
        r = client.post(
            "/convert.md",
            files={"file": ("digital_sample.pdf", f, "application/pdf")},
        )
    assert r.status_code == 200
    assert "বাংলাদেশের ইতিহাস" in r.text
    assert "| জেলা | জনসংখ্যা | আয়তন |" in r.text


def test_convert_html_endpoint(digital_pdf):
    with open(digital_pdf, "rb") as f:
        r = client.post(
            "/convert",
            files={"file": ("digital_sample.pdf", f, "application/pdf")},
        )
    assert r.status_code == 200
    assert "<textarea" in r.text
