#!/usr/bin/env node
// Neue Adress-Poster- und Neue-Staedte-Bestellung in Shopify -> Druckdatei -> Auftrag bei Gelato. Laeuft alle 5 Minuten.
// node bestellungen.js          Dauerbetrieb
// node bestellungen.js --einmal ein Durchlauf
// node bestellungen.js --check  prueft die Zugaenge, legt nichts an
// Zugangsdaten stehen nur in der Datei .env auf dem Server, nie im Repo.
const fs = require('fs');
const path = require('path');
const crypto = require('crypto');
const { execFile } = require('child_process');

const env = process.env;
const SHOP_URL = env.SHOP_URL || `https://${env.SHOP}`; // z. B. SHOP=xxxx.myshopify.com
const GELATO_URL = env.GELATO_URL || 'https://order.gelatoapis.com';
const DATEI_URL = (env.DATEI_URL || 'https://pins.mellivo.de').replace(/\/$/, '');
const WWW = path.join(env.ZIEL || path.join(__dirname, 'www'), 'druck');
const STAND = env.STAND || path.join(__dirname, 'stand', 'bestellungen.json');
const AUTO = env.AUTO === '1'; // 1 = Gelato druckt ohne Rueckfrage, sonst Entwurf zum Bestaetigen
// Fertige Poster, die nicht in Gelato verknuepft sind: Titel -> verschluesselte Druckdatei in druck/
const DRUCK = path.join(__dirname, '..', 'druck');
const listeLesen = () => (env.DRUCK_SCHLUESSEL ? JSON.parse(fs.readFileSync(path.join(DRUCK, 'liste.json'))) : {});
const TAGE = 30; // so lange bleiben Druckdateien abrufbar

// Gelato-Produkte je Ausfuehrung und Breite in cm (Stand 25.12.2026 aus dem Katalog; A4 gibt es nicht mit Leisten)
const BOGEN = { 30: '12x16-inch-300x400-mm', 40: '16x20-inch-400x500-mm', 50: '20x28-inch-500x700-mm', 70: '28x40-inch-700x1000-mm' };
const MM = { 21: [210, 297], 30: [300, 400], 40: [400, 500], 50: [500, 700], 70: [700, 1000] };
const rahmen = (mm, pf) => `frame_and_poster_product_frs_${mm}_frc_natural-wood_frm_wood_frp_w12xt22-mm_gt_plexiglass__pf_${pf}_pt_200-gsm-uncoated_cl_4-0_ct_none_prt_none_ver`;
const PRODUKT = { 'Ohne Rahmen': { 21: 'flat_product_pf_a4_pt_200-gsm-uncoated_cl_4-0_ct_none_prt_none_sft_none_set_none_ver' },
  'Holzrahmen': { 21: rahmen('210x297mm', 'a4') }, 'Posterleisten': {} };
for (const b of [30, 40, 50, 70]) {
  const mm = `${MM[b][0]}x${MM[b][1]}-mm`;
  PRODUKT['Ohne Rahmen'][b] = `flat_${BOGEN[b]}_200-gsm-80lb-uncoated_4-0_ver`;
  PRODUKT.Holzrahmen[b] = rahmen(mm, mm);
  PRODUKT.Posterleisten[b] = `wall_hanging_poster_${MM[b][0] + 10}-mm_natural-wood_wood_w14xt20-mm_${BOGEN[b]}_200-gsm-80lb-uncoated_4-0_ver`;
}

// Variantentitel wie "Salbei / 50 × 70 cm / Holzrahmen"; die alten Varianten haben keine Ausfuehrung
function variante(titel) {
  const teile = String(titel).split(' / ');
  const groesse = teile.find((t) => /cm/.test(t));
  const ausfuehrung = teile.find((t) => PRODUKT[t]) || 'Ohne Rahmen';
  return { farbe: teile[0], groesse, ausfuehrung, breite: Number(groesse?.match(/\d+/)?.[0]) };
}

// Poster ohne Rahmen in den urspruenglichen Groessen der ersten 10 Viertel druckt die Gelato-App selbst
const von_hand = (p) => /^3D-/.test(p.title); // 3D-Viertel-Poster wird von Hand gerendert
const druckeIch = (p, fertig) => {
  if (von_hand(p)) return false;
  if (!fertig) return Boolean(eigenschaften(p).Adresse && eigenschaften(p)['PLZ Ort']);
  const v = variante(p.variantTitle);
  return !(fertig.gelato && v.ausfuehrung === 'Ohne Rahmen' && [30, 50, 70].includes(v.breite));
};

