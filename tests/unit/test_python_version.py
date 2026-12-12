"""CI must test the Python the deployed images run. uv reads .python-version, so CI's `uv sync`
uses it; without it the runner's own Python was used (3.14 on 2026-12-11, while the images run
3.12), and CI passed or failed on behavior that never runs live."""

import re
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_ci_python_matches_the_images_and_mypy() -> None:
    pinned = (ROOT / ".python-version").read_text(encoding="utf-8").strip()
    assert re.fullmatch(r"3\.\d+", pinned), pinned
    for dockerfile in ("Dockerfile", "tester/Dockerfile"):
        text = (ROOT / dockerfile).read_text(encoding="utf-8")
        assert re.search(rf"^FROM python:{re.escape(pinned)}-slim$", text, re.M), dockerfile
    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert pyproject["tool"]["mypy"]["python_version"] == pinned
