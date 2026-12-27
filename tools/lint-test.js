// ODSV – Tests für tools/lint-html.js (läuft in tools/validate.sh).
// Aufruf: node tools/lint-test.js
// Prüft: Quellfassung der Dashboard-Vorlage 0 Fehler · eingebettete Fassung (tools/inline.js) 0 Fehler ·
// ohne Einbindung Fehler `einbindung` · lange Wortmarke Warnung `wortmarke`, mit .odsv-brand--title keine ·
// Material Glas in den Vorlagen und falsch verwendet ·
// langes Badge in KPI-Kachel mobil ohne Überlauf (Gegenprobe ohne Umbruch: Überlauf).
const fs = require('fs'), os = require('os'), path = require('path');
const { execFileSync, spawnSync } = require('child_process');
const root = path.join(__dirname, '..');
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'odsv-lint-test-'));
const url = f => 'file://' + path.join(root, f);

const src = path.join(root, 'templates/dashboard.html');
const inlined = path.join(tmp, 'dashboard.standalone.html');
fs.writeFileSync(inlined, execFileSync('node', [path.join(__dirname, 'inline.js'), src], { encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] }));
const bare = path.join(tmp, 'ohne-einbindung.html');
fs.writeFileSync(bare, fs.readFileSync(src, 'utf8').replace(/<link rel="stylesheet"[^>]*>/g, ''));
const head = `<!DOCTYPE html><html lang="de" data-theme="dark"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Test</title><link rel="stylesheet" href="${url('web/tokens.css')}"><link rel="stylesheet" href="${url('web/odsv.css')}"></head><body>`;
const brand = cls => `${head}<header class="odsv-topbar odsv-topbar--static"><div class="odsv-topbar__inner"><a class="odsv-brand${cls}" href="#"><span class="odsv-brand__name">Auswertung Beispielprojekt Nord 2026</span></a><div class="odsv-topbar__actions"><button class="odsv-icon-btn" type="button" aria-label="Theme wechseln"></button><button class="odsv-icon-btn" type="button" aria-label="Menü öffnen"></button></div></div></header>
<main><header class="odsv-hgroup"><p class="odsv-eyebrow">Test</p><h1 class="odsv-h1">Wortmarke</h1><p class="odsv-sub">Lange Wortmarke in der Top-Bar.</p></header></main></body></html>`;
const longBrand = path.join(tmp, 'wortmarke-lang.html'), titleBrand = path.join(tmp, 'wortmarke-titel.html');
fs.writeFileSync(longBrand, brand('')); fs.writeFileSync(titleBrand, brand(' odsv-brand--title'));

// zwei Kacheln nebeneinander wie in einer KPI-Reihe: das Badge der rechten Kachel schiebt die Seite über 390 px
const kachel = `<div class="odsv-col-6 odsv-col-lg-3"><dl class="odsv-kpi"><dt class="odsv-kpi__label">Empfehlung</dt>
<dd><span class="odsv-badge odsv-badge--warning">Inhalt ändern, dann umstellen</span></dd><dd class="odsv-kpi__row"><span class="odsv-kpi__note">Quelle: Beispieldaten</span></dd></dl></div>`;
const kpi = extra => `${head}${extra}<main class="odsv-container"><header class="odsv-hgroup"><p class="odsv-eyebrow">Test</p><h1 class="odsv-h1">Status-KPI</h1><p class="odsv-sub">Langes Badge in einer halben Kachel.</p></header>
<div class="odsv-grid odsv-grid--dashboard">${kachel.repeat(2)}</div></main></body></html>`;
const kpiFix = path.join(tmp, 'kpi-badge.html'), kpiNoFix = path.join(tmp, 'kpi-badge-ohne-korrektur.html');
fs.writeFileSync(kpiFix, kpi('')); fs.writeFileSync(kpiNoFix, kpi('<style>.odsv-kpi .odsv-badge { white-space: nowrap; }</style>'));

