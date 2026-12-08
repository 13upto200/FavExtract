"""Headless CLI and P-022 contract & hygiene tests for FavExtract."""

from __future__ import annotations

import json
import os
from pathlib import Path
import re
import subprocess

import pytest

import FavoritenExtraktor as fe

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_cli_version_and_help(capsys: pytest.CaptureFixture[str]) -> None:
    rc_ver = fe.run_cli(["--version"])
    assert rc_ver == 0
    assert fe.__version__ in capsys.readouterr().out

    rc = fe.run_cli(["--help"])
    assert rc == 0
    out = capsys.readouterr().out
    assert "inspect" in out
    assert "export" in out
    assert "reverse" in out


def test_cli_inspect_html_and_json(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    html_file = tmp_path / "sample.html"
    html_file.write_text(
        """<!DOCTYPE NETSCAPE-Bookmark-file-1>
<DL><p>
  <DT><H3>Work</H3>
  <DL><p>
    <DT><A HREF="https://example.com">Valid Link</A>
    <DT><A HREF="javascript:void(0)">Blocked Link</A>
  </DL><p>
</DL><p>
""",
        encoding="utf-8",
    )

    rc = fe.run_cli(["inspect", "--input", str(html_file), "--json"])
    assert rc == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["ok"] is True
    assert payload["format"] == "html"
    assert payload["folders"] == 1
    assert payload["total_links"] == 2
    assert payload["valid_http_links"] == 1
    assert payload["rejected_unsafe_links"] == 1


def test_cli_export_and_reverse_roundtrip(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    firefox_json = tmp_path / "firefox.json"
    firefox_json.write_text(
        json.dumps(
            {
                "title": "Bookmarks Menu",
                "type": "text/x-moz-place-container",
                "children": [
                    {"title": "Search", "type": "text/x-moz-place", "uri": "https://duckduckgo.com"},
                    {"title": "Query", "type": "text/x-moz-place", "uri": "place:type=6&sort=14"},
                ],
            }
        ),
        encoding="utf-8",
    )

    out_dir = tmp_path / "urls"
    rc_exp = fe.run_cli(["export", "--input", str(firefox_json), "--output", str(out_dir), "--json"])
    assert rc_exp == 0
    exp_payload = json.loads(capsys.readouterr().out)
    assert exp_payload["ok"] is True
    assert exp_payload["created_count"] == 1

    restored_html = tmp_path / "restored.html"
    rc_rev = fe.run_cli(["reverse", "--folder", str(out_dir), "--output", str(restored_html), "--json"])
    assert rc_rev == 0
    rev_payload = json.loads(capsys.readouterr().out)
    assert rev_payload["ok"] is True
    assert rev_payload["exported_links"] == 1
    assert restored_html.is_file()


def test_cli_errors_missing_empty_and_symlink(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    rc_missing = fe.run_cli(["inspect", "--input", str(tmp_path / "does_not_exist.html"), "--json"])
    assert rc_missing == 1
    err_payload = json.loads(capsys.readouterr().out)
    assert err_payload["ok"] is False

    empty_dir = tmp_path / "empty"
    empty_dir.mkdir()
    rc_empty = fe.run_cli(["reverse", "--folder", str(empty_dir), "--output", str(tmp_path / "out.html"), "--json"])
    assert rc_empty == 1
    empty_payload = json.loads(capsys.readouterr().out)
    assert empty_payload["ok"] is False and empty_payload["links"] == 0

    rc_bad_args = fe.run_cli(["unknown-command"])
    assert rc_bad_args == 2

    target = tmp_path / "real.html"
    target.write_text("<DL><p></DL><p>", encoding="utf-8")
    link = tmp_path / "sym.html"
    try:
        os.symlink(target, link)
    except (OSError, NotImplementedError):
        return
    rc_sym = fe.run_cli(["inspect", "--input", str(link), "--json"])
    assert rc_sym == 1
    assert json.loads(capsys.readouterr().out)["ok"] is False


def test_p022_entrypoints_and_tracked_privacy_hygiene() -> None:
    for required in ("SKILL.md", "llms.txt", "llm.txt", "LICENSE", "SECURITY.md", "CONTRIBUTING.md", "CODE_OF_CONDUCT.md", "NOTICE", "THIRD_PARTY_LICENSES.txt"):
        assert (REPO_ROOT / required).is_file(), f"Missing P-022 / OSS artifact: {required}"

    skill = (REPO_ROOT / "SKILL.md").read_text(encoding="utf-8")
    assert "13upto200/FavExtract" in skill
    assert "inspect --input" in skill
    assert "export --input" in skill
    assert "reverse --folder" in skill

    if not (REPO_ROOT / ".git").exists():
        return

    tracked = subprocess.run(
        ["git", "ls-files"],
        cwd=REPO_ROOT,
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    ).stdout.splitlines()

    forbidden_exact = {
        "AUFGABEN.txt",
        "AUFGABEN.md",
        "TODO.md",
        "DONE.md",
        "PORTIERUNGSPLAN.md",
        "Feature_Analyse_FavExtract.md",
        "MARKETING-" + "LOG.txt",
    }
    secret_rx = re.compile(
        r"\b(?:ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|sk-(?:proj-|ant-)?[A-Za-z0-9_-]{20,}|AKIA[0-9A-Z]{16})\b"
        r"|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"
    )
    local_dev_rx = re.compile(r"(?i)[A-Z]:[\\/]+_Local" + r"_DEV(?:[\\/]|$)")
    host_rx = re.compile(r"\b(?:ASUS|WORKSTATION|DESKTOP|LAPTOP|MACSTUDIO)-[A-Z0-9][A-Z0-9-]*\b")
    win_home_rx = re.compile(r"(?i)[A-Z]:[\\/]+Users[\\/]+(?![<>%$.])[A-Za-z0-9_.-]+")

    legacy_tokens = (
        "doc-" + "bricks",
        "open-" + "bricks",
        "ell" + "mos",
        "marketing-" + "log.txt",
        "usr_" + "favextract",
        "pro" + "aut",
    )

    for rel in tracked:
        assert rel not in forbidden_exact, f"Forbidden internal file tracked: {rel}"
        assert not rel.startswith("_reports/"), f"Internal report tracked: {rel}"
        assert not rel.startswith("BCO."), f"Legacy temp icon tracked: {rel}"
        assert not rel.lower().endswith((".exe", ".msi", ".msix", ".db", ".pem", ".key")), f"Forbidden binary/key tracked: {rel}"

        p = REPO_ROOT / rel
        if p.is_file() and (p.name == ".gitignore" or p.suffix.lower() in {".py", ".md", ".txt", ".toml", ".json", ".yml", ".yaml", ".bat", ".svg", ".html"}):
            content = p.read_text(encoding="utf-8")
            assert not secret_rx.search(content), f"Secret pattern in {rel}"
            assert not local_dev_rx.search(content), f"Local dev path in {rel}"
            assert not host_rx.search(content), f"Host device name in {rel}"
            assert not win_home_rx.search(content), f"Personal Windows home path in {rel}"
            low = content.lower()
            for tok in legacy_tokens:
                if rel == ".gitignore" and tok == "marketing-" + "log.txt":
                    continue
                assert tok not in low, f"Legacy token '{tok}' found in {rel}"
