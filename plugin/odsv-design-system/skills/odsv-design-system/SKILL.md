---
name: "odsv-design-system"
description: "DEFAULT-Designsystem ODSV für Websites, Dashboards, HTML-Berichte, Themes und PowerPoint-Decks (Web: Material Glas; Folien: dunkel, Versalien). Nutzen für neue UI, für das Umstellen bestehender ODSV-Seiten auf Glas und für Folien, außer das Projekt hat ein eigenes DESIGN.md."
---

# ODSV Design-System

Die Inhalte (Tokens, CSS, JS, Vorlagen, Katalog) liegen im ODSV-Repo, nicht in diesem Skill.
Immer von dort lesen und einbinden, nie aus dem Gedächtnis nachbauen.

## 0. ODSV-Ordner finden (`$ODSV`)

1. **Lokal:** `~/.config/opencode/scripts/odsv/` (in Claude Desktop, wenn `~/.config/opencode` verbunden ist: `$HOME/mnt/opencode/scripts/odsv/`).
2. **Sonst:** `git clone --depth 1 https://github.com/diren89/odsv odsv` in den Arbeitsordner; diesen Klon nur lesen.

Nur bei Ort 1 mit Shell auf dem Rechner:
- Aktualisieren: `bash ~/.config/opencode/odsv-env/update.sh`. Ändert sich die Version, kurz nennen, was neu ist.
- Werkzeuge: `source ~/.config/opencode/odsv-env/env.sh` (Playwright, Python-Pakete, Chrome-Pfad).

Fehlen Pakete, nennen statt raten.

## 1. Version und Stil feststellen

Die Version steht in `$ODSV/tokens/tokens.json` → `$extensions.odsv.version`. Der Stil hängt daran:

| Version | Web | Folien, Druck |
|---|---|---|
| ab 2.0 | Material **Glas**, ohne Attribut: durchscheinende Bedienung, deckende Karten, normale Schreibweise, Gelb nur für die Hauptaktion, Pink als erste Diagrammfarbe | classic |
| bis 1.x | **classic**: schwarzer Grund, gesperrte Versalien, ein gelber Akzent, keine Schatten | classic |

Bei Widerspruch gilt immer `$ODSV/AGENTS.md` der gefundenen Version, nicht dieser Skill.

## 2. Neu bauen

1. `$ODSV/AGENTS.md` lesen (Entscheidungsbaum, Muss-Regeln, Inhaltsgrenzen, „Fertig, wenn“). Schneller Einstieg: `python3 $ODSV/tools/odsv.py build "<Zweck>"`.
2. Projektvorrang: Ein eigenes `DESIGN.md` oder `PRODUCT.md` gilt vor ODSV. Sonst ist ODSV der Default, auch ohne Nutzerwunsch.
3. Vorlage kopieren: `templates/website.html`, `templates/dashboard.html`, `templates/detail.html`; Folien mit `pptx/odsv_pptx.py` (Beispiel `templates/deck_example.py`).
4. `web/tokens.css`, `web/odsv.css`, `web/odsv.js`, bei Diagrammen `web/odsv-charts.js` ins Projekt kopieren. In `$ODSV` nichts ändern.
5. Prüfen: `node "$ODSV/tools/lint-html.js" datei.html` bis 0 Fehler und bei 390 und 1440 px in beiden Themes ansehen; bei Folien `d.check()` leer und jede PNG ansehen.

## 3. Bestehendes auf Glas umstellen (ab 2.0)

Nur auf Wunsch. Seiten mit eigenem Look nie ungefragt umbauen. Anleitung: `$ODSV/MIGRATION.md`.

1. **Bericht:** `python3 $ODSV/tools/migrate.py PFAD` (ändert nichts). Zeigt ODSV-Dateien, Versionen und Stellen zum Ansehen.
2. **Vorschau:** `… PFAD --to KOPIE`, dann Lint, Kontrast (`node $ODSV/tools/contrast.js`) und Vorher/Nachher zeigen.
3. **Freigabe** der Person abwarten, dann `… PFAD --write` (legt eine Sicherung an). Zurück: `… PFAD --undo`.
4. Meldet das Werkzeug „eigene Änderungen“, nicht mit `--force` übergehen, sondern die Änderungen zeigen und fragen.
5. Bau-Skripte neu ausführen. Geteilte oder veröffentlichte Fassungen nur auf Freigabe ersetzen.
6. Altes Aussehen mit neuen Dateien: `--material classic`.

Themes für andere Programme (Editor, Notiz-App) lesen `$ODSV/tokens/theme-glass.css`, nicht `web/tokens.css`.

## 4. Nachschlagen (unter `$ODSV`)

| Frage | Datei |
|---|---|
| Werte | `catalog/tokens.flat.json` |
| Komponenten, Markup | `catalog/components.json`, `catalog/COMPONENTS.md` |
| Klassen, Icons, Signets | `catalog/classes.json`, `icons.json`, `signets.json` |
| Diagrammformen | `catalog/charts.json` |
| JS | `catalog/js-api.md` |
| Folienlayouts | `catalog/pptx-layouts.json` |
| Begründung | `SPEC.md` |

## 5. Gilt in jeder Version

- Genau ein `.odsv-btn--primary` je Ansicht; Farben nur über `var(--odsv-*)`; nur Klassen aus `classes.json`.
- Headlines nie in Versalien tippen. Länge laut AGENTS.md 6.
- Keine eigenen Schatten, kein nachgebautes Glas, keine Webfonts von CDNs, keine erfundenen Zahlen.
- Kein seitliches Scrollen bei 390 px.
- Änderungen am System gehören ins Repo `diren89/odsv` (AGENTS.md 9), nicht in diesen Skill.
