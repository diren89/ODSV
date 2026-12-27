#!/usr/bin/env python3
"""ODSV: bestehende Anwendungen auf die aktuelle Version umstellen. Nur Standardbibliothek.

Aufruf (PFAD = Projektordner oder einzelne HTML-Datei):
  python3 tools/migrate.py PFAD                 Bericht: was gefunden wurde und was zu tun ist (ändert nichts)
  python3 tools/migrate.py PFAD --to ZIEL       Kopie nach ZIEL legen und nur diese umstellen
  python3 tools/migrate.py PFAD --write         an Ort und Stelle umstellen; Sicherung in PFAD/.odsv-sicherung/
  python3 tools/migrate.py PFAD --undo          letzte Umstellung zurücknehmen
Zusätze:
  --material classic   neue Dateien, bisheriges Aussehen (setzt data-material="classic" an <html>)
  --material glass     data-material entfernen (Glas ist Standard)
  --force              auch ODSV-Dateien mit eigenen Änderungen ersetzen bzw. beim Zurücknehmen spätere Änderungen überschreiben
  --json               Bericht für Maschinen
  python3 tools/migrate.py record               Prüfsummen veröffentlichter Fassungen aus der Git-Historie ergänzen (macht validate.sh)

Ersetzt werden nur die vier ODSV-Dateien (tokens.css, odsv.css, odsv.js, odsv-charts.js), als Datei oder eingebettet in HTML.
Erkannt werden sie am Inhalt, nicht am Namen. Inhalte, eigene Styles und eigene Skripte bleiben unberührt.
Exit-Code: 0 in Ordnung, 1 Datei mit eigenen Änderungen übersprungen, 2 falscher Aufruf.
"""
import argparse, datetime, hashlib, json, os, re, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TABLE = os.path.join(ROOT, 'tools', 'releases.json')
BACKUP = '.odsv-sicherung'
SKIP = {'.git', '.agent', '.worktrees', 'node_modules', '__pycache__', '.venv', 'venv', BACKUP}
KINDS = {  # Datei → Kennzeichen in den ersten Zeilen
    'tokens.css': re.compile(r'/\* ODSV Design-Tokens v([\d.]+)'),
    'odsv.css': re.compile(r'ODSV v([\d.]+) – Komponentenbibliothek \(Web\)'),
    'odsv.js': re.compile(r'/\* ODSV v([\d.]+) – Verhalten'),
    'odsv-charts.js': re.compile(r'/\* ODSV v([\d.]+) – Diagramm-Helfer'),
}
DERIVED = re.compile(r'ODSV-Tokens v[\d.]+ – KOPIE|ODSV Obsidian-Theme – ERZEUGT|ERZEUGT von scripts/extract-odsv')
BLOCK = re.compile(r'(<(style|script)\b[^>]*>)(.*?)(</\2\s*>)', re.S | re.I)
HTML_TAG = re.compile(r'<html\b[^>]*>', re.I)
COMMENT = re.compile(r'<!--.*?-->', re.S)


def digest(text):
    text = re.sub(r'\A\s*/\* [\w./-]+\.(?:css|js) \*/\s*', '', text)  # Pfadzeile, die Bau-Skripte voranstellen
    return hashlib.sha256(text.replace('\r\n', '\n').strip().encode('utf-8')).hexdigest()


def read(path):
    with open(path, encoding='utf-8', newline='') as f:
        return f.read()


def write(path, text):
    with open(path, 'w', encoding='utf-8', newline='') as f:
        f.write(text)


def current():
    return {k: read(os.path.join(ROOT, 'web', k)) for k in KINDS}


def table():
    return json.load(open(TABLE, encoding='utf-8')) if os.path.exists(TABLE) else {}


def record():
    """Ergänzt nur: ein flacher Klon ohne Historie löscht keine bekannten Prüfsummen."""
    git = lambda *a: subprocess.run(['git', '-C', ROOT, *a], capture_output=True, text=True, encoding='utf-8')
    t = table(); seen = set()
    for rev in reversed(git('rev-list', 'HEAD').stdout.split()):
        for k in KINDS:
            blob = git('rev-parse', '-q', '--verify', '%s:web/%s' % (rev, k)).stdout.strip()
            if not blob or (k, blob) in seen:
                continue
            seen.add((k, blob))
            tok = git('show', '%s:tokens/tokens.json' % rev).stdout
            m = re.search(r'"version":\s*"([\d.]+)"', tok)
            t.setdefault(k, {}).setdefault(digest(git('show', blob).stdout), m.group(1) if m else '?')
    write(TABLE, json.dumps(t, ensure_ascii=False, indent=1, sort_keys=True) + '\n')
    print('Bekannte Fassungen: ' + ', '.join('%s %d' % (k, len(v)) for k, v in sorted(t.items())))


