#!/usr/bin/env python3
"""ODSV-Vibe-Tests bewerten: gleiche, maschinelle Bewertung für alle Varianten (blind gegenüber der Variante).

Aufruf:
  python3 tests/vibe/score.py <out-ordner>          bewertet alle Ausgaben aus run.py → bewertung.md und bewertung.json
  python3 tests/vibe/score.py --datei seite.html --prompt dash-shop   eine einzelne Seite bewerten
  python3 tests/vibe/score.py --selbsttest          prüft Erwartungen gegen den Katalog und den Bewerter an templates/dashboard.html

Messgrößen je Ausgabe:
  lint      100 − 15 je Fehler − 3 je Warnung aus tools/lint-html.js (Variante „ohne“: nur generische Regeln)
  generisch dieselbe Rechnung nur mit Regeln, die für jedes HTML gelten (Vergleich mit „ohne“)
  treffer   Anteil der verdeckt erwarteten Komponenten und Diagrammformen, die vorkommen
  falsch    Diagrammformen, die für die Aufgabe ungeeignet sind (diagramme_nicht)
  quelle    „Quelle:“ steht auf der Seite, wo Zahlen gefordert sind
  punkte    0,5·lint + 0,35·treffer + 0,15·quelle − 10 je falscher Form (ohne: 0,85·generisch + 0,15·quelle; nicht direkt vergleichbar)
Braucht Node mit Playwright (wie tools/lint-html.js).
"""
import argparse, json, os, re, statistics, subprocess, sys
from html.parser import HTMLParser

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
GENERISCH = {'name', 'alt', 'formular', 'ueberlauf', 'konsole', 'ueberschriften', 'buttontext'}
def load(p): return json.load(open(p, encoding='utf-8'))


class Scan(HTMLParser):
    def __init__(self):
        super().__init__(); self.classes, self.hrefs, self.scripts, self.text, self._in = set(), set(), [], [], None
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        self.classes |= set((a.get('class') or '').split())
        if tag == 'use': self.hrefs.add(a.get('href') or a.get('xlink:href') or '')
        if tag == 'script':
            self._in = 'script'
            if a.get('src'): self.scripts.append(('src', a['src']))
        elif tag == 'style': self._in = 'style'
    def handle_endtag(self, tag):
        if tag in ('script', 'style'): self._in = None
    def handle_data(self, d):
        if self._in == 'script': self.scripts.append(('inline', d))
        elif self._in is None: self.text.append(d)


def scan(path):
    s = Scan(); s.feed(open(path, encoding='utf-8', errors='replace').read())
    js = []
    for kind, v in s.scripts:
        if kind == 'inline': js.append(v)
        elif not re.match(r'^(https?:)?//', v) and not v.endswith(('odsv.js', 'odsv-charts.js')):
            f = os.path.join(os.path.dirname(path), v)
            if os.path.isfile(f): js.append(open(f, encoding='utf-8', errors='replace').read())
    js = '\n'.join(js)
    # Klassen, die erst per JavaScript ins DOM kommen (z. B. KPI-Reihen aus Daten), zählen mit.
    return s.classes | set(re.findall(r'odsv-[a-z0-9_-]+', js)), s.hrefs, js, ' '.join(s.text)


CHART_IDS = None
def charts_used(js):
    """Diagrammformen, die das Skript aufruft: ODSVCharts.form( oder über einen Alias (var C = window.ODSVCharts; C.form()."""
    global CHART_IDS
    if CHART_IDS is None: CHART_IDS = {c['id'] for c in load(os.path.join(ROOT, 'catalog', 'charts.json'))['charts']}
    names = {'ODSVCharts'} | set(re.findall(r'([A-Za-z_$][\w$]*)\s*=\s*(?:window\.)?ODSVCharts\b', js))
    calls = re.findall(r'([A-Za-z_$][\w$]*)\s*\.\s*(\w+)\s*\(', js) + re.findall(r'([A-Za-z_$][\w$]*)\s*\[\s*[\'"](\w+)[\'"]\s*\]\s*\(', js)
    return {f for n, f in calls if n in names and f in CHART_IDS}


def lint(files):
    if not files: return {}
    env = dict(os.environ)
    r = subprocess.run(['node', os.path.join(ROOT, 'tools', 'lint-html.js'), *files, '--json'], capture_output=True, text=True, env=env)
    try: return json.loads(r.stdout)
    except json.JSONDecodeError: sys.exit(f'lint-html.js lieferte kein JSON:\n{r.stderr[-2000:]}')


def roots():
    return {c['id']: set(c['root_classes']) for c in load(os.path.join(ROOT, 'catalog', 'components.json'))['components']}


