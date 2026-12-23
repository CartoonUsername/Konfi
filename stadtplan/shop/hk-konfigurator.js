/* Konfigurator: 2D-Vorschau und Warenkorb. Layout und Farben wie generator/zuhause.py. */
(() => {
  if (window.hkKonf) return;
  window.hkKonf = true;
  const skript = document.currentScript;
  const SCHRIFT = skript?.dataset.schrift || 'Jost', ZIER = skript?.dataset.zier || 'Cormorant Garamond';
  // Farbwelten wie generator/stile.py. casing = null: Strassen als Linien, sonst helle Flaechen mit Rand.
  const STILE = {
    'Weiß': { bg: '#FFFFFF', land: '#FFFFFF', gruen: '#E9EEE2', wasser: '#C9D9E0', haus: '#E2DFDA', rand: null, strasse: '#1B1B1B',
      weg: '#A5A29C', gleis: '#8A8A8A', name: '#111111', halo: '#FFFFFF', titel: '#161616', zart: '#6A6A6A', herz: '#C8102E' },
    'Schwarz': { bg: '#141414', land: '#141414', gruen: '#1D241D', wasser: '#2C3A42', haus: '#303030', rand: null, strasse: '#F2EFE8',
      weg: '#6E6D67', gleis: '#77766F', name: '#F2EFE8', halo: '#141414', titel: '#F2EFE8', zart: '#B4B1A8', herz: '#E0313F' },
    'Salbei': { bg: '#E9EDDF', land: '#E4EAD6', gruen: '#BFD0A3', wasser: '#97BBC3', haus: '#C8D4B0', rand: '#9FAE8C', strasse: '#FFFFFF',
      weg: '#F8FAF3', gleis: '#9AA68C', name: '#33442E', halo: '#FFFFFF', titel: '#2F3D2B', zart: '#6F8450', herz: '#B0492A' },
    'Häuser': { bg: '#F5F1E8', land: '#EFE8DA', gruen: '#D3DCBE', wasser: '#A9C3CB', haus: '#CDBA9B', rand: '#B7A98E', strasse: '#FFFFFF',
      weg: '#FBF8F1', gleis: '#A99C86', name: '#3A3128', halo: '#FFFFFF', titel: '#2A2420', zart: '#8A7458', herz: '#C8102E' },
  };
  // reale Breite in Metern, Mindestbreite in Zeichen-Einheiten (Blattbreite 500)
  const WEGE = { motorway: [18, 5], trunk: [16, 4.6], primary: [14, 4.2], secondary: [12, 3.6], tertiary: [10, 3], unclassified: [8, 2.3],
    residential: [8, 2.3], living_street: [7, 2.1], pedestrian: [6, 1.9], service: [4, 1.1], cycleway: [2, .6], footway: [1.6, .55],
    path: [1.5, .5], track: [2.5, .7], steps: [1.6, .5] };
  const NEBEN = ['cycleway', 'footway', 'path', 'track', 'steps'];
  const BENANNT = ['motorway', 'trunk', 'primary', 'secondary', 'tertiary', 'unclassified', 'residential', 'living_street', 'pedestrian'];
  const RADIUS = 400;
  // Zustand lebt ausserhalb des DOM: beim Groessenwechsel baut das Theme die Produktdetails neu auf.
  const z = { modus: 'eigen', farbe: 'Salbei', ansicht: 'poster', felder: {}, karte: null, beispiel: null,
    status: '', laedt: false, gesucht: '', marke: '', kacheln: '',
    unbekannt: false, trotzdem: false };
  try { z.felder = JSON.parse(sessionStorage.getItem('hk-felder')) || {}; } catch (e) { /* ohne Speicher */ }
  const PFLICHT_MUSTER = [/\s\d+\s*[a-zA-Z]?$/, /^\d{5}\s+\S.+$/];
  let rahmen = null, zeitgeber = 0;

  const box = () => document.querySelector('.hk-konf');
  const abschnitt = (b) => b.closest('.shopify-section');
  const istZuhause = (b) => b.dataset.zuhause === 'true';
  const formular = (b) => document.getElementById(b.dataset.form);
  const lesen = (b, klasse) => JSON.parse(b.querySelector(klasse).textContent);
  const euro = (cent) => (cent / 100).toLocaleString('de-DE', { style: 'currency', currency: 'EUR' });

  // Welche Zuhause-Variante (Farbe und Groesse) gerade eingestellt ist
  function auswahl(b) {
    const id = Number(formular(b)?.querySelector('[name="id"]')?.value);
    const alle = lesen(b, '.hk-konf-varianten');
    if (istZuhause(b)) return alle.find((v) => v.id === id) || alle[0];
    const eigene = lesen(b, '.hk-konf-eigene');
    const titel = (eigene.find((v) => v.id === id) || eigene[0]).titel;
    return alle.find((v) => v.farbe === z.farbe && v.groesse === titel);
  }

  // Die Kacheln bedienen die (ausgeblendete) Variantenauswahl des Themes, damit Preis und Warenkorb stimmen
  function themaWaehlen(b, wert) {
    const feld = [...abschnitt(b).querySelectorAll('variant-picker input[type="radio"]')].find((i) => i.value === wert);
    if (feld && !feld.checked) feld.click();
  }

  function kacheln(b, v) {
    const alle = lesen(b, '.hk-konf-varianten');
    const marke = `${v.farbe}|${v.groesse}|${Boolean(z.beispiel)}`;
    const farben = b.querySelector('.hk-farben'), groessen = b.querySelector('.hk-groessen');
    if (marke === z.kacheln && farben.children.length) return;
    z.kacheln = marke;
    const knopf = (art, wert, an, inhalt) => `<button type="button" class="hk-kachel" data-${art}="${wert}" aria-pressed="${an}">${inhalt}</button>`;
    farben.innerHTML = Object.keys(STILE).map((f) => knopf('farbe', f, f === v.farbe,
      `<canvas data-mini="${f}"></canvas><span>${f}</span>`)).join('');
    groessen.innerHTML = alle.filter((a) => a.farbe === v.farbe).map((a) => knopf('groesse', a.groesse, a.groesse === v.groesse,
      `<strong>${a.groesse}</strong><span>${euro(a.preis)}</span>`)).join('');
    if (z.beispiel) for (const c of farben.querySelectorAll('canvas')) {
      const gross = document.createElement('canvas');
      zeichnen(gross, z.beispiel, { farbe: c.dataset.mini, groesse: '30 x 40' }, 1000);
      c.width = c.height = 200;
      // Kartenmitte: Kartenfeld beginnt bei 6 % und ist 88 % der Blattbreite breit
      c.getContext('2d').drawImage(gross, 270, 220, 460, 460, 0, 0, 200, 200);
    }
  }

  function bauen() {
    const el = document.createElement('div');
    el.className = 'hk-vorschau';
    el.innerHTML = '<div class="hk-ansichten" role="group" aria-label="Ansicht">' +
      '<button type="button" data-ansicht="poster">Poster</button><button type="button" data-ansicht="wand">An der Wand</button>' +
      '<button type="button" data-lupe>Vergrößern</button></div>' +
      '<div class="hk-buehne"><img class="hk-raum" alt="" loading="lazy"><canvas role="img" aria-label="Vorschau deines Posters"></canvas>' +
      '<div class="hk-hinweis" role="status" hidden></div></div><p></p>';
    el.querySelector('.hk-raum').src = skript.dataset.wand;
    return el;
  }

  function vorschau(b, eigen, v) {
    const spalte = abschnitt(b)?.querySelector('.product-information__media');
    if (!spalte) return;
    spalte.classList.toggle('hk-zeigt', eigen);
    if (!eigen) { rahmen?.remove(); return; }
    rahmen ||= bauen();
    // Am Handy bleibt die Vorschau beim Eintippen oben kleben, am Rechner steht sie links anstelle der Fotos
    const schmal = window.matchMedia('(max-width: 749px)').matches;
    const ziel = schmal ? b : spalte;
    if (rahmen.parentElement !== ziel) ziel.prepend(rahmen);
    if (rahmen.dataset.ansicht !== z.ansicht) rahmen.dataset.ansicht = z.ansicht;
    for (const k of rahmen.querySelectorAll('[data-ansicht]')) if (k.tagName === 'BUTTON') k.setAttribute('aria-pressed', k.dataset.ansicht === z.ansicht);
    const hinweis = rahmen.querySelector('.hk-hinweis');
    const text = z.status;
    if (hinweis.textContent !== text) hinweis.textContent = text;
    hinweis.hidden = !text;
    hinweis.classList.toggle('hk-laedt', z.laedt);
    const karte = z.karte || z.beispiel;
    if (!karte) return;
    const f = z.felder;
    const marke = [v.farbe, v.groesse, f.titel, f.namen, f.zeile, karte.nr, z.ansicht].join('|');
    if (marke === z.marke) return;
    z.marke = marke;
    const [breit, hoch] = v.groesse.match(/\d+/g).map(Number);
    rahmen.style.setProperty('--breit', breit);
    rahmen.style.setProperty('--hoch', hoch);
    rahmen.querySelector('p').textContent = [z.karte ? 'Deine Karte' : 'Beispielkarte', v.groesse,
      z.ansicht === 'wand' ? 'maßstäblich über einem 2,30-m-Sofa, Poster ohne Rahmen' : (z.karte ? '' : 'mit deiner Adresse wird es eure')]
      .filter(Boolean).join(' · ');
    zeichnen(rahmen.querySelector('canvas'), karte, { ...f, namen: f.namen || 'Anna & Jonas', farbe: v.farbe, groesse: v.groesse }, 1600);
  }

  function abgleichen() {
    const b = box();
    if (!b) return;
    const eigen = istZuhause(b) || z.modus === 'eigen';
    const v = auswahl(b);
    if (!v) return;
    const bereich = b.querySelector('.hk-eigen');
    if (bereich.hidden === eigen) bereich.hidden = !eigen;
    for (const k of b.querySelectorAll('[data-modus]')) k.setAttribute('aria-pressed', k.dataset.modus === z.modus);
    for (const i of b.querySelectorAll('[data-k]')) {
      i.disabled = !eigen;
      i.required = eigen && !['zeile', 'titel'].includes(i.dataset.k);
      if (z.felder[i.dataset.k] !== undefined && i !== document.activeElement) i.value = z.felder[i.dataset.k];
    }
    const status = b.querySelector('.hk-status');
    if (status.textContent !== z.status) status.textContent = z.status;
    const trotzdem = b.querySelector('.hk-trotzdem');
    trotzdem.hidden = !(eigen && z.unbekannt);
    trotzdem.querySelector('[type="checkbox"]').checked = z.trotzdem;
    trotzdem.querySelector('[type="hidden"]').disabled = !(eigen && z.unbekannt && z.trotzdem);
    for (const i of b.querySelectorAll('[data-k][maxlength]')) {
      const zaehler = i.parentElement.querySelector('.hk-zaehler');
      if (!zaehler) continue;
      const rest = i.maxLength - i.value.length;
      const t = rest <= 8 ? (rest ? `noch ${rest} Zeichen` : 'Maximale Länge erreicht') : '';
      if (zaehler.textContent !== t) zaehler.textContent = t;
    }
    kacheln(b, v);
    vorschau(b, eigen, v);
  }

  // Sobald Strasse mit Nummer und PLZ mit Ort vollstaendig sind, die Karte holen
  async function karteHolen() {
    clearTimeout(zeitgeber);
    const strasse = (z.felder.adresse || '').trim(), ort = (z.felder.ort || '').trim();
    const schluessel = `${strasse}|${ort}`.toLowerCase();
    if (z.laedt || schluessel === z.gesucht || !PFLICHT_MUSTER[0].test(strasse) || !PFLICHT_MUSTER[1].test(ort)) return;
    z.gesucht = schluessel;
    z.laedt = true;
    z.karte = null;
    z.unbekannt = z.trotzdem = false;
    z.status = 'Deine Karte wird gezeichnet …';
    abgleichen();
    try {
      // Die Kartendienste sind kostenlos und setzen gelegentlich aus: einmal still wiederholen
      z.karte = await laden(z.felder).catch(async (err) => {
        if (!(err instanceof TypeError)) throw err;
        await new Promise((r) => setTimeout(r, 2500));
        return laden(z.felder);
      });
      z.status = '';
    } catch (err) {
      if (err instanceof TypeError) z.gesucht = '';
      else z.unbekannt = true;
      z.status = err instanceof TypeError ? 'Keine Verbindung zum Kartendienst. Tippe kurz ins Adressfeld, dann versuchen wir es erneut.' : err.message;
    }
    z.laedt = false;
    abgleichen();
    // Wurde waehrend des Ladens weitergetippt, gleich die neue Adresse holen
    karteHolen();
  }

  async function suchen(felder) {
    const strasse = (felder.adresse || '').trim(), ort = (felder.ort || '').trim();
    const nr = strasse.match(/\s(\d+\s*[a-zA-Z]?)$/), plz = ort.match(/^(\d{5})\s+(.+)$/);
    if (!nr || !plz) throw new Error('Bitte „Straße 12“ und „12345 Ort“ eingeben.');
    const url = 'https://nominatim.openstreetmap.org/search?format=jsonv2&addressdetails=1&limit=5&countrycodes=de,at&q=' +
      encodeURIComponent(`${strasse}, ${ort}`);
    const treffer = await (await fetch(url)).json();
    const norm = (s) => String(s || '').replace(/\s/g, '').toLowerCase();
    const t = treffer.find((e) => e.address?.postcode === plz[1] &&
      String(e.address.house_number || '').split(/[,;]/).map(norm).includes(norm(nr[1])));
    if (!t) throw new Error('Diese Hausnummer haben wir nicht gefunden. Bitte Schreibweise und PLZ prüfen.');
    return { lat: Number(t.lat), lon: Number(t.lon), ort: plz[2] };
  }

  async function laden(felder) {
    const { lat, lon, ort } = await suchen(felder);
    const mLat = 111320, mLon = 111320 * Math.cos(lat * Math.PI / 180), halb = RADIUS * 1.4;
    const bb = [lat - halb / mLat, lon - halb / mLon, lat + halb / mLat, lon + halb / mLon].map((v) => v.toFixed(5)).join(',');
    const teile = [
      `way["highway"~"^(motorway|trunk|primary|secondary|tertiary|unclassified|residential|living_street|pedestrian|service|cycleway|footway|path|track|steps)(_link)?$"](${bb});`,
      `way["railway"~"^(rail|light_rail|tram)$"](${bb});`, `way["waterway"~"^(river|canal|stream)$"](${bb});`,
      `way["natural"="water"](${bb});`, `relation["natural"="water"](${bb});`, `way["waterway"="riverbank"](${bb});`,
      `way["leisure"~"^(park|garden|nature_reserve|pitch|playground)$"](${bb});`, `relation["leisure"~"^(park|garden)$"](${bb});`,
      `way["landuse"~"^(forest|grass|meadow|recreation_ground|village_green|cemetery|allotments|orchard)$"](${bb});`,
      `way["natural"~"^(wood|scrub|grassland)$"](${bb});`, `way["building"](${bb});`, `relation["building"](${bb});`,
    ];
    const antwort = await fetch('https://overpass.openstreetmap.fr/api/interpreter', {
      method: 'POST', body: new URLSearchParams({ data: `[out:json][timeout:60];(${teile.join('')});out geom;` }),
    });
    if (!antwort.ok) throw new Error('Der Kartendienst ist gerade überlastet. Bitte gleich noch einmal versuchen.');
    const punkt = (p) => [(p.lon - lon) * mLon, (p.lat - lat) * mLat];
    const k = { lat, lon, ort, nr: Date.now(), wege: [], gleise: [], baeche: [], wasser: [], gruen: [], haeuser: [] };
    for (const el of (await antwort.json()).elements) {
      const t = el.tags || {};
      // Relationen: nur die Ringe, gefuellt mit "evenodd", damit Innenhoefe frei bleiben
      const ringe = el.type === 'relation'
        ? verbinden((el.members || []).filter((m) => m.geometry).map((m) => m.geometry.map(punkt)))
        : [(el.geometry || []).map(punkt)];
      if (!ringe[0] || ringe[0].length < 2) continue;
      if (t.highway) k.wege.push({ art: t.highway.replace('_link', ''), name: t.name, pts: ringe[0] });
      else if (t.building) k.haeuser.push(ringe);
      else if (t.natural === 'water' || t.waterway === 'riverbank') k.wasser.push(ringe);
      else if (t.waterway) k.baeche.push(ringe[0]);
      else if (t.railway) k.gleise.push(ringe[0]);
      else k.gruen.push(ringe);
    }
    if (!k.wege.length || !k.haeuser.length) throw new Error('Für diese Adresse gibt es zu wenig Kartendaten.');
    k.haus = k.haeuser.reduce((best, h) => (abstand(h) < abstand(best) ? h : best));
    k.abstand = abstand(k.haus);
    return k;
  }

  function verbinden(stuecke) {
    const gleich = (a, b) => Math.abs(a[0] - b[0]) < .01 && Math.abs(a[1] - b[1]) < .01;
    const ringe = [];
    while (stuecke.length) {
      let ring = stuecke.pop();
      for (let i = 0; i < stuecke.length && !gleich(ring[0], ring[ring.length - 1]); i++) {
        let s = stuecke[i];
        const ende = ring[ring.length - 1];
        if (gleich(s[s.length - 1], ende)) s = [...s].reverse();
        if (gleich(s[0], ende)) {
          ring = ring.concat(s.slice(1));
          stuecke.splice(i, 1);
          i = -1;
        }
      }
      ringe.push(ring);
    }
    return ringe;
  }

  // Abstand der Adresse (Ursprung) zum Gebaeude; 0, wenn sie darin liegt
  function abstand(ringe) {
    let innen = false, min = Infinity;
    for (const r of ringe) {
      for (let i = 1; i < r.length; i++) {
        const [ax, ay] = r[i - 1], [bx, by] = r[i];
        if ((ay > 0) !== (by > 0) && ax + (bx - ax) * (-ay) / (by - ay) > 0) innen = !innen;
        const dx = bx - ax, dy = by - ay, l = dx * dx + dy * dy;
        const u = l ? Math.max(0, Math.min(1, -(ax * dx + ay * dy) / l)) : 0;
        min = Math.min(min, Math.hypot(ax + u * dx, ay + u * dy));
      }
    }
    return innen ? 0 : min;
  }

  // Strassennamen entlang der Strasse, ohne Ueberlappung
  function beschriften(c, k, st, xy, rand, breite, herz) {
    const fs = 5, belegt = [{ x: herz[0], y: herz[1], r: 16 }], namen = new Map();
    for (const w of k.wege) {
      if (!w.name || !BENANNT.includes(w.art)) continue;
      if (!namen.has(w.name)) namen.set(w.name, []);
      namen.get(w.name).push({ art: w.art, pts: w.pts.map(xy) });
    }
    const laenge = (p) => p.reduce((a, q, i) => (i ? a + Math.hypot(q[0] - p[i - 1][0], q[1] - p[i - 1][1]) : 0), 0);
    const liste = [...namen].map(([name, teile]) => ({
      name, art: teile[0].art, ketten: verbinden(teile.map((t) => t.pts)).sort((a, b) => laenge(b) - laenge(a)),
    })).sort((a, b) => laenge(b.ketten[0]) - laenge(a.ketten[0]));
    c.font = `400 ${fs}px "${SCHRIFT}"`;
    c.textAlign = 'center';
    c.textBaseline = 'middle';
    c.lineJoin = 'round';
    for (const { name, art, ketten } of liste) {
      const tb = c.measureText(name).width + name.length * .25;
      let gesetzt = 0;
      for (const kette of ketten) {
        const gesamt = laenge(kette);
        if (gesamt < tb * 1.05 || gesetzt >= 2) continue;
        const bei = (d) => {
          for (let i = 1; i < kette.length; i++) {
            const [ax, ay] = kette[i - 1], [bx, by] = kette[i], l = Math.hypot(bx - ax, by - ay);
            if (d <= l && l) return [ax + (bx - ax) * d / l, ay + (by - ay) * d / l, Math.atan2(by - ay, bx - ax)];
            d -= l;
          }
          return null;
        };
        for (const anteil of [.5, .3, .7, .15, .85]) {
          const start = (gesamt - tb) * anteil;
          const a = bei(start), e = bei(start + tb - .01);
          if (!a || !e) continue;
          const rueck = e[0] < a[0];
          let d = rueck ? start + tb : start, vorher = null, ok = true;
          const zeichen = [];
          for (const ch of name) {
            const cb = c.measureText(ch).width + .25;
            const p = bei(d + (rueck ? -cb / 2 : cb / 2));
            d += rueck ? -cb : cb;
            if (!p) { ok = false; break; }
            let w = p[2] + (rueck ? Math.PI : 0);
            w = Math.atan2(Math.sin(w), Math.cos(w));
            if (vorher !== null && Math.abs(Math.atan2(Math.sin(w - vorher), Math.cos(w - vorher))) > .45) { ok = false; break; }
            vorher = w;
            const ab = st.rand ? 0 : (breite(art) / 2 + fs * .55);
            const x = p[0] + Math.sin(w) * ab, y = p[1] - Math.cos(w) * ab;
            if (x < rand.x + 4 || x > rand.x + rand.w - 4 || y < rand.y + 4 || y > rand.y + rand.h - 4 ||
              belegt.some((q) => Math.hypot(q.x - x, q.y - y) < q.r + fs * .55)) { ok = false; break; }
            zeichen.push({ ch, x, y, w });
          }
          if (!ok) continue;
          for (const t of zeichen) {
            c.save();
            c.translate(t.x, t.y);
            c.rotate(t.w);
            c.strokeStyle = st.halo;
            c.lineWidth = st.rand ? .9 : 1.6;
            c.strokeText(t.ch, 0, 0);
            c.fillStyle = st.name;
            c.fillText(t.ch, 0, 0);
            c.restore();
          }
          for (const t of zeichen) belegt.push({ x: t.x, y: t.y, r: fs * .55 });
          gesetzt++;
          break;
        }
      }
    }
  }

  // Zeichnet das fertige Poster; dieselbe Funktion erzeugt die Druckdatei (generator/drucken.js)
  function zeichnen(bild, k, o, pixel) {
    const st = STILE[o.farbe];
    const [bcm, hcm] = o.groesse.match(/\d+/g).map(Number);
    const W = 500, H = 500 * hcm / bcm;
    bild.width = pixel;
    bild.height = Math.round(pixel * H / W);
    const c = bild.getContext('2d');
    c.scale(pixel / W, pixel / W);
    c.fillStyle = st.bg;
    c.fillRect(0, 0, W, H);
    const r = { x: 30, y: 30, w: 440, h: H - 184 }, s = r.w / (2 * RADIUS);
    const xy = (p) => [r.x + r.w / 2 + p[0] * s, r.y + r.h / 2 - p[1] * s];
    const pfad = (pts) => pts.forEach((p, i) => (i ? c.lineTo(...xy(p)) : c.moveTo(...xy(p))));
    const flaechen = (liste, farbe) => {
      c.fillStyle = farbe;
      for (const ringe of liste) {
        c.beginPath();
        for (const ring of ringe) { pfad(ring); c.closePath(); }
        c.fill('evenodd');
      }
    };
    const linie = (pts, farbe, dicke) => {
      c.strokeStyle = farbe;
      c.lineWidth = dicke;
      c.beginPath();
      pfad(pts);
      c.stroke();
    };
    const breite = (art) => {
      const [m, min] = WEGE[art] || [2, .6];
      return Math.max(m * s * (st.rand ? .85 : .6), min * (st.rand ? 1 : .8));
    };
    c.save();
    c.beginPath();
    c.rect(r.x, r.y, r.w, r.h);
    c.clip();
    c.fillStyle = st.land;
    c.fillRect(r.x, r.y, r.w, r.h);
    c.lineCap = c.lineJoin = 'round';
    flaechen(k.gruen, st.gruen);
    flaechen(k.wasser, st.wasser);
    for (const b of k.baeche) linie(b, st.wasser, 2);
    flaechen(k.haeuser, st.haus);
    const wege = [...k.wege].sort((a, b) => (WEGE[a.art]?.[0] || 0) - (WEGE[b.art]?.[0] || 0));
    for (const w of wege) if (NEBEN.includes(w.art)) linie(w.pts, st.weg, breite(w.art));
    if (st.rand) for (const w of wege) if (!NEBEN.includes(w.art)) linie(w.pts, st.rand, breite(w.art) + 1);
    for (const w of wege) if (!NEBEN.includes(w.art)) linie(w.pts, st.strasse, breite(w.art));
    for (const g of k.gleise) { c.setLineDash([3, 1.5]); linie(g, st.gleis, .9); }
    c.setLineDash([]);
    flaechen([k.haus], st.herz);
    const ecken = k.haus[0].slice(0, -1);
    const mitte = xy([0, 1].map((i) => ecken.reduce((a, p) => a + p[i], 0) / ecken.length));
    const oben = Math.min(...ecken.map((p) => xy(p)[1]));
    const x = mitte[0], y = Math.max(r.y + 14, oben - 10), g = 9;
    beschriften(c, k, st, xy, r, breite, [x, y]);
    c.beginPath();
    c.moveTo(x, y + g);
    c.bezierCurveTo(x - g * 1.9, y - g * .25, x - g * .75, y - g * 1.45, x, y - g * .45);
    c.bezierCurveTo(x + g * .75, y - g * 1.45, x + g * 1.9, y - g * .25, x, y + g);
    c.closePath();
    c.strokeStyle = st.halo;
    c.lineWidth = 4;
    c.stroke();
    c.fillStyle = st.herz;
    c.fill();
    c.restore();
    c.strokeStyle = st.zart;
    c.lineWidth = .8;
    c.strokeRect(r.x, r.y, r.w, r.h);

    const zeile = (text, yy, familie, groesse, gewicht, sperr, farbe) => {
      c.fillStyle = farbe;
      c.textBaseline = 'alphabetic';
      const lang = () => [...text].reduce((a, ch) => a + c.measureText(ch).width, 0) + sperr * groesse * (text.length - 1);
      const setzen = () => { c.font = `${gewicht} ${groesse}px "${familie}"`; };
      setzen();
      while (lang() > r.w && groesse > 6) { groesse *= .95; setzen(); }
      if (!sperr) { c.textAlign = 'center'; c.fillText(text, W / 2, yy); return; }
      c.textAlign = 'left';
      let xx = W / 2 - lang() / 2;
      for (const ch of text) { c.fillText(ch, xx, yy); xx += c.measureText(ch).width + sperr * groesse; }
    };
    const u = r.y + r.h;
    zeile(((o.titel || '').trim() || 'Zuhause').toUpperCase(), u + 52, SCHRIFT, 42, 700, .12, st.titel);
    zeile((o.namen || '').trim() || 'Eure Namen', u + 82, ZIER, 25, 600, 0, st.titel);
    c.fillStyle = st.zart;
    c.fillRect(W / 2 - 24, u + 93, 48, 1);
    zeile([(o.zeile || '').trim(), k.ort].filter(Boolean).join('  ·  ').toUpperCase(), u + 109, SCHRIFT, 9.5, 400, .25, st.zart);
    zeile(`${k.lat.toFixed(4)}° N  ·  ${k.lon.toFixed(4)}° E`, u + 124, SCHRIFT, 7.5, 400, .2, st.titel);
    zeile('Kartendaten © OpenStreetMap-Mitwirkende', H - 9, SCHRIFT, 5, 400, 0, st.zart);
  }

  function lupe() {
    const d = document.createElement('dialog');
    d.className = 'hk-lupe';
    const img = new Image();
    img.src = rahmen.querySelector('canvas').toDataURL('image/png');
    img.alt = 'Vergrößerte Vorschau';
    img.onclick = (e) => {
      const x = e.offsetX / img.clientWidth, y = e.offsetY / img.clientHeight;
      if (d.classList.toggle('hk-nah')) d.scrollTo(x * img.clientWidth - d.clientWidth / 2, y * img.clientHeight - d.clientHeight / 2);
    };
    const zu = document.createElement('button');
    zu.type = 'button';
    zu.textContent = 'Schließen ✕';
    zu.onclick = () => d.close();
    d.append(zu, img);
    d.onclose = () => d.remove();
    document.body.append(d);
    d.showModal();
  }

  window.hkPoster = { laden, zeichnen, fonts: () => Promise.all([
    document.fonts.load(`400 20px "${SCHRIFT}"`), document.fonts.load(`700 20px "${SCHRIFT}"`), document.fonts.load(`600 20px "${ZIER}"`)]) };

  document.addEventListener('input', (e) => {
    const k = e.target.closest?.('.hk-konf [data-k]')?.dataset.k;
    if (!k) return;
    z.felder[k] = e.target.value;
    try { sessionStorage.setItem('hk-felder', JSON.stringify(z.felder)); } catch (err) { /* ohne Speicher */ }
    if (k === 'adresse' || k === 'ort') {
      z.karte = null;
      z.status = '';
      z.unbekannt = z.trotzdem = false;
      clearTimeout(zeitgeber);
      zeitgeber = setTimeout(karteHolen, 1500);
    }
    abgleichen();
  });

  document.addEventListener('change', (e) => {
    if (e.target.closest?.('.hk-konf [data-k]')) karteHolen();
    if (e.target.matches?.('.hk-trotzdem [type="checkbox"]')) z.trotzdem = e.target.checked;
    setTimeout(abgleichen);
  });

  // Enter in einem Feld soll die Karte zeigen, nicht schon in den Warenkorb legen
  document.addEventListener('keydown', (e) => {
    if (e.key !== 'Enter' || !e.target.closest?.('.hk-konf [data-k]')) return;
    e.preventDefault();
    karteHolen();
  });

  document.addEventListener('click', (e) => {
    const k = e.target.closest?.('.hk-konf button, .hk-vorschau button, .hk-vorschau canvas');
    const b = box();
    if (!k || !b) return;
    if (k.matches('[data-lupe], .hk-vorschau canvas')) return lupe();
    const kachel = k.closest('button');
    if (!kachel) return;
    const d = kachel.dataset;
    if (d.modus) z.modus = d.modus;
    if (d.ansicht) z.ansicht = d.ansicht;
    if (d.farbe) { if (istZuhause(b)) themaWaehlen(b, d.farbe); else z.farbe = d.farbe; }
    if (d.groesse) themaWaehlen(b, d.groesse);
    abgleichen();
  });

  // Vor dem Theme abfangen: nicht gefundene Adresse erst bestaetigen lassen,
  // bei eigener Adresse die Zuhause-Variante in den Warenkorb legen
  window.addEventListener('submit', (e) => {
    const b = box();
    if (!b || e.target !== formular(b) || !(istZuhause(b) || z.modus === 'eigen')) return;
    const stopp = () => { e.preventDefault(); e.stopImmediatePropagation(); };
    if (z.unbekannt && !z.trotzdem) {
      stopp();
      b.querySelector('.hk-status').scrollIntoView({ behavior: 'smooth', block: 'center' });
      return;
    }
    if (istZuhause(b)) return;
    const feld = e.target.querySelector('[name="id"]');
    const v = auswahl(b);
    if (!feld || !v) { stopp(); return; }
    const vorher = feld.value;
    feld.value = v.id;
    setTimeout(() => { feld.value = vorher; });
  }, true);

  if (skript?.dataset.beispiel) {
    Promise.all([fetch(skript.dataset.beispiel).then((r) => r.json()), window.hkPoster.fonts()]).then(([karte]) => {
      z.beispiel = karte;
      z.marke = z.kacheln = '';
      abgleichen();
    }).catch(() => {});
  }
  window.matchMedia('(max-width: 749px)').addEventListener('change', abgleichen);
  setInterval(abgleichen, 400);
  abgleichen();
  // gespeicherte Adresse neu pruefen und zeichnen
  karteHolen();
})();
