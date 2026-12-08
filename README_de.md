# FavExtract — Lokaler Lesezeichen- & Windows-`.url`-Konverter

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

> **Offline-Konverter zwischen Browser-Lesezeichenexporten (Netscape HTML / Firefox JSON) und Windows-`.url`-Ordnerstrukturen mit interaktiver Baumauswahl, Headless-CLI, HTTP(S)-Allowlist-Schutz und reinem Python-Stdlib-Kern.**

Maschinenlesbarer Einstieg: [`SKILL.md`](SKILL.md) · [`llms.txt`](llms.txt) · [`llm.txt`](llm.txt) · [`SECURITY.md`](SECURITY.md) · [`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md)

---

## Schnellnavigation

- [1. Schnellübersicht](#schnellübersicht)
- [2. Abgrenzung zu RSS-BOOKSTORE](#abgrenzung-zu-rss-bookstore)
- [3. Funktionen](#funktionen)
- [4. Architektur & Ablauf](#architektur)
- [5. Voraussetzungen & Installation](#installation)
- [6. Bedienung (GUI, CLI & Python-API)](#bedienung)
- [7. Geschwister-Ökosystem](#geschwister-ökosystem)
- [8. Sicherheitsrichtlinie](#sicherheitsrichtlinie)
- [9. Lizenz & Haftungsausschluss](#lizenz)

---

<a id="schnellübersicht"></a>
## 1. Schnellübersicht

| Eigenschaft | Details |
|---|---|
| **App-Name** | `FavExtract` (`13upto200/FavExtract`) |
| **Aktive Version** | `v1.0.0` |
| **Eingabeformate** | Chrome/Edge Netscape-Bookmark-HTML (`utf-8-sig`, `utf-8`, `cp1252`, `latin-1`), Firefox-JSON, Windows-`.url`-Ordner |
| **Ausgaben** | Windows-`.url`-Ordnerbaum (einfaches `\r\n`), Zwischenablage-Listen, Netscape-Bookmark-HTML |
| **Kernabhängigkeiten** | Reine Python-Standardbibliothek `>=3.10` (optional `tkinterdnd2` für Drag & Drop) |
| **Schutzmechanismen** | Strikte `http(s)://`-Allowlist (`normalize_http_url`), CR/LF-Injektionsschutz, Windows-Gerätenamenschutz, Symlink-Filter |
| **Lizenz** | MIT-Lizenz ([`LICENSE`](LICENSE), [`NOTICE`](NOTICE), [`THIRD_PARTY_LICENSES.txt`](THIRD_PARTY_LICENSES.txt)) |

---

<a id="abgrenzung-zu-rss-bookstore"></a>
## 2. Abgrenzung zu `13upto200/RSS-BOOKSTORE`

Obwohl [`13upto200/RSS-BOOKSTORE`](https://github.com/13upto200/RSS-BOOKSTORE) die gehärteten URL- und Dateinamen-Hilfsfunktionen von FavExtract (`favextract_core.py`) in einer Browser-Extension mit Native-Messaging-Host für laufende Feed-/Lesezeichensynchronisierung nutzt, deckt **FavExtract** eigenständige Desktop- und CLI-Aufgaben ab, für die `RSS-BOOKSTORE` kein Ersatz ist:

- **Ad-hoc-Dateikonvertierung ohne Extension:** HTML- oder Firefox-JSON-Exporte lassen sich direkt offline verarbeiten, ohne eine Browser-Erweiterung einzurichten.
- **Interaktive Teilmengen-Auswahl (`Tkinter`-Treeview):** Einzelne Links oder ganze Unterordner vor dem Export gezielt an- oder abwählen (`checked` / `mixed` / `unchecked`).
- **Flexible Zwischenablage:** Ausgewählte URLs direkt mit Zeilenwechsel, Komma, Semikolon oder Leerzeichen formatiert kopieren.
- **Rückweg `.url → HTML`:** Bestehende Windows-`.url`-Ablagen verlustfrei in eine standardisierte Browser-Importdatei zurückwandeln.

---

<a id="funktionen"></a>
## 3. Funktionen

- **Automatische Browser-Formaterkennung:** Liest Netscape-Bookmark-HTML (Chrome/Edge) mit mehrstufigem Encoding-Fallback sowie Firefox-JSON unter Überspringen von `place:`-Sonder-URIs und Trennlinien.
- **Komfortable Desktop-GUI:** Doppelklick oder Leertaste zum Umschalten ganzer Ordner, optionales Drag & Drop (`tkinterdnd2`), DPI-Unterstützung unter Windows und integriertes App-Icon.
- **Robuste Windows-`.url`-Erzeugung:** Einheitliches `\r\n`, automatische Kollisionszählung (` (2)`, ` (3)`), Bereinigung ungültiger Pfadzeichen, Schutz für `CON`/`PRN`/`AUX`/`NUL`/`COM1–9`/`LPT1–9` und `OSError`-Isolierung pro Datei.
- **HTTP(S)-Allowlist & Anti-Injektion:** Filtert `javascript:`, `file:`, `data:`, `place:` und CR/LF-Manipulationen zuverlässig vor dem Schreiben von `.url`- oder HTML-Dateien heraus.
- **Dual-Use für Mensch & LLM (P-022):** Startet ohne Parameter als GUI und bietet zusätzlich eine strukturierte Headless-CLI (`inspect`, `export`, `reverse`, `--version`) mit `--json`-Ausgabe.

---

<a id="architektur"></a>
## 4. Architektur & Ablauf

```mermaid
graph TD
    A["Eingabe (Netscape HTML / Firefox JSON / .url-Ordner)"] -->|"detect_bookmark_format"| B["Parser-Kern (HTMLParser / JSON-Loader)"]
    B --> C["BookmarkNode-Baum (Ordner & Links)"]
    C --> D{"Aufrufmodus"}
    D -->|"Ohne Parameter"| E["Tkinter-Treeview-GUI + Drag-and-Drop"]
    D -->|"CLI-Argumente / Python-API"| F["Headless-CLI (inspect / export / reverse)"]
    E -->|"normalize_http_url + sanitize_filename"| G["Windows-.url-Export / Zwischenablage / HTML-Rückweg"]
    F -->|"normalize_http_url + sanitize_filename"| G
    G -->|"ensure_unique_path + OSError-Schutz"| H["Nicht-destruktive lokale Ausgabe"]
```

```mermaid
sequenceDiagram
    autonumber
    actor User as Mensch oder Agent
    participant App as FavExtract CLI oder GUI
    participant Guard as URL- und Dateinamensschutz
    participant FS as Lokales Dateisystem
    User->>App: Netscape-HTML oder Firefox-JSON übergeben
    App->>App: Encoding erkennen und BookmarkNode-Baum aufbauen
    loop Für jedes gewählte Lesezeichen
        App->>Guard: http(s)-URL via normalize_http_url prüfen
        Guard-->>App: Einzeilige URL oder unsicheres Schema verwerfen
        App->>Guard: Pfadsegmente bereinigen und Kollision prüfen
        App->>FS: .url-Datei mit einfachem CRLF schreiben
    end
    User->>App: Optionaler Rückexport (.url-Ordner nach HTML)
    App->>FS: .url-Dateien ohne Symlinks einlesen
    App->>FS: Importierbares Netscape-HTML schreiben
```

---

<a id="installation"></a>
## 5. Voraussetzungen & Installation

- **Python:** `3.10`, `3.11`, `3.12` oder `3.13` (ausschließlich Standardbibliothek; `tkinterdnd2` optional).
- **Betriebssystem:** Primär Windows 10/11 für native `.url`-Verknüpfungen; Parser, CLI und HTML-Rückkonvertierung laufen ebenso unter Linux und macOS.

```powershell
git clone https://github.com/13upto200/FavExtract.git
cd FavExtract
pip install -r requirements.txt
pip install -e .
```

### Mit deinem LLM installieren

Kopiere diesen Prompt in deinen KI-Codierassistenten (siehe [`llms.txt`](llms.txt) und [`SKILL.md`](SKILL.md)):

```text
Klone https://github.com/13upto200/FavExtract.git, installiere die Abhängigkeiten mit `pip install -e .` und `pip install -r requirements-test.txt`, lies `SKILL.md` sowie `llms.txt` und prüfe die lokale Funktion mit `python FavoritenExtraktor.py --version` und `python -m pytest -q`.
```

---

<a id="bedienung"></a>
## 6. Bedienung (GUI, CLI & Python-API)

```powershell
# Desktop-GUI starten
python FavoritenExtraktor.py
# Oder Windows-Starter nutzen
START.bat

# Headless-CLI (JSON-Ausgabe, ohne GUI-Fenster)
python FavoritenExtraktor.py --version
python FavoritenExtraktor.py inspect --input bookmarks.html --json
python FavoritenExtraktor.py export --input bookmarks.html --output ./exported_urls --json
python FavoritenExtraktor.py reverse --folder ./exported_urls --output ./restored.html --json
```

Tests und Linter lokal ausführen:

```powershell
pip install -r requirements-test.txt
python -m pytest -q
python -m ruff check .
```

---

<a id="geschwister-ökosystem"></a>
## 7. Geschwister-Ökosystem

| Projekt | Organisation | Einsatzbereich | Repository |
|---|---|---|---|
| **RSS-BOOKSTORE** | `13upto200` | Chromium-RSS/Atom-Lesezeichen-Extension mit Native-Messaging-Sync | [13upto200/RSS-BOOKSTORE](https://github.com/13upto200/RSS-BOOKSTORE) |
| **pic2pic** | `13upto200` | Lokaler Batch-Bildkonverter als Desktop-App & CLI | [13upto200/pic2pic](https://github.com/13upto200/pic2pic) |
| **PDFtoPDFocr** | `13upto200` | Lokale Texterkennung (OCR) für durchsuchbare PDF-Dokumente | [13upto200/PDFtoPDFocr](https://github.com/13upto200/PDFtoPDFocr) |
| **SoftwareCenter** | `13upto200` | Desktop-Programmstarter und lokale Werkzeugverwaltung | [13upto200/SoftwareCenter](https://github.com/13upto200/SoftwareCenter) |
| **ExplorerPro** | `13upto200` | Erweiterte lokale Dateiverwaltung und Desktop-Organisation | [13upto200/ExplorerPro](https://github.com/13upto200/ExplorerPro) |
| **CloudLockFixer** | `13upto200` | Diagnose- und Reparaturwerkzeug für Cloud-Sync-Sperrdateien | [13upto200/CloudLockFixer](https://github.com/13upto200/CloudLockFixer) |
| **filecommander-mcp** | `open201miles` | Lokale Dateisystem-Brücke über das Model Context Protocol | [open201miles/filecommander-mcp](https://github.com/open201miles/filecommander-mcp) |

---

<a id="sicherheitsrichtlinie"></a>
## 8. Sicherheitsrichtlinie

Alle Sicherheitsinvarianten (`INV-LOCAL-01`, `INV-SEC-01`, `INV-FS-02`, `INV-FS-03`) sowie das 48-Stunden-Meldeverfahren stehen in [`SECURITY.md`](SECURITY.md).

---

<a id="lizenz"></a>
## 9. Lizenz & Haftungsausschluss (§ 521 BGB)

Veröffentlicht unter der **MIT-Lizenz** ([`LICENSE`](LICENSE)). Weitere Hinweise und Drittanbieter-Lizenzen finden sich in [`NOTICE`](NOTICE) und [`THIRD_PARTY_LICENSES.txt`](THIRD_PARTY_LICENSES.txt).

> **Gesetzlicher Haftungsausschluss (§ 521 BGB — Gefälligkeitsrecht):** Diese Software wird unentgeltlich bereitgestellt. Gemäß § 521 BGB (*Haftung des Schenkers*) ist die Haftung für Sach- und Rechtsmängel auf Vorsatz und grobe Fahrlässigkeit beschränkt. Die Nutzung erfolgt auf eigene Gefahr.
