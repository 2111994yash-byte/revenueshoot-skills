"""Repo-level checks: CLI, installer, catalog and launchers."""
import json
import subprocess
import sys

from rstools import catalog
from rstools.cli import main
from tests.conftest import ROOT, SAMPLE

sys.path.insert(0, str(ROOT))
import install  # noqa: E402


def test_cli_commands_run(capsys):
    base = [str(SAMPLE), "--founder", "Aarav Mehta", "--as-of", "2026-12-27"]
    assert main(["crm-audit", *base]) == 0
    assert main(["pipeline", *base, "--target", "1000000", "--indian", "--currency", "INR "]) == 0
    assert main(["weekly-review", *base, "--json"]) == 0
    assert main(["ramp", "--quota", "1200000"]) == 0
    assert main(["models"]) == 0
    assert main(["independence-score", "--answers", str(ROOT / "data/sample/founder-answers.json")]) == 0
    assert main(["founder-score", "--answers", str(ROOT / "data/sample/founder-answers.json")]) == 0  # old name
    out = capsys.readouterr().out
    assert "Hygiene score" in out and out.count("Sales independence score") == 2


def test_cli_reports_errors(capsys, tmp_path):
    assert main(["crm-audit", str(tmp_path / "missing.csv")]) == 1
    assert "error:" in capsys.readouterr().err
    assert main(["independence-score"]) == 2


def test_explain_redacts_emails_before_sending(tmp_path, monkeypatch, capsys):
    from rstools import router
    rep = tmp_path / "r.json"
    rep.write_text('{"email": "buyer1@acme.example", "deal": "Acme"}')
    sent = {}

    def fake_complete(prompt, mode, cap):
        sent["prompt"] = prompt
        return {"text": "ok", "model": "m", "estimated_cost_usd": 0.0}

    monkeypatch.setattr(router, "complete", fake_complete)
    assert main(["explain", str(rep)]) == 0
    assert "buyer1@acme.example" not in sent["prompt"] and "[email]" in sent["prompt"]
    assert "Acme" in sent["prompt"]
    assert "email addresses removed" in capsys.readouterr().err


def test_explain_dry_run(tmp_path, capsys):
    rep = tmp_path / "r.json"
    rep.write_text("{}")
    assert main(["explain", str(rep), "--mode", "free", "--dry-run"]) == 0
    assert "openrouter/free" in capsys.readouterr().out


def test_catalog_and_readme_examples_in_sync():
    assert catalog.sync(ROOT, check=True) == []
    readme = (ROOT / "README.md").read_text()
    assert "Sales independence score: 37/100" in readme and "₹" in readme
    data = json.loads((ROOT / "catalog.json").read_text())
    assert [s["name"] for s in data["skills"]][0] == "sales-independence-score"
    assert all(s["tested"] for s in data["skills"])


def test_skill_frontmatter_rules():
    for p in (ROOT / "skills").glob("*/SKILL.md"):
        fm = catalog.parse_frontmatter(p.read_text())
        assert fm["name"] == p.parent.name
        assert "Use when" in fm["description"] and len(fm["description"]) <= 1024
        assert fm["metadata"]["command"].startswith("rs ")


def test_launchers_identical_and_working():
    launchers = sorted((ROOT / "skills").glob("*/scripts/rs.py"))
    assert len(launchers) == 5
    assert len({p.read_text() for p in launchers}) == 1
    out = subprocess.run([sys.executable, str(launchers[0]), "models"], capture_output=True, text=True)
    assert out.returncode == 0 and "best" in out.stdout


def test_installer_bundles_tools(tmp_path):
    done = install.install(["crm-hygiene-audit"], tmp_path, out=lambda *_: None)
    assert done == ["crm-hygiene-audit"]
    target = tmp_path / "crm-hygiene-audit"
    assert (target / "scripts" / "rstools" / "models.json").exists()
    assert install.install(["crm-hygiene-audit"], tmp_path, out=lambda *_: None) == []  # safe re-run
    out = subprocess.run([sys.executable, str(target / "scripts" / "rs.py"), "crm-audit", str(SAMPLE),
                          "--as-of", "2026-12-27"], capture_output=True, text=True, cwd=tmp_path)
    assert out.returncode == 0 and "Hygiene score" in out.stdout


def test_no_em_dashes_in_text_files():
    for p in ROOT.rglob("*"):
        if p.is_file() and p.suffix in (".md", ".py", ".json", ".toml", ".yml") and ".git" not in p.parts:
            assert "\u2014" not in p.read_text(encoding="utf-8"), p
