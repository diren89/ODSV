// Rendert die Bilder für die GitHub-Seite aus echten ODSV-Bausteinen:
//   .github/banner/readme-dark.png · readme-light.png   Kopf der README (1280 × 460, doppelte Auflösung, runde Ecken)
//   .github/banner/social.png                           Vorschaubild für geteilte Links (1280 × 640), von Hand hochladen:
//                                                       GitHub → Settings → General → Social preview
// Aufruf: node tools/build_banner.js   (nur nach Änderungen an Farben, Signet oder Stil; nicht Teil von validate.sh)
const { chromium } = (() => { try { return require('playwright'); } catch (e) { return require('/opt/npm-tools/node_modules/playwright'); } })();
const CHROME = process.env.CHROME_PATH || (require('fs').existsSync('/usr/bin/google-chrome') ? '/usr/bin/google-chrome' : undefined);
const fs = require('fs'), path = require('path');
const root = path.join(__dirname, '..'), read = f => fs.readFileSync(path.join(root, 'web', f), 'utf8');
const out = path.join(root, '.github', 'banner');

const page = (theme, social) => `<!doctype html><html lang="de" data-theme="${theme}"><head><meta charset="utf-8">
<style>${read('tokens.css')}</style><style>${read('odsv.css')}</style>
<style>
  html, body, :root:root { margin: 0; background: transparent !important; }
  .banner { width: 1280px; height: ${social ? 640 : 460}px; box-sizing: border-box; overflow: hidden; padding: 0 64px 0 72px;
    display: grid; grid-template-columns: 1fr 584px; gap: 48px; align-items: center; border-radius: ${social ? 0 : 28}px; --scene-x: 84%; }
  .mark { display: grid; place-items: center; width: 92px; height: 92px; margin: 0 0 20px; border-radius: 24px; background: var(--odsv-color-surface-1); box-shadow: inset 0 1px 0 var(--odsv-glass-edge-soft), var(--odsv-glass-shadow-content); }
  .mark svg { width: 64px; height: 64px; }
  .name { margin: 0; font: 700 ${social ? 148 : 136}px/1 var(--odsv-font-family-display); letter-spacing: -.035em; margin-left: -6px; color: var(--odsv-color-text-primary); }
  .tag { margin: 20px 0 0; font: 500 27px/1.35 var(--odsv-font-family-text); color: var(--odsv-color-text-primary); }
  .demo { zoom: 1.3; display: grid; gap: 14px; }
  .bar .odsv-btn { white-space: nowrap; }
  .bar { display: flex; justify-content: space-between; align-items: center; }
</style><script>${read('odsv.js')}</script><script>${read('odsv-charts.js')}</script></head><body>${read('icons.svg')}
<div class="banner odsv-scene">
  <div>
    <div class="mark"><svg viewBox="107 68 200 200" aria-hidden="true"><use href="#odsv-signet" width="400" height="400"/></svg></div>
    <p class="name">ODSV</p>
    <p class="tag">Das Design-System für Websites,<br>Dashboards und Präsentationen</p>
  </div>
  <div class="demo">
    <figure class="odsv-chart" style="margin:0">
      <div class="odsv-chart__header"><div><figcaption class="odsv-chart__title">Bestellungen steigen seit März</figcaption><p class="odsv-chart__subtitle">Beispieldaten, in Tausend</p></div></div>
      <div class="odsv-chart__plot" id="c"></div>
    </figure>
    <div class="bar">
      <div class="odsv-segmented" role="radiogroup" aria-label="Zeitraum">
        <button class="odsv-segmented__item" role="radio" aria-checked="false" type="button">Monat</button>
        <button class="odsv-segmented__item" role="radio" aria-checked="true" type="button">Jahr</button>
      </div>
      <button class="odsv-btn odsv-btn--primary odsv-btn--md" type="button">Bericht öffnen</button>
    </div>
  </div>
</div>
<script>ODSVCharts.line(document.getElementById('c'), { labels: ['Jan','Feb','Mär','Apr','Mai','Jun','Jul','Aug'], height: ${social ? 230 : 124},
  series: [{ name: 'Dieses Jahr', values: [42, 40, 39, 47, 52, 61, 66, 78], cls: 'odsv-dv-1', area: true }],
  label: 'Bestellungen steigen von 39 im März auf 78 im August.' });</script></body></html>`;

(async () => {
  fs.mkdirSync(out, { recursive: true });
  const b = await chromium.launch({ executablePath: CHROME, args: ['--no-sandbox'] });
  for (const [name, theme, social] of [['readme-dark', 'dark'], ['readme-light', 'light'], ['social', 'dark', true]]) {
    // Fenster deutlich höher als das Bild: headless Chrome auf macOS schneidet sonst den unteren Rand ab
    const p = await b.newPage({ viewport: { width: 1280, height: 1000 }, deviceScaleFactor: social ? 1 : 2 });
    p.on('pageerror', e => { console.error(name, e.message); process.exitCode = 1; });
    await p.setContent(page(theme, social)); await p.waitForTimeout(500);
    await p.locator('.banner').screenshot({ path: path.join(out, name + '.png'), omitBackground: true, animations: 'disabled' });
    await p.close();
  }
  await b.close(); console.log('Banner: 3 Bilder in .github/banner/');
})();
