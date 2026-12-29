import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
# Headless Qt has no font database of its own; reuse the OS fonts for text rendering.
if os.name == "nt":
    _fonts = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
    if _fonts.is_dir():
        os.environ.setdefault("QT_QPA_FONTDIR", str(_fonts))

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import pytest

from corpus.generate import make_pdf


@pytest.fixture
def sample_pdf(tmp_path: Path) -> Path:
    return make_pdf(
        tmp_path / "sample.pdf",
        [f"SAMPLE_TOKEN_{i:03d}" for i in range(1, 7)],
        title="M0 Synthetic Sample",
        author="Test Author",
        bookmarks=True,
    )
