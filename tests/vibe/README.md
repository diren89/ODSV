# Vibe-Tests

Messen, wie gut ein Agent mit ODSV baut, statt es zu vermuten. Nach dem Vorbild verbreiteter Vibe-Tests für Design-Systeme: feste Aufgaben, verdeckte Erwartungen, gleiche Bewertung für alle Varianten.

| Datei | Inhalt |
|---|---|
| `prompts.json` | 20 Aufgaben (Landingpage, Dashboard, Anleitung, Formular, Status, Bericht); nur das Feld `prompt` sieht der Agent |
| `expected.json` | verdeckte Erwartungen je Aufgabe: Komponenten, Diagrammformen, ungeeignete Formen, Quellenpflicht. Wird **nie** in den Arbeitsordner kopiert |
| `variants.json` | `cli` (ODSV mit `tools/odsv.py`), `doku` (ODSV ohne CLI, CLI-Block aus `AGENTS.md` entfernt), `ohne` (reines HTML als Vergleichswert) |
| `followups.json` | 9 Folgeaufträge für den Abnutzungs-Lauf (bis 10 Runden an derselben Seite) |
| `run.py` | legt je Variante, Aufgabe und Wiederholung einen Arbeitsordner an und ruft den Agent auf |
| `score.py` | bewertet alle Ausgaben mit `tools/lint-html.js`, erwarteten Komponenten und Formen; schreibt `bewertung.md` und `bewertung.json` |

## Ablauf

```bash
# 1. Probelauf: zwei Aufgaben, beide ODSV-Varianten (kostet Agent-Kontingent)
python3 tests/vibe/run.py --agent "claude -p --permission-mode acceptEdits" --prompts dash-shop,landing-ki
# 2. Bewerten (Pfad gibt run.py aus)
python3 tests/vibe/score.py /tmp/odsv-vibe/<zeitstempel>
# Voll: alle Aufgaben, drei Varianten, je 3 Wiederholungen; Abnutzung: --runden 10
python3 tests/vibe/run.py --agent "…" --varianten cli,doku,ohne --wiederholungen 3
```

- Sauberer Aufruf für Claude Code: ohne geerbte Umgebung, ohne globale Einstellungen, Skills und MCP-Server. Aus einer laufenden Claude-Sitzung heraus ist `env -i` nötig, sonst scheitert die Anmeldung („Invalid API key“):
  `--agent 'env -i HOME="$HOME" PATH="$PATH" NODE_PATH="$NODE_PATH" CHROME_PATH="$CHROME_PATH" claude -p --setting-sources project --disable-slash-commands --strict-mcp-config --permission-mode acceptEdits --allowedTools "Read" "Write" "Edit" "Glob" "Grep" "Bash(python3 tools/odsv.py:*)" "Bash(node tools/lint-html.js:*)"'`
- Der Agent bekommt den Auftrag auf stdin und läuft im Arbeitsordner; Platzhalter `{prompt_datei}` und `{ordner}` im Befehl werden ersetzt. Jeder Agent mit Kommandozeile passt, z. B. auch OpenCode oder Codex.
- Jeder Lauf bekommt einen eigenen, zufällig benannten Temp-Ordner außerhalb des Repos, damit der Agent weder `expected.json` noch die Ergebnisse anderer Varianten findet. Eine echte Sperre ist das nicht: Ein Agent mit freiem Lesezugriff könnte den Temp-Ordner durchsuchen; Agent-Rechte daher auf den Arbeitsordner begrenzen.
- Ein Agent mit Webzugriff könnte `expected.json` im öffentlichen Repo finden. Für belastbare Läufe Webzugriff abschalten.
- Läuft der Agent in einer Sitzung mit globalen Einstellungen (z. B. einem installierten ODSV-Skill oder einer globalen CLAUDE.md), verfälscht das die Variante `doku`. Für saubere Läufe ohne solche Einstellungen starten.
- `--nur-vorbereiten` legt nur Ordner und Aufträge an (zum Prüfen oder für Subagents, die die Aufträge von Hand abarbeiten).
- Eine einzelne Seite bewerten: `python3 tests/vibe/score.py --datei seite.html --prompt dash-shop`.

## Bewertung

Punkte 0–100 je Ausgabe, Formel in `score.py`. Erwartungen mit `a|b` sind gleichwertige Alternativen nach SPEC 7.3; Diagramme zählen auch über einen Alias (`var C = window.ODSVCharts; C.line(…)`). Für einen fairen Vergleich mit `ohne` zählt die Spalte **generisch**: nur Regeln, die für jedes HTML gelten (Name, Alt-Text, Label, Überlauf, Konsole, Überschriften, Buttontext). Eine fehlende Ausgabe zählt 0.

## Grenzen

- Nur Web-Ausgaben; Folien (`d.check()`) sind noch nicht angebunden.
- Bewertet maschinell, nicht ästhetisch. Für Gestaltung zusätzlich Screenshots aus `node tools/audit.js` ansehen oder einen zweiten, blinden Prüfer einsetzen.
- Komponenten erkennt der Bewerter an Wurzelklassen im HTML und in Skripten der Seite, Diagramme am Aufruf `ODSVCharts.<form>(`. Selbst gezeichnete SVG-Diagramme zählen nicht als Treffer.
- Ergebnisse schwanken je Lauf; Aussagen erst ab mehreren Wiederholungen.
- `validate.sh` prüft nur Erwartungen und Bewerter (`score.py --selbsttest`), ruft aber keinen Agent auf.
