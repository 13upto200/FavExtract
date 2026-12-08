"""Metadata, documentation parity, PEP 639, Mermaid, and security contract tests for FavExtract."""

from __future__ import annotations

from pathlib import Path
import re

try:
    import tomllib
except ModuleNotFoundError:  # Python 3.10
    import tomli as tomllib

import FavoritenExtraktor as fe

ROOT = Path(__file__).resolve().parents[1]


def test_readme_files_exist_and_language_switch() -> None:
    readme_en = ROOT / "README.md"
    readme_de = ROOT / "README_de.md"

    assert readme_en.is_file(), "README.md must exist"
    assert readme_de.is_file(), "README_de.md must exist"

    text_en = readme_en.read_text(encoding="utf-8")
    text_de = readme_de.read_text(encoding="utf-8")

    assert "[English](README.md)" in text_en and "[Deutsch](README_de.md)" in text_en
    assert "[English](README.md)" in text_de and "[Deutsch](README_de.md)" in text_de


def test_readme_quick_navigation_anchors_and_mermaid() -> None:
    text_en = (ROOT / "README.md").read_text(encoding="utf-8")
    text_de = (ROOT / "README_de.md").read_text(encoding="utf-8")

    assert "```mermaid\ngraph TD" in text_en
    assert "```mermaid\nsequenceDiagram" in text_en
    assert "```mermaid\ngraph TD" in text_de
    assert "```mermaid\nsequenceDiagram" in text_de

    for anchor in (
        "#quick-reference",
        "#features",
        "#architecture",
        "#installation",
        "#usage",
        "#security-policy",
        "#license",
    ):
        assert f"({anchor})" in text_en, f"Missing anchor {anchor} in README.md"

    for anchor in (
        "#schnellübersicht",
        "#funktionen",
        "#architektur",
        "#installation",
        "#bedienung",
        "#sicherheitsrichtlinie",
        "#lizenz",
    ):
        assert f"({anchor})" in text_de, f"Missing anchor {anchor} in README_de.md"


def test_readme_badges_parity_and_pytest_count() -> None:
    text_en = (ROOT / "README.md").read_text(encoding="utf-8")
    text_de = (ROOT / "README_de.md").read_text(encoding="utf-8")

    for badge in ("version-v1.0.0-blue", "Zero--Egress", "License-MIT-green", "13upto200", "LLM--Ready"):
        assert badge in text_en
        assert badge in text_de

    m_en = re.search(r"pytest-(\d+)%20passed", text_en)
    m_de = re.search(r"pytest-(\d+)%20passed", text_de)
    assert m_en and m_de
    assert m_en.group(1) == m_de.group(1) == "41"


def test_security_contributing_notice_coc_and_sbom() -> None:
    sec = (ROOT / "SECURITY.md").read_text(encoding="utf-8")
    assert "https://github.com/13upto200/FavExtract/security/advisories/new" in sec
    assert "support@lukasgeiger.com" in sec
    assert "48 hours" in sec and "48 Stunden" in sec

    notice = (ROOT / "NOTICE").read_text(encoding="utf-8")
    assert "13upto200/FavExtract" in notice and "Copyright (c) 2026 Lukas Geiger" in notice

    contrib = (ROOT / "CONTRIBUTING.md").read_text(encoding="utf-8")
    assert "13upto200/FavExtract" in contrib and "§ 521 BGB" in contrib

    coc = (ROOT / "CODE_OF_CONDUCT.md").read_text(encoding="utf-8")
    assert "13upto200/FavExtract" in coc and "support@lukasgeiger.com" in coc

    sbom = (ROOT / "THIRD_PARTY_LICENSES.txt").read_text(encoding="utf-8")
    assert "PSFL-2.0" in sbom and "tkinterdnd2" in sbom


def test_pyproject_pep639_metadata_and_urls() -> None:
    data = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    project = data["project"]
    assert project["name"] == "FavExtract"
    assert project["version"] == fe.__version__ == "1.0.0"
    assert project["license"] == "MIT"
    assert not any(c.startswith("License ::") for c in project["classifiers"])
    assert project["scripts"].get("favextract") == "FavoritenExtraktor:main"

    urls = project["urls"]
    assert urls["Homepage"] == "https://github.com/13upto200/FavExtract"
    assert urls["Repository"] == "https://github.com/13upto200/FavExtract"
    assert urls["Sibling Project (RSS-BOOKSTORE)"] == "https://github.com/13upto200/RSS-BOOKSTORE"


def test_sibling_ecosystem_and_rss_bookstore_differentiation() -> None:
    text_en = (ROOT / "README.md").read_text(encoding="utf-8")
    text_de = (ROOT / "README_de.md").read_text(encoding="utf-8")

    for required_url in (
        "https://github.com/13upto200/RSS-BOOKSTORE",
        "https://github.com/13upto200/pic2pic",
        "https://github.com/13upto200/PDFtoPDFocr",
        "https://github.com/13upto200/SoftwareCenter",
        "https://github.com/13upto200/ExplorerPro",
        "https://github.com/open201miles/filecommander-mcp",
    ):
        assert required_url in text_en, f"Missing {required_url} in README.md"
        assert required_url in text_de, f"Missing {required_url} in README_de.md"

    assert "Install with your LLM" in text_en
    assert "Mit deinem LLM installieren" in text_de


def test_gitignore_hardened_and_ci_workflow_matrix() -> None:
    gitignore = (ROOT / ".gitignore").read_text(encoding="utf-8")
    for pat in ("LOCK*.txt", "*.sync-conflict-*", "PORTIERUNGSPLAN.md", "AUFGABEN.txt", "*.exe", "dist/"):
        assert pat in gitignore

    ci = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    for token in ("windows-latest", "ubuntu-latest", "macos-latest", '"3.10"', '"3.13"', "ruff check .", "compileall", "pytest"):
        assert token in ci


def test_utf8_umlauts_version_and_banner_svg() -> None:
    readme_de = (ROOT / "README_de.md").read_text(encoding="utf-8")
    for ch in ("ä", "ö", "ü", "ß"):
        assert ch in readme_de
    banner = (ROOT / "assets" / "banner.svg").read_text(encoding="utf-8")
    assert "Fav" in banner and "Extract" in banner and "13UPTO200" in banner and "v1.0.0" in banner
    assert "assets/banner.svg" in (ROOT / "README.md").read_text(encoding="utf-8")
    assert "assets/banner.svg" in readme_de