def assess(path, exp, findings, mode, comp_roots):
    out = {'datei': path}
    if not path or not os.path.exists(path):
        return out | {'fehlt': True, 'punkte': 0}
    def lscore(fs):
        e = sum(1 for f in fs if f['level'] == 'error'); w = len(fs) - e
        return e, w, max(0, 100 - 15 * e - 3 * w)
    rel = findings if mode == 'alle' else [f for f in findings if f['rule'] in GENERISCH]
    e, w, lp = lscore(rel)
    _, _, gp = lscore([f for f in findings if f['rule'] in GENERISCH])
    classes, hrefs, js, text = scan(path)
    has = lambda c: bool(comp_roots[c] & classes) or (c == 'signet' and any(h.startswith('#odsv-signet') for h in hrefs))
    used = charts_used(js)
    # Einträge mit „|“ sind gleichwertige Alternativen (SPEC 7.3): eine davon genügt.
    found_c = [g for g in exp.get('komponenten', []) if any(has(c) for c in g.split('|'))]
    found_d = [g for g in exp.get('diagramme', []) if any(d in used for d in g.split('|'))]
    wrong = [d for d in exp.get('diagramme_nicht', []) if d in used]
    total = len(exp.get('komponenten', [])) + len(exp.get('diagramme', []))
    hit = (len(found_c) + len(found_d)) / total if total else 1.0
    src_ok = (not exp.get('quelle')) or bool(re.search(r'Quelle\s*:', text))
    if mode == 'alle': pts = 0.5 * lp + 35 * hit + (15 if src_ok else 0) - 10 * len(wrong)
    else: pts = 0.85 * gp + (15 if src_ok else 0)  # Vergleichswert: ohne ODSV-Treffer, gleiches Gewicht für die Quelle
    rules = {}
    for f in rel: rules[f['rule']] = rules.get(f['rule'], 0) + 1
    return out | {'fehler': e, 'warnungen': w, 'lint': lp, 'generisch': gp, 'treffer': round(hit, 2),
                  'fehlende': [c for c in exp.get('komponenten', []) if c not in found_c] + [d for d in exp.get('diagramme', []) if d not in found_d],
                  'falsch': wrong, 'quelle': src_ok, 'erfundene_klassen': rules.get('klasse', 0), 'regeln': rules, 'punkte': round(max(0, pts), 1)}


def mean(xs): xs = [x for x in xs if x is not None]; return round(statistics.mean(xs), 1) if xs else '–'


def report(results, variants):
    L = ['# ODSV-Vibe-Tests: Bewertung', '', 'Punkte 0–100 (siehe score.py). „generisch“ zählt nur Regeln, die für jedes HTML gelten, und ist der faire Vergleich mit „ohne“.', '',
         '## Je Variante (erste Runde)', '', '| Variante | Läufe | ohne Ausgabe | Punkte | lint | generisch | Treffer | Fehler Ø | erfundene Klassen Ø | Quelle fehlt |', '|---|---|---|---|---|---|---|---|---|---|']
    for v in variants:
        r1 = [r for r in results if r['variante'] == v and r['runde'] == 1]; ok = [r for r in r1 if not r.get('fehlt')]
        L.append(f"| {v} | {len(r1)} | {len(r1) - len(ok)} | {mean([r['punkte'] for r in r1])} | {mean([r.get('lint') for r in ok])} | {mean([r.get('generisch') for r in ok])} | "
                 f"{mean([r.get('treffer') for r in ok])} | {mean([r.get('fehler') for r in ok])} | {mean([r.get('erfundene_klassen') for r in ok])} | {sum(1 for r in ok if not r['quelle'])} |")
    rounds = sorted({r['runde'] for r in results})
    if len(rounds) > 1:
        L += ['', '## Abnutzung über Runden (Punkte Ø)', '', '| Variante | ' + ' | '.join(f'R{n}' for n in rounds) + ' |', '|---|' + '---|' * len(rounds)]
        for v in variants:
            L.append(f'| {v} | ' + ' | '.join(str(mean([r['punkte'] for r in results if r['variante'] == v and r['runde'] == n])) for n in rounds) + ' |')
    L += ['', '## Je Prompt (erste Runde: Punkte / generisch, Mittel über Wiederholungen)', '', '| Prompt | ' + ' | '.join(variants) + ' | häufig fehlend |', '|---|' + '---|' * (len(variants) + 1)]
    for pid in sorted({r['prompt'] for r in results}):
        cells, miss = [], {}
        for v in variants:
            rs = [r for r in results if r['prompt'] == pid and r['variante'] == v and r['runde'] == 1]
            cells.append(f"{mean([r['punkte'] for r in rs])} / {mean([r.get('generisch') for r in rs])}")
            for r in rs:
                for m in r.get('fehlende', []): miss[m] = miss.get(m, 0) + 1
        L.append(f'| {pid} | ' + ' | '.join(cells) + ' | ' + ', '.join(sorted(miss, key=lambda k: -miss[k])[:4]) + ' |')
    rc = {}
    for r in results:
        for k, n in (r.get('regeln') or {}).items(): rc[k] = rc.get(k, 0) + n
    if rc: L += ['', '## Häufigste Lint-Funde', '', ', '.join(f'`{k}` {n}' for k, n in sorted(rc.items(), key=lambda x: -x[1])[:10])]
    return '\n'.join(L) + '\n'


