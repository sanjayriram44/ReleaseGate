"""The SBOM upload checks Content-Type: the contract's request body lists only application/json.

Team 2's 2026-11-02 run stored an SBOM sent as text/plain (CLAUDE.md §4 item 3, P5-Q9). The
accepted set is app.routers.sbom.SBOM_MEDIA_TYPES. A missing header is a 400 too: agreed with
Team 2 (P5-Q9, recorded 2026-11-22; issue 3b), and one of the two failures in their 393/395 run.
"""

from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.routers import sbom as sbom_router

H = {"X-User-Id": "alice"}
SBOM = (Path("fixtures") / "sbom_25_components.json").read_bytes()
WRONG_TYPE = {"code": "INVALID_REQUEST", "message": "Content-Type must be application/json"}


def release(client: TestClient) -> str:
    r = client.post(
        "/api/v1/releases",
        json={"product": "Router", "version": "1.0", "support_end_date": "2030-01-01"},
        headers=H,
    )
    return str(r.json()["release_id"])


def put(client: TestClient, rid: str, headers: dict[str, str]) -> Any:
    return client.put(f"/api/v1/releases/{rid}/sbom", content=SBOM, headers=headers)


def audit_count(client: TestClient) -> int:
    return len(client.get("/api/v1/audit-logs").json()["events"])


@pytest.mark.parametrize(
    "content_type",
    [
        "application/json",
        "application/json; charset=utf-8",
        "Application/JSON",
        "application/vnd.cyclonedx+json",
        "application/vnd.cyclonedx+json; version=1.6",
    ],
)
def test_json_media_types_are_accepted(client: TestClient, content_type: str) -> None:
    r = put(client, release(client), {**H, "Content-Type": content_type})
    assert r.status_code == 200 and r.json()["component_count"] == 25


@pytest.mark.parametrize(
    "content_type",
    ["text/plain", "application/xml", "application/x-www-form-urlencoded", "text/json", ""],
)
def test_other_media_types_are_400_and_nothing_changes(
    client: TestClient, content_type: str
) -> None:
    rid = release(client)
    assert put(client, rid, {**H, "Content-Type": "application/json"}).status_code == 200
    before = (client.get(f"/api/v1/releases/{rid}/components").json(), audit_count(client))
    r = put(client, rid, {**H, "Content-Type": content_type})
    assert r.status_code == 400 and r.json() == {"error": WRONG_TYPE}
    after = (client.get(f"/api/v1/releases/{rid}/components").json(), audit_count(client))
    assert after == before


def test_unknown_release_is_still_404_first(client: TestClient) -> None:
    r = put(client, "rel-does-not-exist", {**H, "Content-Type": "text/plain"})
    assert r.status_code == 404


def test_missing_user_is_still_reported_first(client: TestClient) -> None:
    r = put(client, release(client), {"Content-Type": "text/plain"})
    assert r.status_code == 400 and "X-User-Id" in r.json()["error"]["message"]


def test_missing_content_type_is_agreed_as_400() -> None:
    assert sbom_router.ALLOW_MISSING_CONTENT_TYPE is False  # P5-Q9


def test_missing_content_type_is_400_and_nothing_changes(client: TestClient) -> None:
    rid = release(client)
    assert put(client, rid, {**H, "Content-Type": "application/json"}).status_code == 200
    before = (client.get(f"/api/v1/releases/{rid}/components").json(), audit_count(client))
    r = put(client, rid, H)
    assert "content-type" not in {k.lower() for k in r.request.headers}
    assert r.status_code == 400 and r.json() == {"error": WRONG_TYPE}
    after = (client.get(f"/api/v1/releases/{rid}/components").json(), audit_count(client))
    assert after == before


def test_missing_content_type_on_a_new_release_stores_nothing(client: TestClient) -> None:
    rid = release(client)
    events = audit_count(client)
    r = put(client, rid, H)
    assert r.status_code == 400 and r.json() == {"error": WRONG_TYPE}
    assert client.get(f"/api/v1/releases/{rid}/components").json()["components"] == []
    assert audit_count(client) == events


def test_missing_content_type_still_reports_404_and_missing_user_first(client: TestClient) -> None:
    assert put(client, "rel-does-not-exist", H).status_code == 404
    r = put(client, release(client), {})
    assert r.status_code == 400 and "X-User-Id" in r.json()["error"]["message"]


def test_the_switch_still_accepts_a_missing_header_when_set(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Kept so the pod can revert P5-Q9 with one constant; not the agreed behavior.
    monkeypatch.setattr(sbom_router, "ALLOW_MISSING_CONTENT_TYPE", True)
    assert put(client, release(client), H).status_code == 200
