#!/usr/bin/env node
// Druckdatei aus demselben Zeichner wie die Vorschau im Shop (shop/hk-konfigurator.js).
// node drucken.js --adresse "Straße 1" --ort "12345 Ort" --namen "A & B" [--zeile ..] [--titel ..]
//   [--motiv Schriftkarte] [--farbe Salbei] [--groesse "50 x 70"] [--pixel 5906] --out datei.jpg   (Ausgabe nie ins Repo legen)
const fs = require('fs');
const path = require('path');
const { chromium } = require('playwright');

const o = { farbe: 'Salbei', groesse: '50 x 70', motiv: 'Stadtplan', namen: '', zeile: '', titel: '' };
for (let i = 2; i < process.argv.length; i += 2) o[process.argv[i].slice(2)] = process.argv[i + 1];
if (!o.adresse || !o.ort || !o.out) throw new Error('--adresse, --ort und --out sind nötig');
const breite = Number(o.groesse.match(/\d+/)[0]);
const pixel = Number(o.pixel || Math.round(breite / 2.54 * 300)); // 300 dpi

const schrift = (familie, datei, gewicht) =>
  `@font-face{font-family:"${familie}";font-weight:${gewicht};src:url(data:font/ttf;base64,${fs.readFileSync(path.join(__dirname, 'fonts', datei)).toString('base64')})}`;

(async () => {
  const browser = await chromium.launch(process.env.HTTPS_PROXY ? { proxy: { server: process.env.HTTPS_PROXY } } : {});
  const page = await browser.newPage();
  // Eigene Seite mit der Shop-Herkunft, damit die Kartendienste die Anfrage wie aus dem Shop annehmen
  const seite = 'https://mellivo.de/druck-lokal';
  await page.route(seite, (r) => r.fulfill({ contentType: 'text/html; charset=utf-8', body: `<meta charset="utf-8"><style>${schrift('Jost', 'jost-400-normal.ttf', 400)}${schrift('Jost', 'jost-700-normal.ttf', 700)}${schrift('Cormorant Garamond', 'cormorant-garamond-600-normal.ttf', 600)}${schrift('Montserrat', 'montserrat-400-normal.ttf', 400)}${schrift('Montserrat', 'montserrat-700-normal.ttf', 700)}</style><canvas></canvas>` }));
  await page.goto(seite);
  await page.addScriptTag({ path: path.join(__dirname, '..', 'shop', 'hk-konfigurator.js') });
  const { daten, abstand } = await page.evaluate(async ([o, pixel]) => {
    await window.hkPoster.fonts();
    const karte = await window.hkPoster.laden(o);
    const bild = document.querySelector('canvas');
    window.hkPoster.zeichnen(bild, karte, o, pixel);
    return { daten: bild.toDataURL(o.out.endsWith('.png') ? 'image/png' : 'image/jpeg', .95), abstand: karte.abstand };
  }, [o, pixel]);
  fs.writeFileSync(o.out, Buffer.from(daten.split(',')[1], 'base64'));
  if (abstand > 10) console.log(`ACHTUNG: nächstes Gebäude liegt ${Math.round(abstand)} m neben der Adresse.`);
  console.log('fertig:', o.out, pixel, 'px breit');
  await browser.close();
})().catch((e) => { console.error(e.message); process.exit(1); });
