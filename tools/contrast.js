// ODSV – gerenderten Textkontrast messen, auch durch Glas (SPEC 3.4).
// Blendet die Schrift aus, nimmt den Bildschirm auf und rechnet je Text den ungünstigsten Bildpunkt gegen die Schriftfarbe.
// Aufruf: node tools/contrast.js seite.html [weitere.html …] [--material classic]   (390 und 1440 px, dunkel und hell; Exit 1 bei zu wenig Kontrast)
// --material classic misst dieselbe Seite im Stil bis 1.x. Text unter festen Leisten und deaktivierte Elemente zählen nicht.
const { chromium } = (() => { try { return require('playwright'); } catch (e) { return require('/opt/npm-tools/node_modules/playwright'); } })();
const path = require('path'), CHROME = process.env.CHROME_PATH || (require('fs').existsSync('/usr/bin/google-chrome') ? '/usr/bin/google-chrome' : undefined);
const args = process.argv.slice(2), mi = args.indexOf('--material'), material = mi < 0 ? '' : args.splice(mi, 2)[1];
if (!args.length) { console.error('Aufruf: node tools/contrast.js datei.html [...] [--material classic]'); process.exit(2); }
const breiten = '1440,390', bereich = 'body';
(async () => {
  const b = await chromium.launch({ executablePath: CHROME, args: ['--no-sandbox'] }); let fehler = 0;
  for (const datei of args)
  await Promise.all(breiten.split(',').map(Number).flatMap(w => ['light', 'dark'].map(async thema => {
    const p = await b.newPage({ viewport: { width: w, height: 900 } });
    await p.addInitScript(t => { try { localStorage.setItem('odsv-theme', t); } catch (e) {} }, thema);
    await p.goto('file://' + path.resolve(datei)); if (material) await p.evaluate(m => document.documentElement.setAttribute('data-material', m), material); await p.waitForTimeout(800);
    const H = await p.evaluate(() => document.documentElement.scrollHeight), alle = new Map();
    for (let y = 0; y < H; y += 700) {
      await p.evaluate(y => window.scrollTo({ top: y, behavior: 'instant' }), y); await p.waitForTimeout(120);
      const texte = await p.evaluate(sel => {
        const out = [], wurzel = document.querySelectorAll(sel);
        const fest = [...document.querySelectorAll('body *')].filter(x => /fixed|sticky/.test(getComputedStyle(x).position)).flatMap(x => [x, ...x.children].map(k => [x, k.getBoundingClientRect()])).filter(([, r]) => r.width && r.height);
        for (const r of wurzel) for (const e of r.querySelectorAll('*')) {
          if (e.closest('.odsv-sr-only,.odsv-skip,.odsv-sprite,[hidden],script,style')) continue;
          if (e.closest(':disabled,[aria-disabled="true"]') || e.closest('label')?.querySelector(':disabled')) continue; // deaktiviert: von WCAG 1.4.3 ausgenommen
          for (const n of e.childNodes) {
            if (n.nodeType !== 3 || !n.textContent.trim()) continue;
            const g = document.createRange(); g.selectNodeContents(n); const cs = getComputedStyle(e);
            for (const q of g.getClientRects()) {
              if (fest.some(([x, r]) => !x.contains(e) && q.left < r.right + 2 && q.right > r.left - 2 && q.top < r.bottom + 2 && q.bottom > r.top - 2)) continue; // unter oder an einer festen Leiste; beim nächsten Scrollstand frei
              if (q.width < 3 || q.top < 0 || q.bottom > innerHeight || q.left < 0 || q.right > innerWidth) continue;
              if ([[.5, .5], [0, 0], [1, 0], [0, 1], [1, 1]].some(([a, b]) => { const m = document.elementFromPoint(q.left + 1 + (q.width - 2) * a, q.top + 1 + (q.height - 2) * b); return !m || !(m === e || m.contains(e) || e.contains(m)); })) continue; // ganz oder teilweise verdeckt
              const f = (e instanceof SVGElement ? cs.fill : cs.color).match(/[\d.]+/g).map(Number), px = parseFloat(cs.fontSize);
              out.push({ t: n.textContent.trim().slice(0, 34), x: q.left, y: q.top, w: q.width, h: q.height, f, soll: px >= 24 || (px >= 18.66 && +cs.fontWeight >= 700) ? 3 : 4.5 });
            }
          }
        } return out; }, bereich);
      const st = await p.addStyleTag({ content: '*{color:transparent!important;-webkit-text-fill-color:transparent!important;transition:none!important}svg text{fill:transparent!important}svg.odsv-icon,.odsv-swatch{visibility:hidden!important}.odsv-chart__plot svg :not(text){visibility:hidden}' });
      const bild = (await p.screenshot()).toString('base64'); await st.evaluate(e => e.remove());
      const erg = await p.evaluate(async ([src, l]) => {
        const i = new Image(); i.src = 'data:image/png;base64,' + src; await i.decode(); const c = document.createElement('canvas'); c.width = i.width; c.height = i.height; const g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(i, 0, 0);
        const L = (r, g, b) => { const f = v => (v /= 255) <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4; return .2126 * f(r) + .7152 * f(g) + .0722 * f(b); };
        return l.map(o => { const d = g.getImageData(o.x, o.y, Math.max(1, o.w), Math.max(1, o.h)).data, a = L(...o.f); let min = 99; for (let k = 0; k < d.length; k += 4) { const z = L(d[k], d[k + 1], d[k + 2]), v = (Math.max(a, z) + .05) / (Math.min(a, z) + .05); if (v < min) min = v; } return { t: o.t, soll: o.soll, ist: min }; });
      }, [bild, texte]);
      for (const e of erg) { const k = e.t + e.soll; if (!alle.has(k) || alle.get(k).ist > e.ist) alle.set(k, e); }
    }
    const l = [...alle.values()].sort((a, b) => a.ist / a.soll - b.ist / b.soll), f = l.filter(e => e.ist < e.soll); fehler += f.length;
    console.log(`${path.basename(datei)} ${w}px ${thema}: ${l.length} Texte, ${f.length} zu schwach, Minimum ${l[0] ? l[0].ist.toFixed(2) + ' („' + l[0].t + '“, Soll ' + l[0].soll + ')' : '–'}`);
    f.slice(0, 12).forEach(e => console.log('   ' + e.ist.toFixed(2) + ' < ' + e.soll + '  ' + e.t)); await p.close();
  })));
  await b.close(); process.exit(fehler ? 1 : 0);
})();
