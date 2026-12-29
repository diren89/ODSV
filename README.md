<a href="https://diren89.github.io/ODSV/">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset=".github/banner/readme-dark.png">
    <img src=".github/banner/readme-light.png" width="1280" alt="ODSV, das Design-System für Websites, Dashboards und Präsentationen. Daneben ein Liniendiagramm mit Beispieldaten, ein Umschalter aus Glas und ein gelber Hauptbutton.">
  </picture>
</a>

# ODSV – Design-System v2.3.0

Bedienung aus Glas, deckende Karten, Gelb nur für die Hauptaktion. Für Websites, Dashboards und Präsentationen. Den Stil bis 1.x (dunkel, gesperrte Versalien) gibt es weiter: `<html data-material="classic">`; Folien nutzen ihn immer.

**AI-Agents beginnen mit [`AGENTS.md`](AGENTS.md)**, Menschen mit der Referenzseite `web/index.html` und [`SPEC.md`](SPEC.md).

| Ordner/Datei | Inhalt |
|---|---|
| `AGENTS.md`, `llms.txt` | Einstieg für AI-Agents: Entscheidungsbaum, Muss-Regeln, Ablauf, Inhaltsgrenzen, Definition of Done |
| `CONTRIBUTING.md`, `CLAUDE.md` | Beitragen (Zweig, Prüfung, Version, Pull Request) und Arbeiten im Repo (Quellen vs. erzeugte Dateien) |
| `SPEC.md` | Vollständige Spezifikation (Prinzipien, Farbe, Typo, Raster, Komponenten, Dashboards, Diagramme, Folien, Bewegung, Barrierefreiheit, Agenten-Schnittstelle) |
| `GAPS.md` | Lückenanalysen und Prüfberichte |
| `tokens/` | `tokens.json` (Quelle, DTCG, alle Tokens beschrieben), `tokens.css`, `pptx.json` |
| `catalog/` | erzeugt: Komponenten (`components.json`, `COMPONENTS.md`), Diagrammformen (`charts.json`), Klassen, Icons, Tokens flach, Folienlayouts; von Hand: `js-api.md`; Quellen in `catalog/src/` |
| `web/` | `odsv.css`, `odsv.js`, `odsv-charts.js`, `icons.svg` (Icons + 18 Signets), `signets/` (SVG-Dateien), Referenzseite, Beispiele |
| `templates/` | Startvorlagen: `website.html`, `dashboard.html`, `detail.html` (Detailseite zu einem Eintrag), `deck_example.py` |
| `pptx/` | `ODSV-Vorlage.potx` (16 Layouts), Beispielpräsentation, `odsv_pptx.py` (Helfer), `signets/` (Folienbilder) |
| `tools/` | Erzeuger und Prüfungen, `validate.sh` führt alles aus; `odsv.py` ist die CLI für Agents |
| `tests/vibe/` | Vibe-Tests: Prompts mit verdeckten Erwartungen, Lauf mit einem Agent (`run.py`) und gleiche Bewertung für alle Varianten (`score.py`) |
| `tools/build_site.py`, `tools/site/` | Website im Stil eines Komponenten-Explorers (Storys mit Theme, Breite und Code, Tokens, Icons, Signets, Richtlinien); erzeugt `site/` |

Beiträge per Zweig und Pull Request nach [`CONTRIBUTING.md`](CONTRIBUTING.md). Änderungen immer in den Quellen (Liste in [`CLAUDE.md`](CLAUDE.md): u. a. `tokens/tokens.json`, `web/odsv.css`, `web/odsv-charts.js`, `catalog/src/*.meta.py`), danach `bash tools/validate.sh`.

## Releasenotes

Aktuelle Version: **2.3.0** (29.12.2026). Details in [`SPEC.md`](SPEC.md) Kapitel 14, jede Version ist als Git-Tag (`v1.2.0` usw.) abrufbar.