def identify(text, cur, known):
    """(Datei, Version, Stand) oder None. Stand: aktuell | alt | angepasst"""
    head = text[:900]
    for k, rx in KINDS.items():
        m = rx.search(head)
        if m:
            d = digest(text)
            if d == digest(cur[k]):
                return k, VERSION, 'aktuell'
            return (k, known[k][d], 'alt') if d in known.get(k, {}) else (k, m.group(1), 'angepasst')
    return None


def files(path):
    if os.path.isfile(path):
        yield path; return
    for base, dirs, names in os.walk(path):
        dirs[:] = sorted(d for d in dirs if d not in SKIP)
        for n in sorted(names):
            p = os.path.join(base, n)
            if n.lower().endswith(('.html', '.htm', '.css', '.js', '.mjs', '.py', '.ts')) and not os.path.islink(p):
                yield p


def hints(html):
    """Stellen, die ein Mensch ansehen muss: das Werkzeug ändert sie nie."""
    out = []
    own = [m.group(3) for m in BLOCK.finditer(html) if m.group(2).lower() == 'style' and not any(r.search(m.group(3)[:900]) for r in KINDS.values())]
    css = '\n'.join(own)
    body = re.sub(r'<[^>]+>', ' ', COMMENT.sub(' ', BLOCK.sub(' ', html)))
    n = len(re.findall(r'\bgelbe?[rnms]?\b', body, re.I))
    if n:
        out.append('%d× „gelb“ im Text: Die erste Diagrammfarbe ist jetzt Pink, Beschreibung prüfen' % n)
    n = len(set(re.findall(r'#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b', css)))
    if n:
        out.append('%d feste Farben in eigenen Styles: durch var(--odsv-…) ersetzen' % n)
    if re.search(r'text-transform:\s*uppercase', css):
        out.append('eigene Versalien in Styles: Glas nutzt normale Schreibweise')
    if re.search(r'class="[^"]*odsv-legend__item[^"]*odsv-dv-', html):
        out.append('Diagrammfarbe am Legendentext: odsv-dv-… an die .odsv-swatch setzen (hell sonst zu blass)')
    n = len(set(re.findall(r'\.(odsv-[a-z0-9_-]+)', css)))
    if n:
        out.append('%d ODSV-Klassen in eigenen Styles überschrieben: Aussehen prüfen' % n)
    return out


def set_material(html, mat):
    m = HTML_TAG.search(html)
    if not m or not mat:
        return html
    tag = re.sub(r'\s+data-material=("[^"]*"|\'[^\']*\'|[^\s>]+)', '', m.group(0), flags=re.I)
    if mat == 'classic':
        tag = tag[:-1] + ' data-material="classic">'
    return html[:m.start()] + tag + html[m.end():]


def plan(path, a):
    cur, known, items = current(), table(), []
    base = path if os.path.isdir(path) else os.path.dirname(path)
    for p in files(path):
        try:
            text = read(p)
        except UnicodeDecodeError:
            continue
        if 'odsv' not in text.lower():
            continue
        rel = os.path.relpath(p, base); it = {'datei': rel, 'teile': [], 'hinweise': []}; new = text
        if p.lower().endswith(('.html', '.htm')):
            def sub(m):
                hit = identify(m.group(3).strip(), cur, known)
                if not hit:
                    return m.group(0)
                it['teile'].append(dict(zip(('art', 'version', 'stand'), hit), eingebettet=True))
                if hit[2] == 'aktuell' or (hit[2] == 'angepasst' and not a.force):
                    return m.group(0)
                return m.group(1) + '\n' + cur[hit[0]].strip() + '\n' + m.group(4)
            new = BLOCK.sub(sub, text)
            linked = re.search(r'(?:href|src)=["\'][^"\']*(?:odsv[\w.-]*\.(?:css|js)|tokens\.css)', text)
            if not it['teile'] and not linked:
                continue
            it['seite'] = True; it['hinweise'] = hints(text); new = set_material(new, a.material)
        elif p.lower().endswith(('.css', '.js')) and identify(text, cur, known):
            hit = identify(text, cur, known)
            it['teile'].append(dict(zip(('art', 'version', 'stand'), hit)))
            if hit[2] == 'alt' or (hit[2] == 'angepasst' and a.force):
                new = cur[hit[0]]
        elif DERIVED.search(text[:900]):
            it['hinweise'].append('aus ODSV-Tokens abgeleitet: neu erzeugen, Quelle tokens/theme-glass.css (siehe MIGRATION.md)')
        elif re.search(r'\.(py|mjs|js|ts)$', p) and re.search(r'tokens\.css|odsv\.css|tokens\.flat', text):
            it['hinweise'].append('Bau-Skript liest ODSV-Dateien: nach der Umstellung neu ausführen')
        else:
            continue
        it['_neu'] = new if new != text else None
        it['geaendert'] = it['_neu'] is not None
        items.append(it)
    return base, items


