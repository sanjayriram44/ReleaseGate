"""Deployment settings for Q7.1 F1 and F4: container logs are rotated, old images are pruned on
each deploy, and the autoheal cron job is installed wherever the backup cron job is."""

from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[2]


def read(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


def test_every_service_rotates_its_logs() -> None:
    compose: dict[str, Any] = yaml.safe_load(read("docker-compose.yml"))
    for name, service in compose["services"].items():
        logging = service.get("logging", {})
        assert logging.get("driver") == "json-file", name
        assert logging["options"]["max-size"] == "10m", name
        assert logging["options"]["max-file"] == "5", name


def test_deploy_prunes_old_images() -> None:
    assert "docker image prune -f" in read("deploy/gcp.sh")


def test_autoheal_cron_is_installed_with_the_backup_cron() -> None:
    install = "install -m 0644 deploy/releasegate-autoheal.cron /etc/cron.d/releasegate-autoheal"
    for script in ("deploy/gcp.sh", "deploy/gcp-startup.sh"):
        text = read(script)
        assert "deploy/releasegate-backup.cron" in text, script
        assert install in text, script


def test_autoheal_cron_runs_the_script_as_root() -> None:
    lines = [
        line
        for line in read("deploy/releasegate-autoheal.cron").splitlines()
        if line and not line.startswith("#") and "=" not in line.split()[0]
    ]
    assert lines == [
        "*/2 * * * * root /bin/bash /opt/releasegate/deploy/autoheal.sh"
        " >> /var/log/releasegate-autoheal.log 2>&1"
    ]


def test_autoheal_restarts_only_unhealthy_containers() -> None:
    script = read("deploy/autoheal.sh")
    assert 'if [ "$status" = "unhealthy" ]; then' in script
    assert 'docker restart "$id"' in script


def test_ci_runs_the_autoheal_check_and_the_dependency_audit() -> None:
    workflow: dict[str, Any] = yaml.safe_load(read(".github/workflows/ci.yml"))
    smoke = [str(s.get("run", "")) for s in workflow["jobs"]["container-smoke"]["steps"]]
    assert any("scripts/check_autoheal.sh" in run for run in smoke)
    audit = [str(s.get("run", "")) for s in workflow["jobs"]["dependency-audit"]["steps"]]
    assert any("pip-audit" in run and "--strict" in run for run in audit)
