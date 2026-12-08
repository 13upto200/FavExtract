# FavExtract — Local-First Bookmark & Windows `.url` Converter

<p align="center">
  <img src="assets/banner.svg" alt="FavExtract Banner" width="100%">
</p>

[English](README.md) · [Deutsch](README_de.md)

[![Version](https://img.shields.io/badge/version-v1.0.0-blue.svg)](pyproject.toml)
[![Python](https://img.shields.io/badge/python-3.10%20%7C%203.11%20%7C%203.12%20%7C%203.13-blue.svg)](pyproject.toml)
[![Tests](https://img.shields.io/badge/pytest-41%20passed-brightgreen.svg)](tests/)
[![Privacy](https://img.shields.io/badge/privacy-100%25%20Local--First%20%7C%20Zero--Egress-success.svg)](SECURITY.md)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Organization](https://img.shields.io/badge/13upto200-open--source-blue.svg)](https://github.com/13upto200)
[![LLM Ready](https://img.shields.io/badge/LLM--Ready-SKILL.md%20%7C%20llms.txt-blueviolet.svg)](SKILL.md)

> **Offline browser bookmark exporter and Windows `.url` roundtrip tool with selective Treeview picking, headless CLI, HTTP(S) allowlist protection, and zero external runtime dependencies.**

Machine-readable context: [`SKILL.md`](SKILL.md) · [`llms.txt`](llms.txt) · [`llm.txt`](llm.txt) · [`SECURITY.md`](SECURITY.md) · [`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md)

---

## Quick Navigation

- [1. Quick Reference](#quick-reference)
- [2. Why FavExtract Alongside RSS-BOOKSTORE](#why-favextract)
- [3. Features](#features)
- [4. Architecture & Flow](#architecture)
- [5. Prerequisites & Installation](#installation)
- [6. Usage (GUI, CLI & Python API)](#usage)
- [7. Sibling Ecosystem](#sibling-ecosystem)
- [8. Security Policy](#security-policy)
- [9. License & Statutory Disclaimer](#license)

---

<a id="quick-reference"></a>
## 1. Quick Reference

| Attribute | Details |
|---|---|
| **App Name** | `FavExtract` (`13upto200/FavExtract`) |
| **Active Version** | `v1.0.0` |
| **Supported Inputs** | Chrome/Edge Netscape bookmark HTML (`utf-8-sig`, `utf-8`, `cp1252`, `latin-1`), Firefox JSON, Windows `.url` folders |
| **Outputs** | Windows `.url` folder tree (single `\r\n`), clipboard lists, Netscape bookmark HTML |
| **Core Dependencies** | Pure Python `>=3.10` standard library (optional `tkinterdnd2` for drag-and-drop) |
| **Security Guards** | Strict `http(s)://` allowlist (`normalize_http_url`), CR/LF anti-injection, Windows reserved-name guard, symlink skip |
| **License** | MIT License ([`LICENSE`](LICENSE), [`NOTICE`](NOTICE), [`THIRD_PARTY_LICENSES.txt`](THIRD_PARTY_LICENSES.txt)) |

---

<a id="why-favextract"></a>
## 2. Why `FavExtract` Alongside `13upto200/RSS-BOOKSTORE`

While [`13upto200/RSS-BOOKSTORE`](https://github.com/13upto200/RSS-BOOKSTORE) reuses FavExtract's sanitized filename and URL primitives (`favextract_core.py`) inside a browser extension + Native Messaging host for live feed/bookmark syncing, **FavExtract** remains an indispensable standalone desktop/CLI utility that `RSS-BOOKSTORE` cannot replace:

- **One-off file export/import conversion:** Load exported Netscape HTML or Firefox JSON files without installing a browser extension.
- **Interactive cherry-picking (`Tkinter` Treeview):** Inspect folders, toggle individual bookmarks or nested subtrees (`checked` / `mixed` / `unchecked`), and export only the links you want.
- **Flexible clipboard formatting:** Copy curated link batches with newline, comma, semicolon, or space separators.
- **Reverse `.url → HTML` migration:** Scan an existing Windows `.url` folder hierarchy back into a clean browser-importable Netscape HTML file.

---

<a id="features"></a>
## 3. Features

- **Dual Browser Format Auto-Detection:** Parses Netscape bookmark HTML (`Chrome` / `Edge`) with multi-encoding fallback (`utf-8-sig`, `utf-8`, `cp1252`, `latin-1`) and Firefox bookmark JSON (automatically skipping `place:` query URIs and separators).
- **Selective Treeview Curation:** Multi-state checkbox tree in GUI mode with double-click or `<Space>` folder/link toggling plus optional Drag & Drop (`tkinterdnd2`).
- **Windows `.url` Hardening:** Single-CRLF line endings (`[InternetShortcut]\r\nURL=...\r\n`), non-destructive collision numbering (` (2)`, ` (3)`), illegal path-character stripping, Windows device-name protection (`CON`, `PRN`, `AUX`, `NUL`, `COM1–9`, `LPT1–9`), and per-entry `OSError` isolation.
- **HTTP(S) Allowlist & Anti-Injection:** Rejects `javascript:`, `file:`, `data:`, `place:`, and CR/LF section-injection payloads in both forward exports and HTML reverse exports.
- **Dual-Use Interface (P-022):** Launch GUI without arguments, or run headless JSON CLI (`inspect`, `export`, `reverse`, `--version`) and importable Python API.

---

<a id="architecture"></a>
## 4. Architecture & Flow

```mermaid
graph TD
    A["Input Source (Netscape HTML / Firefox JSON / .url Folder)"] -->|"detect_bookmark_format"| B["Parser Engine (HTMLParser / JSON Loader)"]
    B --> C["BookmarkNode Tree (Folder & Link Nodes)"]
    C --> D{"Interface Mode"}
    D -->|"No CLI Args"| E["Tkinter Treeview GUI + Drag-and-Drop"]
    D -->|"CLI Args / Python API"| F["Headless CLI (inspect / export / reverse)"]
    E -->|"normalize_http_url + sanitize_filename"| G["Windows .url Export / Clipboard / HTML Reverse"]
    F -->|"normalize_http_url + sanitize_filename"| G
    G -->|"ensure_unique_path + try/except OSError"| H["Non-Destructive Local Output"]
```

```mermaid
sequenceDiagram
    autonumber
    actor User as User or Agent
    participant App as FavExtract CLI or GUI
    participant Guard as URL and Filename Guard
    participant FS as Local Filesystem
    User->>App: Provide Netscape HTML or Firefox JSON
    App->>App: Auto-detect encoding and parse BookmarkNode tree
    loop For each selected bookmark
        App->>Guard: Validate http(s) URL via normalize_http_url
        Guard-->>App: Single-line URL or reject unsafe scheme
        App->>Guard: Sanitize path segments and check collisions
        App->>FS: Write single-CRLF .url shortcut file
    end
    User->>App: Optional reverse conversion (.url folder to HTML)
    App->>FS: Scan .url files (skipping symlinks)
    App->>FS: Write browser-importable Netscape HTML
```

---

<a id="installation"></a>
## 5. Prerequisites & Installation

- **Python:** `3.10`, `3.11`, `3.12`, or `3.13` (standard library only; `tkinterdnd2` is optional).
- **OS:** Windows 10/11 primary target for `.url` shortcuts; parser, CLI, and HTML roundtrip also run on Linux and macOS.

```powershell
git clone https://github.com/13upto200/FavExtract.git
cd FavExtract
pip install -r requirements.txt
pip install -e .
```

### Install with your LLM

Copy this prompt into your AI coding assistant (see [`llms.txt`](llms.txt) and [`SKILL.md`](SKILL.md)):

```text
Clone https://github.com/13upto200/FavExtract.git, install runtime/test dependencies via `pip install -e .` and `pip install -r requirements-test.txt`, read `SKILL.md` and `llms.txt`, and verify the installation locally with `python FavoritenExtraktor.py --version` and `python -m pytest -q`.
```

---

<a id="usage"></a>
## 6. Usage (GUI, CLI & Python API)

```powershell
# Desktop GUI
python FavoritenExtraktor.py
# Or Windows launcher
START.bat

# Headless CLI (JSON output, zero GUI windows)
python FavoritenExtraktor.py --version
python FavoritenExtraktor.py inspect --input bookmarks.html --json
python FavoritenExtraktor.py export --input bookmarks.html --output ./exported_urls --json
python FavoritenExtraktor.py reverse --folder ./exported_urls --output ./restored.html --json
```

Run tests locally:

```powershell
pip install -r requirements-test.txt
python -m pytest -q
python -m ruff check .
```

---

<a id="sibling-ecosystem"></a>
## 7. Sibling Ecosystem

| Project | Organization | Scope | Repository |
|---|---|---|---|
| **RSS-BOOKSTORE** | `13upto200` | Chromium RSS/Atom bookmark extension with Native Messaging sync | [13upto200/RSS-BOOKSTORE](https://github.com/13upto200/RSS-BOOKSTORE) |
| **pic2pic** | `13upto200` | Local-first batch image converter desktop app & CLI | [13upto200/pic2pic](https://github.com/13upto200/pic2pic) |
| **PDFtoPDFocr** | `13upto200` | Local OCR document processing and searchable PDF creation | [13upto200/PDFtoPDFocr](https://github.com/13upto200/PDFtoPDFocr) |
| **SoftwareCenter** | `13upto200` | Desktop shortcut organizer, launcher, and application registry | [13upto200/SoftwareCenter](https://github.com/13upto200/SoftwareCenter) |
| **ExplorerPro** | `13upto200` | Advanced desktop file management and spatial organization | [13upto200/ExplorerPro](https://github.com/13upto200/ExplorerPro) |
| **CloudLockFixer** | `13upto200` | Diagnostic sensor and repair utility for cloud sync file locks | [13upto200/CloudLockFixer](https://github.com/13upto200/CloudLockFixer) |
| **filecommander-mcp** | `open201miles` | Model Context Protocol local filesystem bridge | [open201miles/filecommander-mcp](https://github.com/open201miles/filecommander-mcp) |

---

<a id="security-policy"></a>
## 8. Security Policy

Security invariants (`INV-LOCAL-01`, `INV-SEC-01`, `INV-FS-02`, `INV-FS-03`) and our 48-hour disclosure SLA are documented in [`SECURITY.md`](SECURITY.md).

---

<a id="license"></a>
## 9. License & Statutory Disclaimer (§ 521 BGB)

Licensed under the **MIT License** ([`LICENSE`](LICENSE)). Attribution and dependency notices are provided in [`NOTICE`](NOTICE) and [`THIRD_PARTY_LICENSES.txt`](THIRD_PARTY_LICENSES.txt).

> **Statutory Disclaimer (§ 521 BGB — German Civil Code / Gefälligkeitsrecht):** This software is provided free of charge without commercial compensation. Per § 521 BGB (*Haftung des Schenkers*), liability for material or title defects is limited to intentional misconduct (*Vorsatz*) and gross negligence (*grobe Fahrlässigkeit*). Use occurs at your own risk.
