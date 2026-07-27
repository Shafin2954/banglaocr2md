import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))

from fixtures.generate import make_digital_pdf, make_scanned_pdf  # noqa: E402


@pytest.fixture(scope="session")
def digital_pdf(tmp_path_factory):
    path = tmp_path_factory.mktemp("pdfs") / "digital_sample.pdf"
    make_digital_pdf(str(path))
    return str(path)


@pytest.fixture(scope="session")
def scanned_pdf(tmp_path_factory):
    path = tmp_path_factory.mktemp("pdfs") / "scanned_sample.pdf"
    make_scanned_pdf(str(path))
    return str(path)
