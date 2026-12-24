# Security Policy / Sicherheitsrichtlinie

> **Response times:** This is a small open-source project. All response times named in this repository are goals, not commitments.
>
> **Antwortzeiten:** Dies ist ein kleines Open-Source-Projekt. Alle in diesem Repository genannten Antwortzeiten sind Ziele, keine Zusagen.

[English](#english) | [Deutsch](#deutsch)

---

<a name="english"></a>
## English

### Supported Versions

| Version | Supported | Status |
|---------|-----------|--------|
| `1.0.x` | :white_check_mark: | Active Security Support |
| `< 1.0.0` | :x: | Pre-release / End of Life |

### Reporting a Vulnerability

If you discover a potential security vulnerability in FavExtract, please do **not** open a public issue. Use coordinated disclosure:

1. **GitHub Private Vulnerability Reporting (Preferred):**
   Open a confidential report at [Security > Advisories > Report a vulnerability](https://github.com/13upto200/FavExtract/security/advisories/new).
2. **Direct Contact:**
   Send an email to `kontakt@lukas-geiger-ai.de`.

Please include:
- Steps to reproduce the issue
- Sample bookmark HTML/JSON or `.url` input (with private URLs redacted)
- FavExtract version, Python version, and operating system

### Response SLA

- **Initial Response & Confirmation:** Within **48 hours**.
- **Triage & Severity Assessment:** Within **5 business days**.
- **Remediation & Patch Release:** Coordinated fix published via GitHub release and advisory.

### Core Security Invariants

1. **100% Local-First & Zero Network Egress (`INV-LOCAL-01`):**
   FavExtract never opens network sockets, sends telemetry, or uploads bookmark files.
2. **HTTP(S) Allowlist & CRLF Injection Guard (`INV-SEC-01`):**
   `normalize_http_url()` permits strictly single-line `http://` and `https://` targets, rejecting `javascript:`, `file:`, `data:`, `place:`, and CR/LF section-injection payloads in both `.url` exports and HTML reverse exports.
3. **Windows Filename & Reserved-Name Hardening (`INV-FS-02`):**
   `sanitize_filename()` strips Windows-forbidden characters and control bytes (`0x00–0x1F`), guards Windows reserved device names (`CON`, `PRN`, `AUX`, `NUL`, `COM1–COM9`, `LPT1–LPT9`), bounds path lengths, and skips symlinks (`scan_url_folder`, headless CLI).
4. **Non-Destructive Collision Avoidance (`INV-FS-03`):**
   `ensure_unique_path()` appends ` (2)`, ` (3)` rather than overwriting existing `.url` shortcuts.
5. **Unprivileged User Mode (`INV-SEC-02`):**
   Runs in standard user space without administrative privileges.

---

<a name="deutsch"></a>
## Deutsch

### Unterstützte Versionen

| Version | Unterstützt | Status |
|---------|-------------|--------|
| `1.0.x` | :white_check_mark: | Aktiver Sicherheits-Support |
| `< 1.0.0` | :x: | Vorabstand / End of Life |

### Melden einer Schwachstelle

Wenn du eine Sicherheitslücke in FavExtract vermutest, eröffne bitte **kein** öffentliches Issue:

1. **GitHub Private Vulnerability Reporting (Bevorzugt):**
   Erstelle einen vertraulichen Bericht über [Security > Advisories > Report a vulnerability](https://github.com/13upto200/FavExtract/security/advisories/new).
2. **Direkter Kontakt:**
   Sende eine E-Mail an `kontakt@lukas-geiger-ai.de`.

Bitte füge möglichst bei:
- Schritte zur Reproduktion
- Bereinigte Beispiel-HTML-/JSON- oder `.url`-Eingabe ohne private URLs
- FavExtract-Version, Python-Version und Betriebssystem

### Reaktionszeiten (SLA)

- **Erste Rückmeldung:** Innerhalb von **48 Stunden**.
- **Triage & Risikobewertung:** Innerhalb von **5 Werktagen**.
- **Behebung & Patch:** Koordinierter Fix per GitHub-Advisory und Release.

### Zentrale Sicherheitsinvarianten

1. **100 % Local-First & Null Datenausleitung (`INV-LOCAL-01`):**
   FavExtract baut keinerlei Netzwerkverbindungen auf, versendet keine Telemetrie und lädt keine Lesezeichen hoch.
2. **HTTP(S)-Allowlist & CRLF-Injektionsschutz (`INV-SEC-01`):**
   `normalize_http_url()` akzeptiert ausschließlich einzeilige `http://`- und `https://`-URLs und weist `javascript:`, `file:`, `data:`, `place:` sowie CR/LF-Injektions payloads sowohl beim `.url`-Export als auch beim HTML-Rückexport ab.
3. **Windows-Dateinamen- & Gerätenamen-Härtung (`INV-FS-02`):**
   `sanitize_filename()` bereinigt ungültige Zeichen sowie Steuerzeichen (`0x00–0x1F`), schützt Windows-Gerätenamen (`CON`, `PRN`, `AUX`, `NUL`, `COM1–COM9`, `LPT1–LPT9`), begrenzt Pfadlängen und überspringt Symlinks (`scan_url_folder`, Headless-CLI).
4. **Nicht-destruktiver Kollisionsschutz (`INV-FS-03`):**
   `ensure_unique_path()` vergibt Zähler-Suffixe ` (2)`, ` (3)`, statt bestehende `.url`-Dateien zu überschreiben.
5. **Unprivilegierter Betrieb (`INV-SEC-02`):**
   Läuft mit normalen Benutzerrechten ohne UAC-Elevation.
