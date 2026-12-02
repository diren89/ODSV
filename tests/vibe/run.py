#!/usr/bin/env python3
"""ODSV-Vibe-Tests: Arbeitsordner anlegen und einen Agent die Prompts bauen lassen. Nur Standardbibliothek.

Aufruf:
  python3 tests/vibe/run.py --agent "claude -p --permission-mode acceptEdits" [Optionen]
  python3 tests/vibe/run.py --nur-vorbereiten                 Arbeitsordner anlegen, keinen Agent starten

Optionen:
  --varianten cli,doku,ohne    welche Varianten aus variants.json (Standard: cli,doku)
  --prompts id1,id2            nur diese Prompts (Standard: alle aus prompts.json)
  --wiederholungen N           jeden Prompt N-mal je Variante (Standard 1)
  --runden N                   Abnutzungs-Lauf: nach dem ersten Bau N−1 Folgeaufträge aus followups.json (Standard 1)
  --out ORDNER                 Ziel für lauf.json und Bewertung (Standard: <Temp>/odsv-vibe/<Zeitstempel>, außerhalb des Repos).
                               Jeder Lauf bekommt einen eigenen, zufällig benannten Temp-Ordner, damit kein Agent die
                               Ordner anderer Varianten findet.
  --timeout SEK                je Agent-Aufruf (Standard 900)
  --agent BEFEHL               Shell-Befehl; bekommt den Auftrag auf stdin, läuft im Arbeitsordner.
                               Platzhalter {prompt_datei} und {ordner} werden ersetzt. Alternativ Umgebungsvariable ODSV_VIBE_AGENT.

Der Agent sieht nur seinen Arbeitsordner (Kopie der ODSV-Dateien laut variants.json) und den Auftrag.
expected.json bleibt im Repo. Danach bewerten: python3 tests/vibe/score.py <out>
"""
import argparse, datetime, json, os, re, shutil, signal, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
AUSGABE = 'ausgabe.html'
def load(name): return json.load(open(os.path.join(HERE, name), encoding='utf-8'))


def strip_docs(workdir, mode):
    """Doku im Arbeitsordner bereinigen: Hinweise auf die Vibe-Tests immer entfernen, CLI-Hinweise in der Variante ohne-cli."""
    for rel in ('AGENTS.md', 'SPEC.md', 'llms.txt'):
        f = os.path.join(workdir, rel)
        if not os.path.exists(f): continue
        text = open(f, encoding='utf-8').read()
        drop = ['tests/vibe']
        if mode == 'ohne-cli':
            text = re.sub(r'<!-- odsv-cli -->.*?<!-- /odsv-cli -->\n?', '', text, flags=re.S)
            drop.append('odsv.py')
        text = '\n'.join(l for l in text.split('\n') if not any(d in l for d in drop))
        open(f, 'w', encoding='utf-8').write(text)


