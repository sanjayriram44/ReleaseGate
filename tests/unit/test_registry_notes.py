"""docs/registry.md (the endpoint-registry row, spec v2 "Register your services") quotes numbers
from the code; keep them in line."""

from pathlib import Path

from tester.main import TIMEOUT_S
from tester.plan import PLANNED

DOC = Path("docs/registry.md")


def test_registry_notes_match_the_tester() -> None:
    text = DOC.read_text(encoding="utf-8")
    assert f"each call times out after {TIMEOUT_S:g} s" in text
    assert f"{len(PLANNED)} planned tests" in text
    for field in ("System base URL", "Tester base URL", "Intra-pod specification URL"):
        assert field in text
    assert "/test" not in text.split("System base URL", 1)[1].split("\n", 1)[0]  # no /test suffix
