# Auf ODSV 2.0 (Glas) umstellen

Für bestehende Dashboards, Websites, Einzeldateien und Themes. Klassen und Markup bleiben gleich, es ändern sich nur die ODSV-Dateien. Folien und Druck bleiben im Stil classic, dort ist nichts zu tun.

## Seiten und Dashboards

```bash
python3 tools/migrate.py PFAD                # 1. Bericht, ändert nichts
python3 tools/migrate.py PFAD --to KOPIE     # 2. umgestellte Kopie zum Ansehen
python3 tools/migrate.py PFAD --write        # 3. umstellen, mit Sicherung
python3 tools/migrate.py PFAD --undo         # zurück zum Stand davor
```

`PFAD` ist ein Projektordner oder eine HTML-Datei. Das Werkzeug erkennt `tokens.css`, `odsv.css`, `odsv.js` und `odsv-charts.js` am Inhalt, auch eingebettet in HTML. Es vergleicht sie mit den Prüfsummen aller veröffentlichten Fassungen (`tools/releases.json`):

| Meldung | Bedeutung |
|---|---|
| wird ersetzt | unveränderte ältere Fassung |
| eigene Änderungen, übersprungen | jemand hat die ODSV-Datei angepasst. Änderungen ansehen und in ein eigenes Stylesheet verschieben, dann `--force` |
| Bau-Skript liest ODSV-Dateien | nach der Umstellung neu ausführen, sonst bleiben erzeugte Fassungen alt |
| aus ODSV-Tokens abgeleitet | nicht ersetzbar, neu erzeugen (siehe Themes) |

Ordner `.git`, `.agent`, `.worktrees` und `node_modules` bleiben außen vor. Die Sicherung liegt in `PFAD/.odsv-sicherung/`; in Git-Projekten in `.gitignore` aufnehmen und löschen, wenn alles passt. `--undo` bricht ab, wenn eine Datei seither geändert wurde.

### Danach ansehen

Das Werkzeug nennt diese Stellen, ändert sie aber nicht:

- **Text über Farben.** „Die gelbe Linie“ stimmt nicht mehr: `dv-1` ist jetzt Pink, `dv-3` Gold (vorher umgekehrt Gelb und Pink).
- **Diagrammfarbe am Legendentext.** Die `odsv-dv-*`-Klasse gehört an die `.odsv-swatch`, nicht an den Eintrag. Sonst ist der Text im hellen Theme zu blass.
- **Streudiagramme** mit mehr als 3 Farben: zusammenfassen oder aufteilen.
- **Knöpfe als Auswahl.** `.odsv-btn` mit `aria-pressed` („7 / 30 / 90 Tage“) zeigt im Glas-Stil nicht, was gewählt ist. Durch `.odsv-segmented` (eine Auswahl) oder `.odsv-pill` (Filter) ersetzen; `lint-html.js` meldet die Stellen unter `auswahl`.
- **Eigene Styles** mit festen Farben, Versalien oder überschriebenen `odsv-*`-Klassen.

Dann prüfen: `node tools/lint-html.js seite.html`, `node tools/contrast.js seite.html`, Sichtprüfung bei 390 und 1440 px in beiden Themes.

### Aussehen behalten

`--material classic` holt die neuen Dateien und setzt `<html data-material="classic">`. Später genügt `--material glass`.

Soll die Anwendung beide Stile anbieten: `ODSV.setMaterial('classic')` und `ODSV.setMaterial('glass')` schalten zur Laufzeit um und merken sich die Wahl.

## Themes für andere Programme

Betrifft Themes für Editoren, Notiz-Apps und Plugins, die ODSV-Tokens auf eigene Selektoren umschreiben.

**Quelle wechseln:** statt `web/tokens.css` die Datei `tokens/theme-glass.css` lesen. In `tokens.css` stehen die Glas-Werte unter `@media screen`. Ein Umschreiber, der nur die ersten Blöcke liest, bekommt dort still den alten Stil.

`theme-glass.css` hat drei Blöcke: `:root, [data-theme="dark"]`, `[data-theme="light"]` und reduzierte Bewegung. Schreibweise und Laufweite sind schon normal, alle Glasflächen sind deckend. In Webseiten gehört die Datei nicht.

1. Pfad im Bau-Skript ändern. Die Kennzeile heißt `odsv:theme-glass vX.Y.Z`.
2. Feste `text-transform: uppercase` durch `var(--odsv-text-headline-transform)` ersetzen.
3. Farben, die als Hex in JSON stehen, über ihre Rolle zuordnen, nicht über den alten Wert: Spalten `classic-dark`/`classic-light` → `dark`/`light` in `catalog/tokens.flat.json`. Ein alter Wert kann mehrere neue haben: `#FFE94D` ist als Akzent weiter `#FFE94D`, als erste Diagrammfarbe jetzt `#FF7FA8`.
4. Neu bauen und im Programm in Dunkel und Hell ansehen.

## Skill und Agent-Regeln

Der Skill liegt in `plugin/odsv-design-system/`. Er liest Version und Stil aus dem ODSV-Ordner und passt zu 1.x und 2.x. Installierte Kopien nach Änderungen neu speichern. Eigene Agent-Regeln sollten den Stil nicht beschreiben, sondern auf `AGENTS.md` verweisen.

## Reihenfolge

1. ODSV 2.0 veröffentlichen (Merge, Tag), lokale Klone aktualisieren.
2. Skill neu speichern.
3. Themes, dann Dashboards: je Anwendung Bericht, Kopie, Freigabe, umstellen.
4. Geteilte Fassungen (ZIP, Server, Links) zuletzt und einzeln ersetzen.

## Signets ab 2.2.0

Die neuen Zeichen stecken im Icon-Sprite. Seiten mit eingebettetem Sprite zeigen die bisherigen Signets, bis du den Inhalt zwischen den Markern `<!--ODSV-SPRITE-->` durch das aktuelle `web/icons.svg` ersetzt. IDs und Markup bleiben gleich. `tools/migrate.py` tauscht das Sprite nicht aus.