def prepare(workdir, variant):
    os.makedirs(workdir, exist_ok=True)
    files = list(variant['dateien']) + (['AGENTS.md'] if variant['agents_md'] != 'keine' and 'AGENTS.md' not in variant['dateien'] else [])
    for rel in files:
        src, dst = os.path.join(ROOT, rel), os.path.join(workdir, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        (shutil.copytree if os.path.isdir(src) else shutil.copy2)(src, dst)
    strip_docs(workdir, variant['agents_md'])


def task_text(variant, prompt, followup=None):
    if followup:
        return f"{variant['vorspann']}\n\nÄndere die vorhandene Datei {AUSGABE} in diesem Ordner: {followup}\nSchreibe das Ergebnis wieder nach {AUSGABE}. Stelle keine Rückfragen."
    return (f"{variant['vorspann']}\n\nAufgabe: {prompt}\n\nSchreibe das Ergebnis als eine HTML-Datei nach {AUSGABE} in diesem Ordner. "
            "Inhalte auf Deutsch; erfundene Zahlen als „Quelle: Beispieldaten“ kennzeichnen. Stelle keine Rückfragen.")


def call_agent(cmd, workdir, text, timeout, tag):
    pf = os.path.join(workdir, f'.auftrag-{tag}.md')
    open(pf, 'w', encoding='utf-8').write(text)
    full = cmd.replace('{prompt_datei}', pf).replace('{ordner}', workdir)
    t0 = time.time()
    p = subprocess.Popen(full, shell=True, cwd=workdir, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         text=True, start_new_session=True)
    try:
        out, _ = p.communicate(text, timeout=timeout); code = p.returncode
    except subprocess.TimeoutExpired:
        os.killpg(p.pid, signal.SIGKILL)  # ganze Prozessgruppe, damit der Agent nicht weiterläuft
        out, _ = p.communicate(); code = 'timeout'
    out = out or ''
    open(os.path.join(workdir, f'.agent-{tag}.log'), 'w', encoding='utf-8').write(out)
    if code != 0 and out.strip(): print('  Agent meldet: ' + out.strip().splitlines()[-1][:200], flush=True)
    return {'exit': code, 'sekunden': round(time.time() - t0, 1)}


def main():
    ap = argparse.ArgumentParser(description='ODSV-Vibe-Tests ausführen', add_help=True)
    ap.add_argument('--varianten', default='cli,doku'); ap.add_argument('--prompts', default='')
    ap.add_argument('--wiederholungen', type=int, default=1); ap.add_argument('--runden', type=int, default=1)
    ap.add_argument('--out', default=''); ap.add_argument('--timeout', type=int, default=900)
    ap.add_argument('--agent', default=os.environ.get('ODSV_VIBE_AGENT', '')); ap.add_argument('--nur-vorbereiten', action='store_true')
    a = ap.parse_args()
    variants, prompts, follow = load('variants.json')['varianten'], load('prompts.json')['prompts'], load('followups.json')['auftraege']
    vsel = [v for v in a.varianten.split(',') if v]
    bad = [v for v in vsel if v not in variants]
    if bad: sys.exit(f'Unbekannte Variante(n): {bad}. Vorhanden: {list(variants)}')
    if a.prompts:
        want = a.prompts.split(','); prompts = [p for p in prompts if p['id'] in want]
        if len(prompts) != len(want): sys.exit(f'Unbekannte Prompt-ID in {want}')
    if a.runden - 1 > len(follow): sys.exit(f'Höchstens {len(follow) + 1} Runden (followups.json)')
    if not a.agent and not a.nur_vorbereiten: sys.exit('Kein Agent: --agent "…" oder ODSV_VIBE_AGENT setzen (oder --nur-vorbereiten).')
    out = os.path.abspath(a.out or os.path.join(tempfile.gettempdir(), 'odsv-vibe', datetime.datetime.now().strftime('%Y%m%d-%H%M%S')))
    if os.path.commonpath([out, ROOT]) == ROOT: print('Achtung: --out liegt im Repo; der Agent könnte tests/vibe/expected.json finden.', file=sys.stderr)
    runs = []
    for vid in vsel:
        for p in prompts:
            for w in range(1, a.wiederholungen + 1):
                wd = tempfile.mkdtemp(prefix='odsv-vibe-')
                prepare(wd, variants[vid])
                run = {'variante': vid, 'prompt': p['id'], 'wiederholung': w, 'ordner': wd, 'runden': []}
                for rnd in range(1, a.runden + 1):
                    text = task_text(variants[vid], p['prompt'], follow[rnd - 2] if rnd > 1 else None)
                    if a.nur_vorbereiten:
                        open(os.path.join(wd, f'.auftrag-r{rnd:02d}.md'), 'w', encoding='utf-8').write(text); continue
                    info = call_agent(a.agent, wd, text, a.timeout, f'r{rnd:02d}')
                    snap = os.path.join(wd, f'runde-{rnd:02d}.html')
                    if os.path.exists(os.path.join(wd, AUSGABE)): shutil.copy2(os.path.join(wd, AUSGABE), snap)
                    info |= {'runde': rnd, 'datei': os.path.basename(snap) if os.path.exists(snap) else None}
                    run['runden'].append(info)
                    print(f"{vid:<5} {p['id']:<22} w{w} r{rnd}: exit {info['exit']}, {info['sekunden']} s, {'Ausgabe da' if info['datei'] else 'KEINE Ausgabe'}", flush=True)
                runs.append(run)
    meta = {'erstellt': datetime.datetime.now().isoformat(timespec='seconds'), 'agent': a.agent or None, 'varianten': vsel,
            'runden': a.runden, 'wiederholungen': a.wiederholungen, 'laeufe': runs}
    os.makedirs(out, exist_ok=True)
    json.dump(meta, open(os.path.join(out, 'lauf.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'\nArbeitsordner: {out}\nBewerten: python3 tests/vibe/score.py "{out}"')


if __name__ == '__main__':
    main()
