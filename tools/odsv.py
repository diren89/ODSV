#!/usr/bin/env python3
"""ODSV-CLI für Agents: fragt den Katalog ab, statt AGENTS.md ganz zu lesen. Nur Standardbibliothek.

Aufruf (kurze Textausgabe; --json für Maschinen; keine Rückfragen):
  python3 tools/odsv.py build "<zweck>"       Vorlage, Komponenten, Diagrammformen und Prüfschritte für ein Vorhaben
  python3 tools/odsv.py search <begriff …>    Komponenten, Diagramme, Icons, Signets, Folienlayouts, Tokens finden
  python3 tools/odsv.py component <id>        Zweck, Abgrenzung, Regeln, A11y, Grenzen, Beispiel-HTML
  python3 tools/odsv.py chart <id>            Aufgabe, Pflicht-Optionen, Grenzen, Beispielaufruf
  python3 tools/odsv.py list [art]            alle IDs (components|charts|icons|signets|layouts)
  python3 tools/odsv.py check                 Selbsttest: alle Verweise dieser Datei existieren im Katalog
Liest nur catalog/*.json (erzeugt von tools/build_catalog.py).
"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def cat(name): return json.load(open(os.path.join(ROOT, 'catalog', name + '.json'), encoding='utf-8'))

# Vorhaben → Vorlage. Schlüssel gelten am Wortanfang; KIND_WEIGHT gewichtet, schwache Hinweise zählen 1. Gleichstand: Reihenfolge.
TEMPLATES = [
    ('deck', ['präsentation', 'praesentation', 'folie', 'foliensatz', 'vortrag', 'pptx', 'powerpoint', 'slides', 'keynote'],
     'templates/deck_example.py', 'Folien mit pptx/odsv_pptx.py (Deck); Layouts: python3 tools/odsv.py list layouts',
     ['d.check() muss leer sein', 'd.render_png(ordner) und jede PNG ansehen']),
    ('dashboard', ['dashboard', 'cockpit', 'monitoring', 'kennzahl', 'kpi', 'statistik', 'auswertung', 'metrik', 'reporting', 'umfrage', 'befragung'],
     'templates/dashboard.html', 'templates/dashboard.html kopieren; KPI-Reihe oben, Diagramme mit ODSVCharts, jede Zahl mit Quelle; Detailseiten aus templates/detail.html',
     ['node tools/lint-html.js seite.html → 0 Fehler', 'node tools/audit.js seite.html (390/1440 px, dunkel/hell)']),
    ('dokument', ['dokument', 'dokumente', 'word', 'docx', 'pdf', 'brief', 'memo'],
     None, 'helles Theme (SPEC 3.2): Text #000, Akzent nur als Linie #8A7200 oder Text #6B5800',
     ['Kontrast prüfen, Gelb nie auf Weiß']),
    ('website', ['website', 'webseite', 'landingpage', 'landing', 'seite', 'homepage', 'anleitung', 'hilfeseite', 'microsite', 'portal', 'dokumentation', 'doku'],
     'templates/website.html', 'templates/website.html kopieren; Pfade auf tokens.css, odsv.css, odsv.js anpassen',
     ['node tools/lint-html.js seite.html → 0 Fehler', 'node tools/audit.js seite.html (390/1440 px, dunkel/hell)']),
]
KIND_WEIGHT = {'präsentation': 3, 'praesentation': 3, 'folie': 3, 'foliensatz': 3, 'vortrag': 3, 'pptx': 3, 'powerpoint': 3, 'slides': 3, 'keynote': 3,
               'dashboard': 3, 'cockpit': 3, 'monitoring': 3, 'word': 3, 'docx': 3, 'pdf': 3, 'dokument': 3, 'dokumente': 3,
               'website': 2, 'webseite': 2, 'landingpage': 2, 'landing': 2, 'seite': 2, 'homepage': 2, 'microsite': 2, 'dokumentation': 2, 'hilfeseite': 2}
EXACT_KIND = {'brief', 'memo', 'word', 'pdf', 'doku', 'dokument', 'dokumente', 'kpi'}  # nur als ganzes Wort


def kind_of(text):
    ws = re.findall(r'[a-zäöüß0-9]+', text.lower()); best = ('website', 0)
    for k, keys, *_ in TEMPLATES:
        s = 0
        for key in keys:
            n = sum(1 for w in ws if (w == key if key in EXACT_KIND else w.startswith(key) or (key == 'seite' and w.endswith('seite'))))
            s += n * KIND_WEIGHT.get(key, 1)
        if s > best[1]: best = (k, s)
    return best[0]


BASE = {'website': ['navigation', 'hgroup', 'typography', 'layout', 'button', 'card', 'footer'],
        'dashboard': ['navigation', 'hgroup', 'kpi', 'chart', 'table', 'layout', 'footer'],
        'deck': [], 'dokument': ['typography', 'table', 'callout']}

# Begriff (Wortanfang) → Komponenten-IDs. Ergänzt die Volltextsuche um Alltagswörter.
SYN_COMP = {
    'detail': ['pager'], 'blätter': ['pager'], 'offene fragen': ['list-facts'], 'nächste schritte': ['list-facts'],
    'faq': ['accordion'], 'fragen': ['accordion'], 'kontakt': ['form'], 'formular': ['form'], 'anmeld': ['form'], 'registrier': ['form'],
    'eingabe': ['form'], 'login': ['form'], 'suche': ['form'], 'schritt': ['step', 'progress'], 'anleitung': ['step', 'callout', 'checklist'],
    'ablauf': ['step'], 'onboarding': ['step', 'progress', 'checklist'], 'checkliste': ['checklist'], 'aufgabe': ['checklist'],
    'warn': ['callout'], 'hinweis': ['callout'], 'sicherheit': ['callout'], 'status': ['badge', 'callout'], 'kennzahl': ['kpi'], 'kpi': ['kpi'],
    'preis': ['card', 'list-facts', 'button'], 'tarif': ['card', 'list-facts'], 'produkt': ['card', 'list-facts', 'kpi'], 'datenblatt': ['list-facts'],
    'vergleich': ['table'], 'tabelle': ['table'], 'liste': ['list-facts', 'table'], 'tab': ['tabs'], 'filter': ['segmented', 'badge'],
    'leer': ['empty-loading'], 'lade': ['empty-loading'], 'bestätig': ['toast', 'sheet'], 'dialog': ['sheet'], 'rückfrage': ['sheet'],
    'tooltip': ['tooltip'], 'erklär': ['tooltip', 'accordion'], 'navigation': ['navigation'], 'menü': ['navigation'], 'seitenleiste': ['navigation'],
    'impressum': ['footer'], 'quelle': ['footer'], 'marke': ['signet'], 'hero': ['signet', 'hgroup'], 'geschichte': ['signet'], 'story': ['signet'],
    'erfolg': ['signet', 'toast'], 'fehler': ['callout', 'signet'], '3d': ['label3d'], 'bild': ['label3d'], 'symbol': ['icon', 'tile'], 'icon': ['icon'],
    'diagramm': ['chart'], 'grafik': ['chart'], 'chart': ['chart'], 'zeitreihe': ['chart'], 'verteilung': ['analysis'], 'korrelation': ['analysis'],
    'zusammenhang': ['analysis'], 'abweichung': ['analysis'], 'trichter': ['analysis'], 'funnel': ['analysis'], 'heatmap': ['analysis'],
    'glas': ['glass'], 'apple': ['glass'], 'transparen': ['glass'], 'durchschein': ['glass'],
    'druck': ['utilities'], 'barrierefrei': ['utilities'],
}
# Begriff (Wortanfang) → Diagrammform (SPEC 7.3).
SYN_CHART = {
    'wochentag': ['heatmap'], 'uhrzeit': ['heatmap'], 'quartal': ['bars', 'columns'],
    'verlauf': ['line'], 'entwicklung': ['line'], 'trend': ['line'], 'zeitreihe': ['line'], 'monate': ['line'], 'jahr': ['line'], 'kategorie': ['hbars'], 'rang': ['hbars'], 'ranking': ['hbars'], 'top': ['hbars'], 'stadt': ['hbars'], 'städte': ['hbars'],
    'region': ['hbars'], 'bereich': ['hbars'], 'anteil': ['columns', 'donut'], 'zusammensetzung': ['columns'], 'gestapelt': ['columns'],
    'verteilung': ['histogram', 'boxplot'], 'streuung': ['boxplot'], 'ausreißer': ['boxplot'], 'zusammenhang': ['scatter'], 'korrelation': ['scatter'],
    'abweichung': ['diverging'], 'plan': ['diverging'], 'soll': ['diverging'], 'umfrage': ['diverging'], 'zufrieden': ['diverging'],
    'trichter': ['funnel'], 'funnel': ['funnel'], 'conversion': ['funnel'], 'konversion': ['funnel'], 'je schritt': ['funnel'],
    'registrier': ['funnel'], 'heatmap': ['heatmap'], 'vorher': ['slope'], 'nachher': ['slope'], 'zwei zeitpunkte': ['slope'], 'viele reihen': ['multiples'], 'standort': ['multiples'],
    'kurzverlauf': ['spark'], 'sparkline': ['spark'],
}
# Ganzes Wort (auch mit Endung -s/-n/-en/-e) → Themen-Signet für den Markenmoment. Im Zweifel Basis (AGENTS.md 7).
SYN_SIGNET = {
    'ki': 'ai', 'ai': 'ai', 'assistent': 'ai', 'chatbot': 'ai', 'llm': 'ai',
    'netzwerk': 'network', 'plattform': 'network', 'schnittstelle': 'network', 'api': 'network',
    'daten': 'data', 'datenanalyse': 'data', 'dashboard': 'data', 'statistik': 'data',
    'code': 'code', 'software': 'code', 'entwickler': 'code', 'bibliothek': 'code', 'open-source': 'code',
    'agent': 'swarm', 'schwarm': 'swarm', 'multi-agent': 'swarm',
    'berg': 'mountains', 'alpin': 'mountains', 'wanderweg': 'mountains', 'fahrrad': 'bike', 'radfahrer': 'bike', 'bike': 'bike',
    'outdoor': 'outdoor', 'camping': 'outdoor', 'laufstrecke': 'route', 'radroute': 'route',
}
# Diagrammform → Aufruf im Folien-Helfer (pptx/odsv_pptx.py kennt nur diese drei).
DECK_CHART = {'bars': "d.chart(s, 'bar', …)", 'columns': "d.chart(s, 'bar'|'stack', …)", 'line': "d.chart(s, 'line', …)", 'hbars': "d.chart(s, 'bar', …)"}
STOP = set('der die das und oder mit für fur von zu im in am an auf aus ein eine einer eines einem einen den dem des als wie bei nach über ohne je '
           'unser unsere neue neuen neues soll sollen wird werden mir mich ich wir uns bitte baue bauen erstelle erstellen mach machen zeige zeigen '
           'seite'.split())


def words(text):
    return [w for w in re.findall(r'[a-zäöüß0-9]+', text.lower()) if len(w) > 2 and w not in STOP]


def hits(term, text):
    """Zählt Wörter in text, die mit term beginnen (grober Stamm-Vergleich für Deutsch)."""
    stem = term[:max(4, len(term) - 2)] if len(term) > 5 else term
    return sum(1 for w in re.findall(r'[a-zäöüß0-9-]+', text.lower()) if w.startswith(stem))


def syn(table, text):
    low = text.lower(); out = []
    for k, ids in table.items():
        # Wortanfang; lange Schlüssel (≥ 6 Zeichen) auch in Komposita („Antragsformular“, „Produktkategorien“)
        if (' ' in k and k in low) or any(w.startswith(k) or (len(k) >= 6 and k in w) for w in re.findall(r'[a-zäöüß0-9]+', low)):
            out += [i for i in ids if i not in out]
    return out


def index():
    """Ein flacher Suchindex über alle Katalogarten: (art, id, kurztext, suchtext)."""
    items = []
    for c in cat('components')['components']:
        items.append(('komponente', c['id'], c['use'], ' '.join([c['id'], c['name'], c['use'], c['avoid'], ' '.join(c.get('variants', {}).values())])))
    for c in cat('charts')['charts']:
        items.append(('diagramm', c['id'], c['task'] + ' – ' + c['use'], ' '.join([c['id'], c['task'], c['use'], c['avoid']])))
    for i in cat('icons')['icons']:
        items.append(('icon', i, '#odsv-icon-' + i, i))
    for s in cat('signets')['signets']:
        items.append(('signet', s['id'], f"{s['name']}: {s['meaning']}", ' '.join([s['id'], s['group'], s['name'], s['meaning']])))
    for l in cat('pptx-layouts')['layouts']:
        items.append(('folienlayout', l['name'], l['use'], ' '.join([l['name'], l.get('spec_id', ''), l['use']])))
    for k, t in cat('tokens.flat')['tokens'].items():
        items.append(('token', k, f"{t.get('description', '')} ({t.get('dark', '')})", ' '.join([k, t.get('path', ''), t.get('description', '')])))
    return items


def search(query, limit=12):
    terms = words(query) or [query.lower()]
    syn_c, syn_ch = set(syn(SYN_COMP, query)), set(syn(SYN_CHART, query))
    scored = []
    for art, id_, short, text in index():
        s = sum(hits(t, text) + (3 if t in id_.lower() else 0) for t in terms)
        if art == 'komponente' and id_ in syn_c: s += 4
        if art == 'diagramm' and id_ in syn_ch: s += 4
        if s: scored.append((s, art, id_, short))
    scored.sort(key=lambda x: (-x[0], x[1], x[2]))
    return [{'art': a, 'id': i, 'kurz': k, 'score': s} for s, a, i, k in scored[:limit]]


def signet_for(text):
    low = text.lower(); ws = set(re.findall(r'[a-zäöüß0-9]+', low)) | set(re.findall(r'[a-zäöüß0-9-]+', low))
    for k, v in SYN_SIGNET.items():
        if any(k + e in ws for e in ('', 's', 'n', 'en', 'e', 'es')): return 'odsv-signet-' + v
    return 'odsv-signet'


def build(purpose):
    low = purpose.lower()
    kind = kind_of(purpose)
    _, _, tpl, how, checks = next(t for t in TEMPLATES if t[0] == kind)
    comps = {c['id']: c for c in cat('components')['components']}
    charts = {c['id']: c for c in cat('charts')['charts']}
    picked = list(BASE[kind])
    found = search(purpose, 40)
    extra = syn(SYN_COMP, purpose) + [h['id'] for h in found if h['art'] == 'komponente' and h['score'] >= 2]
    for i in extra:
        if i not in picked and i in comps: picked.append(i)
    chart_ids = [i for i in syn(SYN_CHART, purpose) if i in charts]
    chart_ids += [h['id'] for h in found if h['art'] == 'diagramm' and h['score'] >= 3 and h['id'] not in chart_ids]
    if chart_ids and kind in ('website', 'dokument') and 'chart' not in picked: picked.append('chart')
    if kind == 'dashboard' and not chart_ids: chart_ids = ['line', 'hbars']
    if any(charts[c]['id'] in ('histogram', 'boxplot', 'scatter', 'heatmap', 'diverging', 'slope', 'funnel', 'multiples') for c in chart_ids) and 'analysis' not in picked:
        picked.append('analysis')
    rules = ['genau ein .odsv-btn--primary je Ansicht', 'Headline ≤ 44 Zeichen, nicht in Versalien tippen, danach .odsv-sub',
             'nur Klassen aus catalog/classes.json, Farben nur var(--odsv-…)', 'jede Zahl mit Einheit und Quelle („Quelle: Beispieldaten“)']
    if kind == 'deck':
        picked = []
        chart_ids = [i for i in chart_ids if i in DECK_CHART][:2]
        rules = ['je Folie 1 Aussage, ≤ 5 Aufzählungspunkte; Folientitel ≤ 34 Zeichen je Zeile', 'Rollen je Layout aus catalog/pptx-layouts.json; kein Platzhalter leer (d.drop)',
                 'Diagramme nur über d.chart(s, ' + "'bar'|'stack'|'line'" + ', …) mit alt; Tabellen d.table, Bilder d.image', 'jede Zahl mit Einheit und Quelle (source=…)']
    return {
        'zweck': purpose, 'art': kind, 'vorlage': tpl, 'vorgehen': how,
        'komponenten': [{'id': i, 'use': comps[i]['use']} for i in picked[:12]],
        'diagramme': [{'id': i, 'task': charts[i]['task'], 'limits': charts[i].get('limits', {})} | ({'folie': DECK_CHART[i]} if kind == 'deck' else {}) for i in chart_ids[:4]],
        'signet': signet_for(purpose) if kind != 'dokument' else None,
        'regeln': rules,
        'prüfen': checks,
        'weiter': [f'python3 tools/odsv.py component {i}' for i in picked[:3]] + ([f'python3 tools/odsv.py chart {i}' for i in chart_ids[:2]] if kind != 'deck' else ['python3 tools/odsv.py list layouts']),
    }


def component(cid):
    c = next((x for x in cat('components')['components'] if x['id'] == cid), None)
    if not c: return None
    ex = c['examples'][0] if c.get('examples') else {}
    return {k: c[k] for k in ('id', 'name', 'use', 'avoid', 'root_classes', 'variants', 'rules', 'a11y', 'js', 'content_limits') if c.get(k)} | \
           {'beispiel': {'titel': ex.get('title', ''), 'html': ex.get('html', '')}, 'weitere_beispiele': len(c.get('examples', [])) - 1, 'live': c.get('reference', '')}


def chart(cid):
    data = cat('charts')
    c = next((x for x in data['charts'] if x['id'] == cid), None)
    if not c: return None
    req = [o for o in c['options'] if o.get('required')]
    opt = [o['name'] for o in c['options'] if not o.get('required')]
    return {'id': c['id'], 'aufruf': c['call'], 'task': c['task'], 'use': c['use'], 'avoid': c['avoid'], 'pflicht': req, 'optional': opt,
            'limits': c.get('limits', {}), 'beispiel': c['example'], 'markup': data['markup'], 'einbinden': data.get('script', '')}


def listing(kind):
    m = {'components': lambda: [c['id'] for c in cat('components')['components']], 'charts': lambda: [c['id'] for c in cat('charts')['charts']],
         'icons': lambda: cat('icons')['icons'], 'signets': lambda: [s['id'] for s in cat('signets')['signets']],
         'layouts': lambda: [l['name'] for l in cat('pptx-layouts')['layouts']]}
    return {k: f() for k, f in m.items() if kind in (None, k)}


def selfcheck():
    comps = {c['id'] for c in cat('components')['components']}; charts = {c['id'] for c in cat('charts')['charts']}
    bad = [f'Komponente {i}' for ids in list(SYN_COMP.values()) + list(BASE.values()) for i in ids if i not in comps]
    bad += [f'Diagramm {i}' for ids in SYN_CHART.values() for i in ids if i not in charts]
    sig = {x['id'] for x in cat('signets')['signets']}
    bad += [f'Signet {v}' for v in set(SYN_SIGNET.values()) if 'odsv-signet-' + v not in sig]
    bad += [f'Vorlage {t[2]}' for t in TEMPLATES if t[2] and not os.path.exists(os.path.join(ROOT, t[2]))]
    for probe, art, must in [('Dashboard mit Umsatzverlauf je Monat', 'dashboard', 'line'), ('Landingpage mit FAQ', 'website', 'accordion'), ('Produktseite für einen KI-Assistenten', 'website', 'odsv-signet-ai'),
                             ('Präsentation Quartalszahlen', 'deck', None), ('Conversion-Trichter im Shop-Dashboard', 'dashboard', 'funnel'),
                             ('Seite zum Entdecken von Wanderwegen', 'website', None), ('Dokumentation für eine API', 'website', None),
                             ('Erfahrungsbericht einer Radreise', 'website', None), ('Steckbrief für ein Produkt', 'website', None),
                             ('Antragsformular für einen Ausweis', 'website', 'form'), ('Dashboard: Tickets je Wochentag', 'dashboard', 'heatmap'),
                             ('Memo an das Team als Word-Datei', 'dokument', None), ('Dashboard mit Detailseiten je Vorgang', 'dashboard', 'pager')]:
        r = build(probe); ids = [x['id'] for x in r['komponenten'] + r['diagramme']] + [r['signet']]
        if probe.startswith('Dashboard: Tickets') and 'line' in ids: bad.append('Wochentag darf nicht zu line führen')
        if r['art'] != art or (must and must not in ids): bad.append(f'build „{probe}“ → {r["art"]}, {ids}')
    for probe in ('WLAN-Router einrichten', 'Statusseite mit laufender Störung', 'Konferenz mit Programm', 'Sportverein mit Trainingszeiten'):
        if signet_for(probe) != 'odsv-signet': bad.append(f'Signet für „{probe}“ sollte Basis sein, ist {signet_for(probe)}')
    return bad


# ---------- Ausgabe ----------
def show(cmd, res):
    p = print
    if cmd == 'build':
        p(f"Art: {res['art']}" + (f" · Vorlage: {res['vorlage']}" if res['vorlage'] else ''))
        p(f"Vorgehen: {res['vorgehen']}")
        if res['komponenten']: p('Komponenten:'); [p(f"  {c['id']}: {c['use']}") for c in res['komponenten']]
        if res['diagramme']: p('Diagramme:'); [p(f"  {c['id']}: {c['task']}" + (f" → {c['folie']}" if c.get('folie') else f" (Grenzen {c['limits']})" if c['limits'] else '')) for c in res['diagramme']]
        if res['signet']: p(f"Signet: #{res['signet']} (höchstens einmal, nur Hero/Titel)")
        p('Regeln:'); [p(f'  - {r}') for r in res['regeln']]
        p('Prüfen:'); [p(f'  - {r}') for r in res['prüfen']]
        if res['weiter']: p('Details:'); [p(f'  {w}') for w in res['weiter']]
    elif cmd == 'search':
        if not res: p('Kein Treffer. Andere Begriffe oder: python3 tools/odsv.py list')
        for h in res: p(f"{h['art']:<12} {h['id']:<28} {h['kurz'][:90]}")
    elif cmd == 'component':
        p(f"{res['name']} ({res['id']}) · live: {res['live']}"); p(f"Wann: {res['use']}"); p(f"Nicht: {res['avoid']}")
        p('Klassen: ' + ' '.join('.' + c for c in res.get('root_classes', [])))
        for k, label in (('variants', 'Varianten'), ('content_limits', 'Grenzen')):
            if res.get(k): p(label + ':'); [p(f'  {a}: {b}') for a, b in res[k].items()]
        for k, label in (('rules', 'Regeln'), ('a11y', 'A11y')):
            if res.get(k): p(label + ':'); [p(f'  - {r}') for r in res[k]]
        if res.get('js'): p(f"JS: {res['js']}")
        p(f"Beispiel ({res['beispiel']['titel']}):"); p(res['beispiel']['html'])
        if res['weitere_beispiele'] > 0: p(f"(+{res['weitere_beispiele']} weitere Beispiele in catalog/components.json)")
    elif cmd == 'chart':
        p(f"{res['aufruf']} · Aufgabe: {res['task']}"); p(f"Wann: {res['use']}"); p(f"Nicht: {res['avoid']}")
        p('Pflicht: ' + ', '.join(f"{o['name']} ({o['type']})" for o in res['pflicht'])); p('Optional: ' + ', '.join(res['optional']))
        if res['limits']: p(f"Grenzen: {res['limits']}")
        p(f"Beispiel: {res['beispiel']}"); p(f"Markup: {res['markup'].get('figure', '')}")
        p('Einbinden: odsv-charts.js mit defer, nach DOMContentLoaded zeichnen; label = Aussage mit den wichtigsten Zahlen.')
    elif cmd == 'list':
        for k, v in res.items(): p(f'{k} ({len(v)}): ' + ', '.join(v))


def main(argv):
    as_json = '--json' in argv
    args = [a for a in argv if a != '--json']
    if not args or args[0] in ('-h', '--help', 'help'): print(__doc__.strip()); return 0
    cmd, rest = args[0], ' '.join(args[1:]).strip()
    if cmd == 'check':
        bad = selfcheck()
        print('\n'.join('✗ ' + b for b in bad) if bad else 'odsv.py: alle Verweise im Katalog, build-Proben stimmen')
        return 1 if bad else 0
    if cmd in ('build', 'search', 'component', 'chart') and not rest:
        print(f'Aufruf: python3 tools/odsv.py {cmd} <…>  (Hilfe: python3 tools/odsv.py help)', file=sys.stderr); return 2
    fn = {'build': build, 'search': search, 'component': component, 'chart': chart, 'list': lambda r: listing(r or None)}.get(cmd)
    if not fn: print(f'Unbekannter Befehl „{cmd}“. Hilfe: python3 tools/odsv.py help', file=sys.stderr); return 2
    res = fn(rest)
    if res is None or (cmd == 'list' and not res):
        print(f'„{rest}“ nicht gefunden. IDs: python3 tools/odsv.py list' + (' components' if cmd == 'component' else ' charts' if cmd == 'chart' else ''), file=sys.stderr)
        return 1
    print(json.dumps(res, ensure_ascii=False, indent=1)) if as_json else show(cmd, res)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
