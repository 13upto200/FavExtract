---
name: favextract
description: "Lokaler, offline arbeitender Lesezeichen-Konverter (Tkinter-GUI, Headless-CLI & Python-API) zwischen Netscape-Bookmark-HTML (Chrome/Edge), Firefox-JSON und Windows-.url-Verknüpfungsordnern mit striktem HTTP(S)- und Dateinamensschutz."
version: "1.0.0"
---

# FavExtract — Produkt-Skill (Mensch & LLM)

- **Name:** `FavExtract` (`FavoritenExtraktor`)
- **Repository:** `https://github.com/13upto200/FavExtract`
- **Version:** `1.0.0` (Stand: `2026-12-08`)
- **Lizenz & Sicherheit:** MIT ([`LICENSE`](LICENSE), Attribution [`NOTICE`](NOTICE), SBOM [`THIRD_PARTY_LICENSES.txt`](THIRD_PARTY_LICENSES.txt)), strikt lokal (**Zero-Egress**, [`SECURITY.md`](SECURITY.md)).
- **Abgrenzung zu `13upto200/RSS-BOOKSTORE`:** Während [`13upto200/RSS-BOOKSTORE`](https://github.com/13upto200/RSS-BOOKSTORE) als Chromium-Extension plus Native-Messaging-Host fortlaufend RSS/Atom-Feeds und Browser-Synchronisierung verwaltet, ist **FavExtract** der eigenständige Desktop-, CLI- und GUI-Rundreise-Konverter für exportierte HTML-/Firefox-JSON-Dateien, Zwischenablagen und `.url → HTML`-Rückmigration.

## Wann einsetzen — und wann nicht

**Sinnvoller Einsatz:**
- Einmalige oder selektive Extraktion aus Browser-Lesezeichenexporten (Netscape HTML aus Chrome/Edge oder JSON aus Firefox) in geordnete Windows-`.url`-Ordnerstrukturen.
- Kopieren ausgewählter Teilbäume in die Zwischenablage (Zeilenwechsel, Komma, Semikolon, Leerzeichen).
- Rückkonvertierung vorhandener `.url`-Ordnerstrukturen in eine browserimportierbare Netscape-HTML-Datei (`reverse`).

**Grenzen:**
- Keine dauerhafte Live-Browser-Synchronisierung und keine Feed-Abfrage (dafür gibt es [`13upto200/RSS-BOOKSTORE`](https://github.com/13upto200/RSS-BOOKSTORE)).
- Akzeptiert aus Sicherheitsgründen ausschließlich einzeilige `http://`- und `https://`-Ziele (`normalize_http_url`); `javascript:`, `file:`, `data:`, `place:` und CR/LF-Injektionen werden herausgefiltert.

## Voraussetzungen & Installation

- **Python:** `>= 3.10` (ausschließlich Python-Standardbibliothek im Kern; optional `tkinterdnd2` für GUI-Drag-and-Drop).
- **Installation:**
  ```bash
  pip install -r requirements.txt
  # oder als Paket mit CLI-Einstiegspunkt `favextract`:
  pip install -e .
  ```

## Menschliche Nutzung (Desktop-GUI)

- **Start:** `python FavoritenExtraktor.py` (ohne Argumente) oder [`START.bat`](START.bat).
- **Bedienung:** Lesezeichendatei (`.html`, `.htm`, `.json`) öffnen oder per Drag & Drop ablegen, Ordner/Links im Baum markieren und als `.url`-Ordnerbaum oder über die Zwischenablage exportieren; alternativ `.url → HTML` für die Rückrichtung wählen.

## Maschinelle Aufrufe (Headless-CLI & Python-API)

Im Headless-CLI-Modus öffnet sich **kein** Tkinter-Fenster.

### CLI-Kommandos

```bash
# Version und Hilfe
python FavoritenExtraktor.py --version
python FavoritenExtraktor.py --help

# Exportdatei (HTML oder Firefox JSON) strukturanalytisch prüfen
python FavoritenExtraktor.py inspect --input bookmarks.html --json

# HTML/JSON-Lesezeichen als Windows-.url-Ordnerbaum exportieren
python FavoritenExtraktor.py export --input bookmarks.html --output ./exported_urls --json

# .url-Ordnerbaum zurück in Netscape-HTML wandeln
python FavoritenExtraktor.py reverse --folder ./exported_urls --output ./restored.html --json
```

### Python-API

```python
from FavoritenExtraktor import (
    parse_bookmarks_auto,
    export_tree_to_url_folder,
    scan_url_folder,
    export_bookmarks_html,
    normalize_http_url,
)

tree = parse_bookmarks_auto("bookmarks.html")
result = export_tree_to_url_folder(tree, "./exported_urls")
```

## Nebenwirkungen & Exitcodes

- **Dateisystem:** `export` legt `.url`-Dateien unter dem Zielordner an; Kollisionen erhalten ` (2)`, ` (3)` ohne Überschreiben. `reverse` erzeugt ausschließlich die angegebene HTML-Datei.
- **Symlink-Schutz:** Symlinks auf Eingaben/Ausgaben und beim Ordner-Scan werden fail-closed abgewiesen bzw. übersprungen.
- **Exitcodes:** `0` = Erfolg; `1` = fehlende/ungültige Eingabe, Symlink-Verstoß, Schreibfehler oder keine gültigen `.url`-Dateien bei `reverse`; `2` = ungültige CLI-Argumente.

## Weiterführende Dateien

- [`llms.txt`](llms.txt) — Kanonischer KI-/LLM-Kurzindex
- [`llm.txt`](llm.txt) — Kompatibilitätsverweis auf `llms.txt` und `SKILL.md`
- [`README.md`](README.md) · [`README_de.md`](README_de.md) — Zweisprachige Dokumentation
- [`SECURITY.md`](SECURITY.md) — Sicherheitsinvarianten & Meldeweg