const log = (...a) => console.log(new Date().toISOString().slice(0, 19), ...a);

async function json(url, optionen) {
  const r = await fetch(url, { ...optionen, signal: AbortSignal.timeout(60000) });
  const text = await r.text();
  if (!r.ok) throw new Error(`${new URL(url).host} antwortet ${r.status}: ${text.slice(0, 300)}`);
  return JSON.parse(text);
}

let token = { wert: '', bis: 0 };
async function shopify(query, variables) {
  if (Date.now() > token.bis) {
    const t = await json(`${SHOP_URL}/admin/oauth/access_token`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
      body: new URLSearchParams({ grant_type: 'client_credentials', client_id: env.CLIENT_ID, client_secret: env.CLIENT_SECRET }),
    });
    token = { wert: t.access_token, bis: Date.now() + (t.expires_in - 600) * 1000 };
  }
  return json(`${SHOP_URL}/admin/api/${env.API_VERSION || '2026-10'}/graphql.json`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'X-Shopify-Access-Token': token.wert },
    body: JSON.stringify({ query, variables }),
  });
}

const abfrage = (mitAdresse) => `query($q: String!, $nach: String) { orders(first: 50, after: $nach, query: $q, sortKey: CREATED_AT) {
  pageInfo { hasNextPage endCursor }
  nodes { id name test cancelledAt displayFinancialStatus
    ${mitAdresse ? 'shippingAddress { firstName lastName address1 address2 zip city countryCodeV2 }' : ''}
    lineItems(first: 50) { nodes { id title currentQuantity variantTitle customAttributes { key value } } } } } }`;

// Im Basic-Tarif kann Shopify die Lieferadresse sperren; dann ohne sie abfragen
let adresseLesbar = true;
async function bestellungen(q) {
  const alle = [];
  let nach = null;
  for (;;) {
    let a = await shopify(abfrage(adresseLesbar), { q, nach });
    if (a.errors && adresseLesbar && /shippingAddress|ACCESS_DENIED|protected|not approved/i.test(JSON.stringify(a.errors))) {
      adresseLesbar = false;
      a = await shopify(abfrage(false), { q, nach });
    }
    if (!a.data?.orders) throw new Error('Shopify: ' + JSON.stringify(a.errors).slice(0, 300));
    alle.push(...a.data.orders.nodes);
    if (!a.data.orders.pageInfo.hasNextPage) return alle;
    nach = a.data.orders.pageInfo.endCursor;
  }
}

const eigenschaften = (p) => Object.fromEntries(p.customAttributes.map((a) => [a.key, a.value || '']));

function entschluesseln(quelle, ziel) {
  const roh = fs.readFileSync(quelle);
  const d = crypto.createDecipheriv('aes-256-gcm', Buffer.from(env.DRUCK_SCHLUESSEL, 'hex'), roh.subarray(0, 12));
  d.setAuthTag(roh.subarray(12, 28));
  fs.writeFileSync(ziel, Buffer.concat([d.update(roh.subarray(28)), d.final()]));
}

// Druckdatei fuer eine Groesse: passende Vorlage nehmen, sonst aus der 50x70-Vorlage auf das Format setzen (4 mm Beschnitt)
async function druckdatei(fertig, breite, ziel) {
  const genau = path.join(DRUCK, `${fertig.datei}-${breite}.enc`);
  if (fs.existsSync(genau)) return entschluesseln(genau, ziel);
  entschluesseln(path.join(DRUCK, `${fertig.datei}-50.enc`), ziel);
  const { PDFDocument, rgb } = require('pdf-lib');
  const neu = await PDFDocument.create();
  const [vorlage] = await neu.embedPdf(fs.readFileSync(ziel));
  const [w, h] = MM[breite].map((mm) => (mm + 8) * 72 / 25.4);
  const seite = neu.addPage([w, h]);
  const farbe = [1, 3, 5].map((i) => parseInt(fertig.bg.slice(i, i + 2), 16) / 255);
  seite.drawRectangle({ x: 0, y: 0, width: w, height: h, color: rgb(...farbe) });
  // Fast gleiches Seitenverhaeltnis: fuellen; sonst ganz zeigen, Rand in der Hintergrundfarbe
  const fast = Math.abs((w / h) / (vorlage.width / vorlage.height) - 1) < 0.025;
  const m = (fast ? Math.max : Math.min)(w / vorlage.width, h / vorlage.height);
  seite.drawPage(vorlage, { x: (w - vorlage.width * m) / 2, y: (h - vorlage.height * m) / 2, xScale: m, yScale: m });
  fs.writeFileSync(ziel, await neu.save());
}