def score_run(out):
    meta = load(os.path.join(out, 'lauf.json'))
    variants, exps = load(os.path.join(HERE, 'variants.json'))['varianten'], load(os.path.join(HERE, 'expected.json'))['erwartungen']
    items = []
    for run in meta['laeufe']:
        for rd in run['runden']:
            f = os.path.join(out, run['ordner'], rd['datei']) if rd.get('datei') else None  # ordner ist absolut (run.py)
            items.append((run, rd['runde'], f))
    lr = lint([f for _, _, f in items if f])
    cr = roots(); results = []
    for run, rnd, f in items:
        a = assess(f, exps[run['prompt']], lr.get(f, []), variants[run['variante']]['regeln'], cr)
        results.append(a | {'variante': run['variante'], 'prompt': run['prompt'], 'wiederholung': run['wiederholung'], 'runde': rnd})
    md = report(results, meta['varianten'])
    json.dump({'lauf': meta, 'ergebnisse': results}, open(os.path.join(out, 'bewertung.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    open(os.path.join(out, 'bewertung.md'), 'w', encoding='utf-8').write(md)
    print(md); print(f'Gespeichert: {os.path.join(out, "bewertung.md")}')


def selftest():
    bad = []
    comps = roots(); charts = {c['id'] for c in load(os.path.join(ROOT, 'catalog', 'charts.json'))['charts']}
    prompts = {p['id'] for p in load(os.path.join(HERE, 'prompts.json'))['prompts']}
    exps = load(os.path.join(HERE, 'expected.json'))['erwartungen']
    if prompts != set(exps): bad.append(f'prompts.json und expected.json passen nicht: {sorted(prompts ^ set(exps))}')
    for pid, e in exps.items():
        bad += [f'{pid}: Komponente {c} unbekannt' for g in e.get('komponenten', []) for c in g.split('|') if c not in comps]
        bad += [f'{pid}: Diagramm {d} unbekannt' for g in e.get('diagramme', []) + e.get('diagramme_nicht', []) for d in g.split('|') if d not in charts]
    for v in load(os.path.join(HERE, 'variants.json'))['varianten'].values():
        bad += [f'variants.json: {p} fehlt im Repo' for p in v['dateien'] if not os.path.exists(os.path.join(ROOT, p))]
    if '<!-- odsv-cli -->' not in open(os.path.join(ROOT, 'AGENTS.md'), encoding='utf-8').read(): bad.append('AGENTS.md: Marker <!-- odsv-cli --> fehlt (Variante doku)')
    tpl = os.path.join(ROOT, 'templates', 'dashboard.html')
    fake = {'komponenten': ['kpi', 'chart', 'table', 'navigation', 'accordion|sheet'], 'diagramme': ['line', 'heatmap|scatter'], 'diagramme_nicht': ['donut'], 'quelle': True}
    a = assess(tpl, fake, lint([tpl]).get(tpl, []), 'alle', comps)
    if a['fehler'] or a['lint'] < 80 or a['fehlende'] != ['accordion|sheet', 'heatmap|scatter'] or a['falsch'] != ['donut'] or not a['quelle']:
        bad.append(f'Bewerter an templates/dashboard.html unplausibel: {a}')
    print('\n'.join('✗ ' + b for b in bad) if bad else f"Vibe-Tests: {len(prompts)} Prompts, Erwartungen im Katalog, Bewerter plausibel (Vorlage: {a['punkte']} Punkte)")
    return 1 if bad else 0


def main():
    ap = argparse.ArgumentParser(description='ODSV-Vibe-Tests bewerten')
    ap.add_argument('out', nargs='?'); ap.add_argument('--datei'); ap.add_argument('--prompt'); ap.add_argument('--regeln', default='alle', choices=['alle', 'generisch'])
    ap.add_argument('--selbsttest', action='store_true')
    a = ap.parse_args()
    if a.selbsttest: sys.exit(selftest())
    if a.datei:
        exps = load(os.path.join(HERE, 'expected.json'))['erwartungen']
        if a.prompt not in exps: sys.exit(f'--prompt muss eine ID aus expected.json sein: {sorted(exps)}')
        f = os.path.abspath(a.datei)
        print(json.dumps(assess(f, exps[a.prompt], lint([f]).get(f, []), a.regeln, roots()), ensure_ascii=False, indent=1)); return
    if not a.out: ap.error('out-Ordner, --datei oder --selbsttest angeben')
    score_run(os.path.abspath(a.out))


if __name__ == '__main__':
    main()
