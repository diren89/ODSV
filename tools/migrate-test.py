#!/usr/bin/env python3
"""Tests für tools/migrate.py mit erzeugten Projekten in einem temporären Ordner. Aufruf: python3 tools/migrate-test.py"""
import hashlib, json, os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import migrate as M
OLD_CSS = '/* odsv:css v1.4.0 */\n/* ===\n   ODSV v1.3 – Komponentenbibliothek (Web)\n*/\n.odsv-x{content:"\\\\1 \\g<0>"}\n'
OLD_TOK = '/* odsv:tokens v1.4.0 */\n/* ODSV Design-Tokens v1.4.0 – ERZEUGT */\n:root{--odsv-a:1}\n'
KNOWN = {'odsv.css': {M.digest(OLD_CSS): '1.4.0'}, 'tokens.css': {M.digest(OLD_TOK): '1.4.0'}}
fails = 0


def ok(name, cond):
    global fails
    print(('✔ ' if cond else '✘ ') + name); fails += not cond


def snap(d):
    return {os.path.relpath(os.path.join(b, f), d): hashlib.sha256(open(os.path.join(b, f), 'rb').read()).hexdigest()
            for b, ds, fs in os.walk(d) if M.BACKUP not in b for f in fs}


def run(*args):
    code = 'import sys,json;sys.path.insert(0,%r);import migrate as M;M.table=lambda:json.loads(%r);sys.argv=["m"]+%r;sys.exit(M.main())' % (HERE, json.dumps(KNOWN), list(args))
    r = subprocess.run([sys.executable, '-c', code], capture_output=True, text=True, encoding='utf-8')
    return r.returncode, r.stdout + r.stderr


def put(p, t):
    os.makedirs(os.path.dirname(p), exist_ok=True); M.write(p, t)


with tempfile.TemporaryDirectory() as tmp:
    P = os.path.join(tmp, 'projekt mit ä'); cur = M.current()
    put(P + '/odsv/tokens.css', OLD_TOK); put(P + '/odsv/odsv.css', OLD_CSS)
    put(P + '/index.html', '<!doctype html>\r\n<html lang="de" data-theme="dark">\r\n<link rel="stylesheet" href="odsv/odsv.css">\r\n<style>.eigen{color:#123456}</style><p>Säule gelb</p></html>')
    put(P + '/einzel.html', '<html lang="de"><style>\n/* assets/tokens.css */\n' + OLD_TOK + '\n</style><style>\n' + OLD_CSS + '\n</style><style>.eigen{}</style><script>var a="ODSV";</script></html>')
    put(P + '/fremd.html', '<html><style>.x{}</style></html>'); put(P + '/node_modules/odsv.css', OLD_CSS)
    s0 = snap(P)
    c, o = run(P); ok('Bericht ändert nichts', c == 0 and snap(P) == s0 and '4 umzustellen' not in o and '3 umzustellen' in o)
    ok('Bericht nennt Hinweise', '„gelb“' in o and '1 feste Farben' in o)
    c, o = run(P, '--to', tmp + '/kopie'); ok('--to lässt das Original unverändert', c == 0 and snap(P) == s0)
    e = M.read(tmp + '/kopie/einzel.html')
    ok('eingebettete Fassung ersetzt, Eigenes bleibt', cur['odsv.css'].strip() in e and cur['tokens.css'].strip() in e and '.eigen{}' in e and 'var a="ODSV";' in e)
    ok('--to überschreibt kein Ziel', run(P, '--to', tmp + '/kopie')[0] == 2)
    c, o = run(P, '--write', '--material', 'classic')
    ok('--write ersetzt Dateien und setzt classic', c == 0 and M.read(P + '/odsv/odsv.css') == cur['odsv.css'] and '<html lang="de" data-theme="dark" data-material="classic">\r\n' in M.read(P + '/index.html'))
    ok('fremde Seiten und node_modules unberührt', all(snap(P)[k] == s0[k] for k in ('fremd.html', 'node_modules/odsv.css')))
    s1 = snap(P); run(P, '--write'); ok('zweiter Lauf ändert nichts', snap(P) == s1)
    put(P + '/index.html', M.read(P + '/index.html') + '<!-- neu -->')
    c, o = run(P, '--undo'); ok('--undo schützt spätere Änderungen', c == 1 and 'index.html' in o and M.read(P + '/odsv/odsv.css') == cur['odsv.css'])
    c, o = run(P, '--undo', '--force'); ok('--undo stellt bytegleich wieder her', c == 0 and snap(P) == s0)
    put(P + '/odsv/odsv.css', OLD_CSS + '.odsv-x{color:red}')
    c, o = run(P, '--write'); ok('eigene Änderungen werden übersprungen', c == 1 and 'color:red' in M.read(P + '/odsv/odsv.css') and 'übersprungen' in o)
    c, o = run(P, '--write', '--force'); ok('--force ersetzt sie', c == 0 and M.read(P + '/odsv/odsv.css') == cur['odsv.css'])
    ok('ODSV-Repo selbst ist gesperrt', run(M.ROOT, '--write')[0] == 2)
    ok('einzelne Datei', run(P + '/einzel.html')[0] == 0)
sys.exit(1 if fails else 0)