| Version | Datum | Was ist neu |
|---|---|---|
| **2.3.0** | 29.12.2026 | **Neue Grundfarbe:** Edles Dunkelgrau (Graphit) ersetzt im Web das Blau, im hellen Theme Silbergrau. Der Seitenkopf zeigt graue Wellen statt Himmel. Blau bleibt nur in Diagrammen und beim Status Info. Klassen und Markup sind unverändert; Folien, Druck und classic ebenso. |
| **2.2.1** | 27.12.2026 | **Korrektur:** Mehrzeilige Eingabefelder und mehrzeilige Toasts haben im Glas-Stil normale Ecken statt einer Pillenform, die Lade-Pille steht in normaler Schreibweise. Die HTML-Prüfung warnt, wenn ein Button als Auswahl dient und den gewählten Zustand nicht zeigt. |
| **2.2.0** | 27.12.2026 | **Neu:** Alle 18 Signets im Glas-Stil: feine Linie, Glasscheibe, Punkt, passend zum hellen und dunklen Theme. IDs und Markup bleiben gleich; Folien, Druck und classic behalten die bisherigen Zeichen. |
| **2.1.0** | 27.12.2026 | **Neu:** Listenpunkte sind im Web pink statt gelb. Gelb steht damit nur noch für das, worauf es ankommt, zum Beispiel den Hauptbutton. |
| **2.0.2** | 27.12.2026 | **Korrektur:** Listenpunkte, aktive Marker und Zeichnungsmarken sind im hellen Theme dunkelgold statt hellgelb und damit gut sichtbar. |
| **2.0.1** | 27.12.2026 | **Korrekturen:** Menü-Button der Website sitzt mittig, Sonne/Mond einheitlich, größere Touch-Ziele; die HTML-Prüfung meldet verrutschte Icons in Icon-Buttons. |
| **2.0.0** | 27.12.2026 | **Glas ist der neue Standard im Web:** durchscheinende Bedienung, deckende Karten, normale Schreibweise, Pink als erste Diagrammfarbe, Himmel für Einstiege. Bestehende Seiten ändern ihr Aussehen; `<html data-material="classic">` behält den bisherigen Stil. Folien und Druck unverändert |
| 1.4.0 | 02.12.2026 | Agent-CLI `tools/odsv.py` (build, search, component, chart) und Vibe-Tests in `tests/vibe/`, die messen, wie gut Agents mit ODSV bauen. Keine Token-Änderung |
| 1.3.0 | 30.11.2026 | Dashboards mit Detailseiten: Vorlage `templates/detail.html`, Pager, Seitenrhythmus, Muster „Offene Fragen“, Status-KPI; Korrekturen für Fakten-Karte, Badge und Wortmarke; Einzeldatei mit `tools/inline.js`. Keine Token-Änderung |
| 1.2.0 | 23.11.2026 | Themen-Signet Schwarm (`odsv-signet-swarm`, Gruppe Technik). Keine Token-Änderung |
| 1.1.0 | 17.11.2026 | Analyse-Diagramme: zehn neue Formen in `odsv-charts.js` mit Tastatur, Tabellenansicht und Legende als Schalter. Keine Token-Änderung |
| 1.0.0 | 17.11.2026 | Erste Fassung: Tokens, Komponenten, helles Theme, Folienvorlage mit 16 Layouts, 17 Signets |

## Bestehende Anwendungen umstellen

`python3 tools/migrate.py PFAD` zeigt, welche ODSV-Dateien ein Projekt nutzt und was zu tun ist. Mit `--to KOPIE` entsteht eine umgestellte Vorschau, mit `--write` wird umgestellt (mit Sicherung), mit `--undo` geht es zurück. Themes für andere Programme lesen `tokens/theme-glass.css`. Anleitung: [`MIGRATION.md`](MIGRATION.md).

## Website

`python3 tools/build_site.py` erzeugt `site/`: reines HTML, CSS und JS, läuft direkt per Doppelklick auf `site/index.html` oder auf jedem statischen Host. Zum lokalen Ansehen über HTTP: `python3 -m http.server -d site`.
Veröffentlichen über GitHub Pages: `.github/workflows/pages.yml` baut und veröffentlicht bei jedem Push auf `main` (einmalig unter Settings → Pages die Quelle „GitHub Actions“ wählen). `site/` wird nicht eingecheckt.

## Lizenz

MIT, siehe [LICENSE](LICENSE).