function zeichnen(p, datei) {
  const e = eigenschaften(p);
  const { farbe, groesse } = variante(p.variantTitle);
  const werte = {
    adresse: e.Adresse, ort: e['PLZ Ort'], namen: e.Namen, zeile: e.Zeile, titel: e.Titel, motiv: e.Motiv,
    ausschnitt: e.Ausschnitt, form: e.Form, symbol: e.Symbol, haus: e._Haus, farbe, groesse, out: datei,
  };
  const args = [path.join(__dirname, '..', 'generator', 'drucken.js')];
  for (const [k, v] of Object.entries(werte)) if (v) args.push('--' + k, v);
  return new Promise((ja, nein) => execFile(process.execPath, args, { timeout: 300000 },
    (fehler, aus, err) => fehler ? nein(new Error(err.trim() || fehler.message)) : ja(aus)));
}

const gelato = (weg, daten) => json(GELATO_URL + weg, {
  method: daten ? 'POST' : 'GET',
  headers: { 'Content-Type': 'application/json', 'X-API-KEY': env.GELATO_KEY },
  body: daten && JSON.stringify(daten),
});

// Ohne lesbare Kundenadresse steht die eigene Adresse drin: ein versehentlich bestaetigter Entwurf geht dann an dich
function empfaenger(o) {
  const a = o.shippingAddress;
  const email = env.EMAIL;
  if (a?.address1 && a.zip && a.city) {
    return { echt: true, adresse: {
      firstName: a.firstName || '-', lastName: a.lastName || '-', addressLine1: a.address1, addressLine2: a.address2 || '',
      city: a.city, postCode: a.zip, country: a.countryCodeV2, email,
    } };
  }
  return { echt: false, adresse: {
    firstName: 'ADRESSE AENDERN', lastName: `Shopify ${o.name}`, addressLine1: env.ERSATZ_STRASSE,
    city: env.ERSATZ_ORT, postCode: env.ERSATZ_PLZ, country: 'DE', email,
  } };
}

async function bearbeiten(o, posten, liste) {
  const referenz = 'mellivo-' + o.name.replace(/\W/g, '');
  // Nie zweimal drucken: gibt es den Auftrag bei Gelato schon?
  const da = await gelato('/v4/orders:search', { orderReferenceIds: [referenz], orderTypes: ['order', 'draft'] });
  if (da.orders?.length) return { gelato: da.orders[0].id, hinweis: 'war schon bei Gelato' };

  fs.mkdirSync(WWW, { recursive: true });
  const items = [];
  let pruefen = false;
  for (const p of posten) {
    const fertig = liste[p.title];
    const { breite, ausfuehrung } = variante(p.variantTitle);
    const produkt = PRODUKT[ausfuehrung][breite];
    if (!produkt) throw new Error('Unbekannte Groesse: ' + p.variantTitle);
    const name = crypto.randomBytes(24).toString('hex') + (fertig ? '.pdf' : '.jpg');
    if (fertig) {
      await druckdatei(fertig, breite, path.join(WWW, name));
    } else {
      const ausgabe = await zeichnen(p, path.join(WWW, name));
      if (ausgabe.includes('ACHTUNG') || '_Adresse prüfen' in eigenschaften(p)) pruefen = true;
    }
    items.push({
      itemReferenceId: p.id.split('/').pop(), productUid: produkt, quantity: p.currentQuantity,
      files: [{ type: 'default', url: `${DATEI_URL}/druck/${name}` }],
    });
  }
  const { echt, adresse } = empfaenger(o);
  const direkt = AUTO && echt && !pruefen;
  const antwort = await gelato('/v4/orders', {
    orderType: direkt ? 'order' : 'draft', orderReferenceId: referenz, customerReferenceId: referenz,
    currency: 'EUR', items, shippingAddress: adresse,
  });
  const hinweis = direkt ? 'geht in den Druck'
    : !echt ? 'ENTWURF: in Gelato die Kundenadresse aus Shopify eintragen und bestätigen'
      : pruefen ? 'ENTWURF: Adresse auf der Karte prüfen, dann bestätigen' : 'ENTWURF: in Gelato bestätigen';
  return { gelato: antwort.id, hinweis, dateien: items.map((i) => i.files[0].url) };
}

