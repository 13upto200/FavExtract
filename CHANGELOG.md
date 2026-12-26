# Changelog

All notable changes to **FavExtract** (`13upto200/FavExtract`) will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Fixed
- `parse_firefox_json()` now reads UTF-8 with BOM (`utf-8-sig`) and rejects non-object JSON roots with a clear `ValueError`.
- `_firefox_node_to_bookmark()` now safely skips malformed/non-dict entries, `text/x-moz-place-separator` items, and `place:` URIs regardless of node `type` or case.
- `write_url_file()` now enforces the 180-character filename cap including the `.url` extension and writes exclusively (`'x'`) with collision retry to prevent overwrites.
- `read_url_file()` now falls back across `utf-8-sig`, `utf-8`, `cp1252`, and `latin-1`, ignores comment lines, and only accepts `URL=` entries inside `[InternetShortcut]`.
- `_escape_html()` now escapes single quotes (`&#39;`) and collapses embedded CR/LF newlines so exported HTML stays single-line per entry.
- `App._parse_drop_data()` now handles mixed braced and plain drag-and-drop file path lists.

### Added
- `tests/test_parser_export_roundtrip.py` covering Firefox JSON edge cases, Netscape HTML deep nesting/entities/malformed inputs, `.url` integrity (`cp1252`, INI section guard, no-overwrite, length bound), drop-data parsing, and full CLI E2E roundtrips.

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
