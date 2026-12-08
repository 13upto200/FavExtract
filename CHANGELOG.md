# Changelog

All notable changes to **FavExtract** (`13upto200/FavExtract`) will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2026-12-08

### Added
- Initial public open-source release under `13upto200/FavExtract` (MIT License).
- Netscape bookmark HTML (`Chrome` / `Edge`) and Firefox bookmark JSON (`place:` skipping) parsers with multi-encoding fallback (`utf-8-sig`, `utf-8`, `cp1252`, `latin-1`).
- Interactive Tkinter Treeview selector (`checked`, `unchecked`, `mixed`), optional `tkinterdnd2` drag-and-drop, and flexible clipboard exporter.
- Windows `.url` shortcut export preserving folder hierarchies and single-CRLF `[InternetShortcut]\r\nURL=...\r\n` formatting, plus `.url` folder to Netscape HTML reverse conversion.
- Headless CLI (`--version`, `inspect --json`, `export --json`, `reverse --json`) and importable Python API with P-022 documentation (`SKILL.md`, `llms.txt`, `llm.txt`).
- Comprehensive headless test suite covering parser encoding fallbacks, URL sanitization, collision avoidance, CRLF integrity, CLI JSON output, and metadata contracts.
- Multi-OS GitHub Actions CI matrix (`windows-latest`, `ubuntu-latest`, `macos-latest` on Python 3.10–3.13).

### Security
- Enforced `normalize_http_url()` (`http://` and `https://` allowlist; blocks CR/LF section-injection payloads, `javascript:`, `file:`, `data:`, and `place:` schemes).
- Guarded Windows reserved device names (`CON`, `PRN`, `AUX`, `NUL`, `COM1–COM9`, `LPT1–LPT9`) and illegal path characters in `sanitize_filename()`.
- Added symlink skipping in `scan_url_folder()` and symlink rejection in the headless CLI.
