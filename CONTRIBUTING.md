# Contributing to FavExtract / Mitwirken an FavExtract

Welcome! We welcome contributions to **FavExtract** (`13upto200/FavExtract` — Offline browser bookmark exporter and Windows `.url` roundtrip converter).

[English](#english) · [Deutsch](#deutsch)

---

## English

### 1. Quality Gates & Security Invariants
1. **Zero Network Egress (`INV-LOCAL-01`):** Core parsing, URL sanitization, `.url` writing, HTML generation, CLI, and GUI remain 100% offline with zero telemetry.
2. **Stdlib Core Independence:** Keep core runtime free of mandatory third-party packages (`tkinterdnd2` remains optional for drag-and-drop).
3. **Strict URL Allowlist (`INV-SEC-01`):** Every external URL written to `.url` or exported to HTML must pass `normalize_http_url()` (single-line `http://` or `https://` only; no `\r`/`\n`, no `javascript:`, `file:`, `data:`, `place:`).
4. **Windows Path & CRLF Safety (`INV-FS-02` / `INV-FS-03`):** Preserve `WINDOWS_RESERVED_NAMES` sanitization, `OSError` per-item isolation in `save_as_files` / `export_tree_to_url_folder`, single `\r\n` endings in `.url` files, and non-destructive `ensure_unique_path()` numbering.
5. **100% Headless Regression Suite:** Run `pytest`, `ruff check .`, and `python -m compileall -q .` before submitting changes.

### 2. Local Development Workflow
```bash
git clone https://github.com/13upto200/FavExtract.git
cd FavExtract
pip install -r requirements-test.txt
python -m pytest -ra -v
python -m ruff check .
python -m compileall -q .
```

### 3. Statutory Disclaimer (§ 521 BGB)
This software is provided free of charge. Per § 521 BGB (*Haftung des Schenkers*), liability for material or title defects is limited to intent (*Vorsatz*) and gross negligence (*grobe Fahrlässigkeit*).

---

## Deutsch

### 1. Qualitäts- & Sicherheitsinvarianten
1. **Null Datenausleitung (`INV-LOCAL-01`):** Parsing, URL-Prüfung, `.url`-Export, HTML-Rückexport, CLI und GUI bleiben zu 100 % offline ohne Telemetrie.
2. **Stdlib-Kern ohne Pflichtpakete:** Der Kern bleibt ohne externe Pflichtabhängigkeiten lauffähig (`tkinterdnd2` bleibt rein optional).
3. **Strikte URL-Allowlist (`INV-SEC-01`):** Jede exportierte URL muss `normalize_http_url()` bestehen (nur einzeiliges `http://` oder `https://`, kein `\r`/`\n`, kein `javascript:`, `file:`, `data:`, `place:`).
4. **Windows-Pfad- & CRLF-Sicherheit (`INV-FS-02` / `INV-FS-03`):** Schutz reservierter Windows-Gerätenamen, `OSError`-Isolierung je Eintrag in `save_as_files` / `export_tree_to_url_folder`, einfache `\r\n`-Zeilenenden in `.url`-Dateien und nicht-destruktive Kollisionszählung erhalten.
5. **Vollständige Test- & Lint-Prüfung:** Vor Änderungen stets `pytest`, `ruff check .` und `python -m compileall -q .` grün ausführen.

### 2. Lokaler Entwicklungsablauf
```bash
git clone https://github.com/13upto200/FavExtract.git
cd FavExtract
pip install -r requirements-test.txt
python -m pytest -ra -v
python -m ruff check .
python -m compileall -q .
```

### 3. Gesetzlicher Haftungsausschluss (§ 521 BGB)
Diese Software wird unentgeltlich bereitgestellt. Gemäß § 521 BGB (*Haftung des Schenkers*) beschränkt sich die Haftung für Sach- und Rechtsmängel auf Vorsatz und grobe Fahrlässigkeit.
