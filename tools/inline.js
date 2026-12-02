// ODSV – Einzeldatei zum Weitergeben: bettet tokens.css, odsv.css, odsv.js und odsv-charts.js in eine HTML-Seite ein.
// Aufruf: node tools/inline.js seite.html > seite.standalone.html
// Eingebettet werden nur diese vier ODSV-Dateien (per <link rel="stylesheet"> bzw. <script src> eingebunden, Pfad relativ zur Seite).
// Bilder, Links und andere Skripte bleiben unverändert (relative Pfade müssen beim Weitergeben mitkommen).
// Das Icon-Sprite steht in den Vorlagen bereits inline (tools/build-web.js). Die erzeugten CSS-Dateien tragen Marker
// (/* odsv:tokens vX */, /* odsv:css vX */), an denen tools/lint-html.js die eingebettete Fassung erkennt.
const fs = require('fs'), path = require('path');
const file = process.argv[2];
if (!file) { console.error('Aufruf: node tools/inline.js seite.html > seite.standalone.html'); process.exit(2); }
const dir = path.dirname(path.resolve(file));
const ASSET = /(?:^|\/)(tokens\.css|odsv\.css|odsv\.js|odsv-charts\.js)(?:[?#].*)?$/;
const done = [];

function read(ref, closing) {
  const p = path.resolve(dir, ref.replace(/[?#].*$/, ''));
  if (!fs.existsSync(p)) { console.error(`Nicht gefunden: ${ref} (gesucht in ${p})`); process.exit(1); }
  const text = fs.readFileSync(p, 'utf8');
  if (new RegExp('</' + closing, 'i').test(text)) { console.error(`${ref} enthält „</${closing}“ und kann nicht eingebettet werden.`); process.exit(1); }
  done.push(ref);
  return text;
}

let html = fs.readFileSync(file, 'utf8');
html = html.replace(/<link\b[^>]*>/gi, tag => {
  if (!/\brel=["']?stylesheet\b/i.test(tag)) return tag;
  const m = tag.match(/\bhref=["']([^"']+)["']/i);
  if (!m || !ASSET.test(m[1])) return tag;
  return '<style>\n' + read(m[1], 'style') + '\n</style>';
});
html = html.replace(/<script\b([^>]*)\bsrc=["']([^"']+)["']([^>]*)>\s*<\/script>/gi, (tag, a, src) => {
  if (!ASSET.test(src)) return tag;
  return '<script>\n' + read(src, 'script') + '\n</script>';
});
process.stdout.write(html);
console.error(`Eingebettet: ${done.length ? done.join(', ') : 'nichts (keine ODSV-Dateien gefunden)'}`);