def report(items, a, done):
    skipped = 0
    for it in items:
        print(('✎ ' if it['geaendert'] else '· ') + it['datei'])
        for t in it['teile']:
            note = {'aktuell': 'aktuell', 'alt': '%s %s' % ('ersetzt durch' if done else 'wird ersetzt durch', VERSION),
                    'angepasst': 'eigene Änderungen, ' + ('ersetzt' if a.force else 'übersprungen (--force ersetzt sie)')}[t['stand']]
            skipped += t['stand'] == 'angepasst' and not a.force
            print('    %s %s%s: %s' % (t['art'], t['version'], ' (eingebettet)' if t.get('eingebettet') else '', note))
        for h in it['hinweise']:
            print('    ! ' + h)
    pages = sum(1 for i in items if i.get('seite')); ch = sum(i['geaendert'] for i in items)
    print('\n%d Dateien mit ODSV, davon %d Seiten; %d %s, %d übersprungen.' % (len(items), pages, ch, 'umgestellt' if done else 'umzustellen', skipped))
    return 1 if skipped else 0


def undo(path, force):
    base = path if os.path.isdir(path) else os.path.dirname(path)
    root = os.path.join(base, BACKUP)
    runs = sorted(d for d in (os.listdir(root) if os.path.isdir(root) else []) if os.path.exists(os.path.join(root, d, 'manifest.json')))
    if not runs:
        sys.exit('Keine Sicherung gefunden in ' + root)
    run = os.path.join(root, runs[-1]); man = json.load(open(os.path.join(run, 'manifest.json'), encoding='utf-8'))
    later = [r for r, d in man.items() if not os.path.exists(os.path.join(base, r)) or digest(read(os.path.join(base, r))) != d]
    if later and not force:
        print('Seit der Umstellung geändert oder gelöscht, nichts zurückgenommen (--force überschreibt):\n  ' + '\n  '.join(later)); return 1
    for r in man:
        os.makedirs(os.path.dirname(os.path.join(base, r)) or '.', exist_ok=True)
        shutil.copy2(os.path.join(run, 'dateien', r), os.path.join(base, r))
    os.rename(os.path.join(run, 'manifest.json'), os.path.join(run, 'manifest.zurueckgenommen.json'))
    print('%d Dateien zurückgenommen aus %s' % (len(man), run)); return 0


def apply(base, items):
    todo = [i for i in items if i['geaendert']]
    if not todo:
        return
    stamp = datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f')
    run = os.path.join(base, BACKUP, stamp); man = {}
    for i in todo:  # erst alles sichern, dann schreiben
        dst = os.path.join(run, 'dateien', i['datei']); os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(os.path.join(base, i['datei']), dst); man[i['datei']] = digest(i['_neu'])
    write(os.path.join(run, 'manifest.json'), json.dumps(man, ensure_ascii=False, indent=1))
    for i in todo:
        write(os.path.join(base, i['datei']), i['_neu'])
    print('Sicherung: %s\n' % run, file=sys.stderr)


def main():
    if sys.argv[1:] == ['record']:
        return record()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('pfad'); g = ap.add_mutually_exclusive_group()
    g.add_argument('--to'); g.add_argument('--write', action='store_true'); g.add_argument('--undo', action='store_true')
    ap.add_argument('--material', choices=('glass', 'classic')); ap.add_argument('--force', action='store_true'); ap.add_argument('--json', action='store_true')
    a = ap.parse_args(); path = os.path.abspath(a.pfad)
    if not os.path.exists(path):
        ap.error('Pfad nicht gefunden: ' + path)
    if os.path.commonpath([os.path.realpath(path), os.path.realpath(ROOT)]) == os.path.realpath(ROOT) and (a.write or a.undo):
        ap.error('Das ODSV-Repo selbst wird nicht umgestellt.')
    if a.undo:
        return undo(path, a.force)
    if a.to:
        dst = os.path.abspath(a.to)
        if os.path.exists(dst):
            ap.error('Ziel gibt es schon: ' + dst)
        if os.path.isdir(path) and os.path.commonpath([path, dst]) == path:
            ap.error('Ziel liegt im Quellordner.')
        if os.path.isdir(path):
            shutil.copytree(path, dst, symlinks=True, ignore=shutil.ignore_patterns(*SKIP))
        else:
            os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copy2(path, dst)
        path = dst
    base, items = plan(path, a)
    if a.to:
        for i in items:
            if i['geaendert']:
                write(os.path.join(base, i['datei']), i['_neu'])
    elif a.write:
        apply(base, items)
    if a.json:
        print(json.dumps({'version': VERSION, 'dateien': [{k: v for k, v in i.items() if k != '_neu'} for i in items]}, ensure_ascii=False, indent=1))
        return 1 if any(t['stand'] == 'angepasst' and not a.force for i in items for t in i['teile']) else 0
    return report(items, a, bool(a.to or a.write))


VERSION = json.load(open(os.path.join(ROOT, 'tokens', 'tokens.json'), encoding='utf-8'))['$extensions']['odsv']['version']
if __name__ == '__main__':
    sys.exit(main())
