import shutil
import pytest

from pathlib import Path
from test_helpers import VALID_CSV, INVALID_DOCUMENT


@pytest.fixture
def invalid_document(tmp_path: Path) -> Path:
    path = tmp_path / "invalid_doc.docx"
    shutil.copy(INVALID_DOCUMENT, path)
    return path


@pytest.fixture
def valid_csv(tmp_path: Path) -> Path:
    path = tmp_path / "valid_csv.csv"
    shutil.copy(VALID_CSV, path)
    return path