// Material: Vorlagen bestehen auch mit classic; falsche Verwendung wird gemeldet
const classicOf = f => { const p = path.join(tmp, 'classic-' + path.basename(f)); fs.writeFileSync(p, fs.readFileSync(path.join(root, f), 'utf8').replace('<html ', '<html data-material="classic" ').replace(/(href|src)="\.\.\/web\//g, `$1="${url('web')}/`)); return p; };
const classic = ['templates/dashboard.html', 'templates/detail.html', 'templates/website.html'].map(classicOf);
const glassBad = path.join(tmp, 'glas-falsch.html');
fs.writeFileSync(glassBad, head.replace('<html ', '<html data-material="milch" ') + '<main><div class="odsv-card"><div class="odsv-glass">x</div></div><div data-material="classic">y</div></main></body></html>');
// Icon-Button: eigene Klasse überschreibt display → Icon rutscht zur Seite (Fund auf dem iPhone, 2.0.1)
const iconBtn = css => `${head}<style>${css}</style><main class="odsv-container"><header class="odsv-hgroup"><p class="odsv-eyebrow">Test</p><h1 class="odsv-h1">Icon</h1><p class="odsv-sub">Icon-Button in der Leiste.</p></header>
<button class="odsv-icon-btn mein-menue" type="button" aria-label="Menü öffnen"><svg class="odsv-icon" aria-hidden="true" viewBox="0 0 24 24"><path d="M4 7h16M4 12h16M4 17h16"/></svg></button></main></body></html>`;
const iconFlex = path.join(tmp, 'icon-flex.html'), iconSchief = path.join(tmp, 'icon-schief.html');
fs.writeFileSync(iconFlex, iconBtn('.mein-menue { display: inline-flex; }')); fs.writeFileSync(iconSchief, iconBtn('.mein-menue { display: inline-flex; justify-content: flex-start; }'));
// Auswahl: aria-pressed gehört an Umschalter oder Pille, nicht an .odsv-btn (2.2.1)
const wahl = cls => `${head}<main class="odsv-container"><header class="odsv-hgroup"><p class="odsv-eyebrow">Test</p><h1 class="odsv-h1">Auswahl</h1><p class="odsv-sub">Zeitraum wählen.</p></header>
<button class="${cls}" type="button" aria-pressed="true">7 Tage</button><button class="${cls}" type="button" aria-pressed="false">30 Tage</button></main></body></html>`;
const wahlBtn = path.join(tmp, 'auswahl-btn.html'), wahlPill = path.join(tmp, 'auswahl-pill.html');
fs.writeFileSync(wahlBtn, wahl('odsv-btn odsv-btn--secondary')); fs.writeFileSync(wahlPill, wahl('odsv-pill'));
const files = [wahlBtn, wahlPill, iconFlex, iconSchief, ...classic, glassBad, src, inlined, bare, longBrand, titleBrand, kpiFix, kpiNoFix];
const run = spawnSync('node', [path.join(__dirname, 'lint-html.js'), ...files, '--json'], { encoding: 'utf8' });
let report;
try { report = JSON.parse(run.stdout); } catch (e) { console.error('lint-html.js lieferte kein JSON:\n' + run.stdout + run.stderr); process.exit(1); }
const of = f => report[f] || [];
const errs = f => of(f).filter(x => x.level === 'error');
const has = (f, rule, level) => of(f).some(x => x.rule === rule && (!level || x.level === level));

const cases = [
  ['Quellfassung templates/dashboard.html: 0 Fehler', errs(src).length === 0, errs(src)],
  ['eingebettete Fassung (tools/inline.js): 0 Fehler', errs(inlined).length === 0, errs(inlined)],
  ['eingebettete Fassung enthält keine <link> auf ODSV-CSS', !/href="[^"]*(tokens|odsv)\.css"/.test(fs.readFileSync(inlined, 'utf8')), []],
  ['ohne Einbindung: Fehler einbindung', has(bare, 'einbindung', 'error'), of(bare)],
  ['lange Wortmarke: Warnung wortmarke', has(longBrand, 'wortmarke', 'warn'), of(longBrand)],
  ['lange Wortmarke mit .odsv-brand--title: keine Warnung, kein Überlauf', !has(titleBrand, 'wortmarke') && !has(titleBrand, 'ueberlauf'), of(titleBrand)],
  ['lange Wortmarke ohne Modifikator läuft mobil über (Regel nötig)', has(longBrand, 'ueberlauf'), of(longBrand)],
  ['KPI-Kachel mit langem Badge: mobil kein Überlauf', !has(kpiFix, 'ueberlauf'), of(kpiFix)],
  ['Gegenprobe: ohne Umbruch läuft das Badge mobil über', has(kpiNoFix, 'ueberlauf'), of(kpiNoFix)],
  ['Material classic: drei Vorlagen mit 0 Fehlern', classic.every(f => errs(f).length === 0), classic.flatMap(errs)],
  ['Material falsch verwendet: drei Fehler material', errs(glassBad).filter(x => x.rule === 'material').length === 3, of(glassBad)],
  ['Icon-Button mit display: inline-flex bleibt mittig', !has(iconFlex, 'icon'), of(iconFlex)],
  ['Icon-Button mit verrutschtem Icon: Fehler icon', has(iconSchief, 'icon', 'error'), of(iconSchief)],
  ['Button mit aria-pressed: Warnung auswahl', has(wahlBtn, 'auswahl', 'warn'), of(wahlBtn)],
  ['Pille mit aria-pressed: keine Warnung', !has(wahlPill, 'auswahl'), of(wahlPill)],
];
let failed = 0;
for (const [name, ok, detail] of cases) {
  console.log(`${ok ? '✓' : '✗'} ${name}`);
  if (!ok) { failed++; console.log('   ' + JSON.stringify(detail).slice(0, 400)); }
}
fs.rmSync(tmp, { recursive: true, force: true });
console.log(failed ? `${failed} von ${cases.length} Lint-Tests fehlgeschlagen` : `Lint-Tests: ${cases.length} bestanden`);
process.exit(failed ? 1 : 0);