function aufraeumen() {
  if (!fs.existsSync(WWW)) return;
  for (const f of fs.readdirSync(WWW)) {
    const weg = path.join(WWW, f);
    if (Date.now() - fs.statSync(weg).mtimeMs > TAGE * 864e5) fs.unlinkSync(weg);
  }
}

// Einmal am Tag: wo stehen die Auftraege bei Gelato? Die Zeilen mit PRUEFUNG liest die taegliche Bestellkontrolle.
const FERTIG = ['shipped', 'in_transit', 'delivered', 'canceled'];
async function auftraegeKontrollieren(stand, speichern) {
  const heute = new Date().toISOString().slice(0, 10);
  if (stand.kontrolle === heute) return;
  let offen = 0;
  for (const a of Object.values(stand.fertig)) {
    if (!a.gelato || FERTIG.includes(a.status)) continue;
    try {
      a.status = (await gelato(`/v4/orders/${a.gelato}`)).fulfillmentStatus;
    } catch (e) {
      // 404: der Auftrag wurde bei Gelato geloescht, das wird nur einmal gemeldet
      if (e.message.includes('antwortet 404')) {
        a.status = 'canceled';
        log('PRUEFUNG', a.name, 'bei Gelato geloescht');
        continue;
      }
      log('PRUEFUNG', a.name, 'Status nicht abrufbar:', e.message);
      offen++;
      continue;
    }
    if (FERTIG.includes(a.status)) continue;
    offen++;
    log('PRUEFUNG', a.name, 'bei Gelato:', a.status);
  }
  log('PRUEFUNG fertig, offen:', offen);
  stand.kontrolle = heute;
  speichern();
}

async function durchlauf() {
  adresseLesbar = true; // jedes Mal neu versuchen, die Freigabe kann sich aendern
  const stand = fs.existsSync(STAND) ? JSON.parse(fs.readFileSync(STAND)) : { seit: new Date().toISOString().slice(0, 10), fertig: {} };
  const speichern = () => {
    fs.mkdirSync(path.dirname(STAND), { recursive: true });
    fs.writeFileSync(STAND + '.neu', JSON.stringify(stand, null, 1));
    fs.renameSync(STAND + '.neu', STAND);
  };
  speichern();
  for (const o of await bestellungen(`financial_status:paid AND created_at:>=${stand.seit}`)) {
    if (stand.fertig[o.id] || o.cancelledAt || o.displayFinancialStatus !== 'PAID' || (o.test && env.TESTS !== '1')) continue;
    const liste = listeLesen();
    stand.hand ||= {};
    if (!stand.hand[o.id] && o.lineItems.nodes.some((p) => p.currentQuantity > 0 && von_hand(p))) {
      log('PRUEFUNG', o.name, '3D-Poster von Hand rendern und bei Gelato bestellen');
      stand.hand[o.id] = o.name;
      speichern();
    }
    const posten = o.lineItems.nodes.filter((p) => p.currentQuantity > 0 && druckeIch(p, liste[p.title]));
    if (!posten.length) continue;
    try {
      const ergebnis = await bearbeiten(o, posten, liste);
      stand.fertig[o.id] = { name: o.name, ...ergebnis };
      speichern();
      log(o.name, ergebnis.hinweis);
    } catch (e) {
      log(o.name, 'FEHLER, neuer Versuch folgt:', e.message);
    }
  }
  await auftraegeKontrollieren(stand, speichern);
  aufraeumen();
}

async function pruefen() {
  const fehlt = ['CLIENT_ID', 'CLIENT_SECRET', 'GELATO_KEY', 'EMAIL', 'ERSATZ_STRASSE', 'ERSATZ_PLZ', 'ERSATZ_ORT']
    .concat(env.SHOP_URL ? [] : ['SHOP']).filter((n) => !env[n]);
  if (fehlt.length) throw new Error('In .env fehlt: ' + fehlt.join(', '));
  await bestellungen('financial_status:paid');
  log('Shopify: ok, Lieferadresse', adresseLesbar ? 'lesbar' : 'gesperrt (du trägst sie in Gelato selbst ein)');
  await gelato('/v4/orders:search', { limit: 1 });
  log('Gelato: ok');
  log('Fertige Poster mit Druckdatei:', Object.keys(listeLesen()).length);
}

(async () => {
  if (process.argv.includes('--check')) return pruefen();
  await pruefen();
  for (;;) {
    await durchlauf().catch((e) => log('FEHLER:', e.message));
    if (process.argv.includes('--einmal')) return;
    await new Promise((r) => setTimeout(r, 5 * 60000));
  }
})().catch((e) => { log(e.message); process.exit(1); });
