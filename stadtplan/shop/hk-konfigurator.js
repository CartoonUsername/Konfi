/* Konfigurator: 2D-Vorschau und Warenkorb. Layout und Farben wie generator/zuhause.py. */
(() => {
  if (window.hkKonf) return;
  window.hkKonf = true;
  const skript = document.currentScript;
  const WORT = skript?.dataset.wort || 'Montserrat';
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
  // Kartenausschnitt: halbe Breite des Kartenfelds in Metern
  const RADIEN = { Nah: 250, Mittel: 400, Weit: 600 };
  const radius = (o) => RADIEN[o.ausschnitt] || RADIEN.Mittel;
  // Wahlfelder mit Standardwert; der Wert geht als Eigenschaft in die Bestellung
  const WAHL = { ausschnitt: 'Mittel', form: 'Rechteck', symbol: 'Herz' };

  // Umriss des Kartenfelds
  function umriss(form, r) {
    const p = new Path2D(), mx = r.x + r.w / 2, my = r.y + r.h / 2;
    if (form === 'Kreis') p.arc(mx, my, Math.min(r.w, r.h) / 2, 0, 2 * Math.PI);
    else if (form === 'Herz') {
      const h = Math.min(r.h, r.w * .94), y = my - h / 2, w = r.w / 2;
      p.moveTo(mx, y + h);
      p.bezierCurveTo(mx - w * .3, y + h * .82, mx - w, y + h * .62, mx - w, y + h * .29);
      p.bezierCurveTo(mx - w, y - h * .07, mx - w * .22, y - h * .08, mx, y + h * .2);
      p.bezierCurveTo(mx + w * .22, y - h * .08, mx + w, y - h * .07, mx + w, y + h * .29);
      p.bezierCurveTo(mx + w, y + h * .62, mx + w * .3, y + h * .82, mx, y + h);
      p.closePath();
    } else if (form === 'Haus') {
      const dach = r.y + r.h * .3;
      [[mx, r.y], [r.x + r.w * .72, r.y + r.h * .13], [r.x + r.w * .72, r.y + r.h * .04], [r.x + r.w * .84, r.y + r.h * .04],
        [r.x + r.w * .84, r.y + r.h * .2], [r.x + r.w, dach], [r.x + r.w * .9, dach], [r.x + r.w * .9, r.y + r.h],
        [r.x + r.w * .1, r.y + r.h], [r.x + r.w * .1, dach], [r.x, dach]].forEach(([x, y], i) => (i ? p.lineTo(x, y) : p.moveTo(x, y)));
      p.closePath();
    } else p.rect(r.x, r.y, r.w, r.h);
    return p;
  }

  // Markierung ueber dem Haus: Herz, Stern oder Nadel um (x, y) mit halber Hoehe g
  function zeichen(symbol, x, y, g) {
    const p = new Path2D();
    if (symbol === 'Stern') {
      for (let i = 0; i < 10; i++) {
        const w = -Math.PI / 2 + i * Math.PI / 5, l = g * (i % 2 ? .52 : 1.25);
        p[i ? 'lineTo' : 'moveTo'](x + Math.cos(w) * l, y + Math.sin(w) * l);
      }
      p.closePath();
    } else if (symbol === 'Nadel') {
      p.moveTo(x, y + g);
      p.bezierCurveTo(x - g * .4, y + g * .3, x - g, y - g * .1, x - g, y - g * .55);
      p.arc(x, y - g * .55, g, Math.PI, 0);
      p.bezierCurveTo(x + g, y - g * .1, x + g * .4, y + g * .3, x, y + g);
      p.closePath();
      p.moveTo(x + g * .38, y - g * .55);
      p.arc(x, y - g * .55, g * .38, 0, 2 * Math.PI);
    } else {
      p.moveTo(x, y + g);
      p.bezierCurveTo(x - g * 1.9, y - g * .25, x - g * .75, y - g * 1.45, x, y - g * .45);
      p.bezierCurveTo(x + g * .75, y - g * 1.45, x + g * 1.9, y - g * .25, x, y + g);
      p.closePath();
    }
    return p;
  }

  // Zustand lebt ausserhalb des DOM: beim Groessenwechsel baut das Theme die Produktdetails neu auf.
  const z = { modus: 'eigen', farbe: 'Salbei', ansicht: 'poster', felder: {}, karte: null, beispiel: null,
    status: '', laedt: false, gesucht: '', marke: '', kacheln: '',
    unbekannt: false, trotzdem: false, motiv: null, haus: '' };
  try { z.felder = JSON.parse(sessionStorage.getItem('hk-felder')) || {}; } catch (e) { /* ohne Speicher */ }
  const PFLICHT_MUSTER = [/\s\d+\s*[a-zA-Z]?$/, /^\d{5}\s+\S.+$/];
  let rahmen = null, zeitgeber = 0;

  const box = () => document.querySelector('.hk-konf');
  const abschnitt = (b) => b.closest('.shopify-section');
  const istZuhause = (b) => b.dataset.zuhause === 'true';
  const formular = (b) => document.getElementById(b.dataset.form);
  const lesen = (b, klasse) => JSON.parse(b.querySelector(klasse).textContent);
  const motiv = (b) => z.motiv || b.dataset.motiv;
  const euro = (cent) => (cent / 100).toLocaleString('de-DE', { style: 'currency', currency: 'EUR' });

  const OHNE = 'Ohne Rahmen';
  const ausf = (v) => v.ausf || OHNE;

  // Welche Zuhause-Variante (Farbe und Groesse) gerade eingestellt ist
  function auswahl(b) {
    const id = Number(formular(b)?.querySelector('[name="id"]')?.value);
    const alle = lesen(b, '.hk-konf-varianten');
    if (istZuhause(b)) return alle.find((v) => v.id === id) || alle[0];
    const eigene = lesen(b, '.hk-konf-eigene');
    const titel = (eigene.find((v) => v.id === id) || eigene[0]).titel;
    const [groesse, au = OHNE] = titel.split(' / ');
    return alle.find((v) => v.farbe === z.farbe && v.groesse === groesse && ausf(v) === au);
  }

  // Die Kacheln bedienen die (ausgeblendete) Variantenauswahl des Themes, damit Preis und Warenkorb stimmen
  function themaWaehlen(b, wert) {
    const feld = [...abschnitt(b).querySelectorAll('variant-picker input[type="radio"]')].find((i) => i.value === wert);
    if (feld && !feld.checked) feld.click();
  }

  function kacheln(b, v) {
    const alle = lesen(b, '.hk-konf-varianten');
    const art = motiv(b);
    const marke = `${v.farbe}|${v.groesse}|${ausf(v)}|${art}|${Boolean(z.beispiel)}`;
    const farben = b.querySelector('.hk-farben'), groessen = b.querySelector('.hk-groessen');
    if (marke === z.kacheln && farben.children.length) return;
    z.kacheln = marke;
    const knopf = (art, wert, an, inhalt) => `<button type="button" class="hk-kachel" data-${art}="${wert}" aria-pressed="${an}">${inhalt}</button>`;
    farben.innerHTML = Object.keys(art === 'Schriftkarte' ? WORT_FARBEN : STILE).map((f) => knopf('farbe', f, f === v.farbe,
      `<canvas data-mini="${f}"></canvas><span>${f}</span>`)).join('');
    const andere = alle.filter((a) => a.farbe === v.farbe && a.groesse === v.groesse);
    b.querySelector('.hk-ausf-kopf').hidden = andere.length < 2;
    b.querySelector('.hk-ausf').innerHTML = andere.length < 2 ? '' : andere.map((a) => knopf('ausf', ausf(a), ausf(a) === ausf(v),
      `<strong>${ausf(a)}</strong><span>${euro(a.preis)}</span>`)).join('');
    groessen.innerHTML = alle.filter((a) => a.farbe === v.farbe && (ausf(a) === ausf(v)
      || (ausf(a) === OHNE && !alle.some((x) => x.farbe === a.farbe && x.groesse === a.groesse && ausf(x) === ausf(v))))).map((a) => knopf('groesse', a.groesse, a.groesse === v.groesse,
      `<strong>${a.groesse}</strong><span>${euro(a.preis)}</span>`)).join('');
    if (z.beispiel) for (const c of farben.querySelectorAll('canvas')) {
      const gross = document.createElement('canvas');
      zeichnen(gross, z.beispiel, { farbe: c.dataset.mini, groesse: '30 x 40', motiv: art }, 1000);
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
      '<div class="hk-buehne"><img class="hk-raum" alt="" loading="lazy"><div class="hk-bild">' +
      '<svg class="hk-schnur" viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true"><polyline points="0,100 50,4 100,100"/></svg>' +
      '<canvas role="img" aria-label="Vorschau deines Posters"></canvas></div>' +
      '<div class="hk-hinweis" role="status" hidden></div></div><p></p>';
    el.querySelector('.hk-raum').src = skript.dataset.wand;
    return el;
  }

  // "Wie abgebildet": das Poster aus dem Titelfoto ausschneiden, passend zum gewaehlten Format
  function fotoZeichnen(c, bild, breit, hoch) {
    const q = [bild.naturalWidth * .125, bild.naturalHeight * .0815, bild.naturalWidth * .75, bild.naturalHeight * .836];
    c.width = 1200;
    c.height = Math.round(1200 * hoch / breit);
    const g = c.getContext('2d');
    // Die Ecke des Posters liefert die Papierfarbe fuer den Rand, wenn das Format anders geschnitten ist
    g.drawImage(bild, q[0] + 4, q[1] + 4, 1, 1, 0, 0, c.width, c.height);
    const passt = Math.abs(q[2] / q[3] / (breit / hoch) - 1) < .025;
    const f = (passt ? Math.max : Math.min)(c.width / q[2], c.height / q[3]);
    g.drawImage(bild, ...q, (c.width - q[2] * f) / 2, (c.height - q[3] * f) / 2, q[2] * f, q[3] * f);
  }

  function vorschau(b, eigen, v) {
    const spalte = abschnitt(b)?.querySelector('.product-information__media');
    if (!spalte) return;
    // Bei den Fotos erscheint die Vorschau, sobald Groesse oder Ausfuehrung gewaehlt werden
    const foto = !eigen && Boolean(b.dataset.titel) && (z.angefasst || ausf(v) !== OHNE);
    spalte.classList.toggle('hk-zeigt', eigen || foto);
    if (!eigen && !foto) { rahmen?.remove(); return; }
    rahmen ||= bauen();
    // Am Handy bleibt die Vorschau beim Eintippen oben kleben, am Rechner steht sie links anstelle der Fotos
    const schmal = window.matchMedia('(max-width: 749px)').matches;
    const ziel = schmal ? b : spalte;
    if (rahmen.parentElement !== ziel) ziel.prepend(rahmen);
    if (rahmen.dataset.ansicht !== z.ansicht) rahmen.dataset.ansicht = z.ansicht;
    for (const k of rahmen.querySelectorAll('[data-ansicht]')) if (k.tagName === 'BUTTON') k.setAttribute('aria-pressed', k.dataset.ansicht === z.ansicht);
    const hinweis = rahmen.querySelector('.hk-hinweis');
    const text = foto ? '' : z.status;
    if (hinweis.textContent !== text) hinweis.textContent = text;
    hinweis.hidden = !text;
    hinweis.classList.toggle('hk-laedt', !foto && z.laedt);
    if (foto && !z.titel) {
      z.titel = new Image();
      z.titel.onload = () => { z.marke = ''; abgleichen(); };
      z.titel.src = b.dataset.titel;
    }
    const karte = z.karte || z.beispiel;
    if (foto ? !z.titel.naturalWidth : !karte) return;
    const f = z.felder;
    const marke = [v.farbe, v.groesse, ausf(v), motiv(b), f.ausschnitt, f.form, f.symbol, f.titel, f.namen, f.zeile, foto ? 'foto' : karte.nr, z.ansicht].join('|');
    if (marke === z.marke) return;
    z.marke = marke;
    const [breit, hoch] = v.groesse.match(/\d+/g).map(Number);
    rahmen.style.setProperty('--breit', breit);
    rahmen.style.setProperty('--hoch', hoch);
    rahmen.dataset.ausf = { Holzrahmen: 'rahmen', Posterleisten: 'leisten' }[ausf(v)] || 'ohne';
    rahmen.querySelector('p').textContent = [foto ? '' : z.karte ? 'Deine Karte' : 'Beispielkarte', v.groesse,
      ausf(v) === OHNE ? 'ohne Rahmen' : `mit ${ausf(v)}`,
      z.ansicht === 'wand' ? 'maßstäblich über einem 2,30-m-Sofa' : (foto || z.karte ? '' : 'mit deiner Adresse wird es eure')]
      .filter(Boolean).join(' · ');
    if (foto) return fotoZeichnen(rahmen.querySelector('canvas'), z.titel, breit, hoch);
    zeichnen(rahmen.querySelector('canvas'), karte, { ...f, adresse: z.karte ? f.adresse : '', namen: f.namen || 'Anna & Jonas', farbe: v.farbe, groesse: v.groesse, motiv: motiv(b) }, 1600);
  }

  function abgleichen() {
    const b = box();
    if (!b) return;
    const eigen = istZuhause(b) || z.modus === 'eigen';
    let v = auswahl(b);
    if (!v) return;
    if (eigen && motiv(b) === 'Schriftkarte' && !WORT_FARBEN[v.farbe]) {
      if (istZuhause(b)) themaWaehlen(b, 'Salbei'); else z.farbe = 'Salbei';
      v = auswahl(b);
    }
    const bereich = b.querySelector('.hk-eigen');
    if (bereich.hidden === eigen) bereich.hidden = !eigen;
    for (const k of b.querySelectorAll('[data-modus]')) k.setAttribute('aria-pressed', k.dataset.modus === z.modus);
    for (const i of b.querySelectorAll('[data-k]')) {
      i.disabled = !eigen;
      i.required = eigen && !['zeile', 'titel'].includes(i.dataset.k);
      if (z.felder[i.dataset.k] !== undefined && i !== document.activeElement) i.value = z.felder[i.dataset.k];
    }
    const art = motiv(b);
    for (const k of b.querySelectorAll('[data-motivwahl]')) k.setAttribute('aria-pressed', k.dataset.motivwahl === art);
    const feld = b.querySelector('.hk-motiv');
    feld.value = art;
    feld.disabled = !eigen;
    for (const [name, standard] of Object.entries(WAHL)) {
      const wert = z.felder[name] || standard;
      for (const k of b.querySelectorAll(`[data-wahl="${name}"]`)) k.setAttribute('aria-pressed', k.dataset.wert === wert);
      const ziel = b.querySelector(`input[data-eigenschaft="${name}"]`);
      ziel.value = wert;
      ziel.disabled = !eigen;
    }
    const haus = b.querySelector('.hk-haus');
    haus.value = z.haus;
    haus.disabled = !(eigen && z.haus && art === 'Stadtplan');
    b.querySelector('[data-hauswahl]').hidden = !(eigen && z.karte && art === 'Stadtplan');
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
    z.haus = '';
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
    const mLat = 111320, mLon = 111320 * Math.cos(lat * Math.PI / 180), halb = RADIEN.Weit * 1.25;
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
  function beschriften(c, k, st, xy, rand, breite, herz, innen) {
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
            if (!innen(x, y) || x < rand.x + 4 || x > rand.x + rand.w - 4 || y < rand.y + 4 || y > rand.y + rand.h - 4 ||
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

  // Schriftkarte wie generator/konzepte/schrift.py: das Viertel nur aus seinen Strassennamen
  const WORT_FARBEN = { 'Weiß': ['#FFFFFF', '#111111', '#C2362B'], 'Schwarz': ['#141414', '#F2EFE8', '#E9555F'],
    'Salbei': ['#E6EADB', '#2F3D2B', '#B5654A'] };
  const RANG = { motorway: 0, trunk: 0, primary: 0, secondary: 1, tertiary: 1, unclassified: 2, residential: 2,
    living_street: 2, pedestrian: 2, service: 3, footway: 3 };

  // Strassenstuecke zu moeglichst langen Zuegen verbinden (an Kreuzungen geradeaus weiter)
  function ketten(linien) {
    const offen = linien.map((l) => l.slice()).sort((a, b) => b.length - a.length);
    const richtung = (a, b) => Math.atan2(b[1] - a[1], b[0] - a[0]);
    const aus = [];
    while (offen.length) {
      let k = offen.shift();
      for (let seite = 0; seite < 2; seite++) {
        for (;;) {
          let best = null;
          offen.forEach((st, i) => {
            for (const t of [st, st.slice().reverse()]) {
              if (Math.hypot(k.at(-1)[0] - t[0][0], k.at(-1)[1] - t[0][1]) >= 2) continue;
              let d = richtung(k.at(-2), k.at(-1)) - richtung(t[0], t[1]);
              d = Math.abs(Math.atan2(Math.sin(d), Math.cos(d)));
              if (d < 1 && (!best || d < best.d)) best = { d, i, t };
            }
          });
          if (!best) break;
          offen.splice(best.i, 1);
          k = k.concat(best.t.slice(1));
        }
        k.reverse();
      }
      aus.push(k);
    }
    return aus;
  }

  // Die eigene Strasse: wie eingetippt, sonst die benannte Strasse am naechsten beim Haus
  function eigeneStrasse(k, adresse) {
    const kurz = (t) => (t || '').toLowerCase().replace(/strasse|straße|str\./g, 'str').replace(/[^a-z0-9äöü]/g, '');
    const gesucht = kurz((adresse || '').replace(/\s*\d+\s*[a-zA-Z]?$/, ''));
    const treffer = gesucht && k.wege.find((w) => kurz(w.name) === gesucht);
    if (treffer) return treffer.name;
    let best = null, abst = Infinity;
    for (const w of k.wege) {
      if (!w.name) continue;
      for (const p of w.pts) {
        const d = Math.hypot(p[0] - k.haus[0][0][0], p[1] - k.haus[0][0][1]);
        if (d < abst) { abst = d; best = w.name; }
      }
    }
    return best;
  }

  const mitteVon = (ring) => [0, 1].map((i) => ring.slice(0, -1).reduce((a, p) => a + p[i], 0) / (ring.length - 1));
  // Gebaeude, in dem der Punkt liegt, sonst das naechste im Umkreis von 30 m
  function hausBei(k, pt) {
    const drin = (ring) => ring.reduce((innen, a, i) => {
      const b = ring[(i || ring.length) - 1];
      return (a[1] > pt[1]) !== (b[1] > pt[1]) && pt[0] < (b[0] - a[0]) * (pt[1] - a[1]) / (b[1] - a[1]) + a[0] ? !innen : innen;
    }, false);
    const treffer = k.haeuser.find((h) => drin(h[0]));
    if (treffer) return treffer;
    const weit = (h) => { const m = mitteVon(h[0]); return Math.hypot(m[0] - pt[0], m[1] - pt[1]); };
    const nah = k.haeuser.reduce((best, h) => (weit(h) < weit(best) ? h : best));
    return weit(nah) < 30 ? nah : null;
  }

  function hausSetzen(k, ring) {
    k.haus = ring;
    k.nr = Date.now();
  }

  function zeichnenSchrift(c, k, o, H) {
    const [bg, tinte, akzent] = WORT_FARBEN[o.farbe] || WORT_FARBEN.Salbei;
    c.fillStyle = bg;
    c.fillRect(0, 0, 500, H);
    const r = { x: 26, y: 26, w: 448, h: H - 176 }, s = r.w / (2.1 * radius(o));
    const xy = (p) => [r.x + r.w / 2 + p[0] * s, r.y + r.h / 2 - p[1] * s];
    const held = eigeneStrasse(k, o.adresse);
    const gruppen = new Map();
    for (const w of k.wege) {
      if (!w.name || RANG[w.art] === undefined) continue;
      const schluessel = `${RANG[w.art]}|${w.name}`;
      if (!gruppen.has(schluessel)) gruppen.set(schluessel, { name: w.name, rang: RANG[w.art], linien: [] });
      gruppen.get(schluessel).linien.push(w.pts);
    }
    const laenge = (p) => p.reduce((a, q, i) => (i ? a + Math.hypot(q[0] - p[i - 1][0], q[1] - p[i - 1][1]) : 0), 0);
    // die eigene Strasse zuerst, damit sie sicher Platz bekommt
    const reihen = [...gruppen.values()].map((g) => ({ ...g, lang: g.linien.reduce((a, l) => a + laenge(l), 0) }))
      .sort((a, b) => (b.name === held) - (a.name === held) || a.rang - b.rang || b.lang - a.lang);
    const ecken = k.haus[0].slice(0, -1);
    const haus = xy([0, 1].map((i) => ecken.reduce((a, p) => a + p[i], 0) / ecken.length));
    const belegt = new Set();
    const zellen = (x, y, rr) => {
      const z = [];
      const fx = Math.floor(x / 1.6), fy = Math.floor(y / 1.6);
      for (let i = -rr; i <= rr; i++) for (let j = -rr; j <= rr; j++) z.push((fx + i) * 10000 + fy + j);
      return z;
    };
    for (const z of zellen(haus[0], haus[1], 7)) belegt.add(z);
    const rahmenform = umriss(o.form, r), geformt = Boolean(o.form) && o.form !== 'Rechteck', je = c.getTransform().a;
    c.save();
    c.clip(rahmenform);
    c.textAlign = 'left';
    c.textBaseline = 'alphabetic';

    function setzen(name, rang, zug, faktor) {
      const eigen = name === held;
      const fs = Math.max([11.5, 8.8, 6.3, 4.6][rang] * faktor * (eigen ? 1.25 : 1), 3.6);
      let pts = zug.map(xy);
      if (pts.at(-1)[0] < pts[0][0]) pts = pts.reverse();
      const seg = pts.slice(1).map((q, i) => Math.hypot(q[0] - pts[i][0], q[1] - pts[i][1]));
      const lang = seg.reduce((a, b) => a + b, 0);
      const bei = (t) => {
        for (let i = 0; i < seg.length; i++) {
          if (t <= seg[i] && seg[i] > 0) {
            const a = pts[i], b = pts[i + 1];
            return [a[0] + (b[0] - a[0]) * t / seg[i], a[1] + (b[1] - a[1]) * t / seg[i]];
          }
          t -= seg[i];
        }
        return pts.at(-1);
      };
      const wort = rang < 2 || eigen ? name.toUpperCase() : name;
      c.font = `${rang < 3 ? 700 : 400} ${fs}px "${WORT}"`;
      const adv = [...wort].map((ch) => c.measureText(ch).width + fs * .04);
      const ww = adv.reduce((a, b) => a + b, 0), luecke = fs * 1.5;
      if (ww > lang) return 0;
      const n = Math.max(1, Math.floor((lang + luecke) / (ww + luecke)));
      let pos = (lang - n * ww - (n - 1) * luecke) / 2, gesetzt = 0;
      while (pos + ww <= lang + .01) {
        let x = pos, ok = true;
        const folge = [], neu = [];
        [...wort].every((ch, i) => {
          const p = bei(x), q = bei(x + adv[i]), m = bei(x + adv[i] / 2);
          const w = Math.atan2(q[1] - p[1], q[0] - p[0]);
          // In Herz, Haus und Kreis nur ganze Woerter: jeder Buchstabe muss in der Form liegen
          if (geformt) {
            const nx = -Math.sin(w) * fs * .45, ny = Math.cos(w) * fs * .45;
            if (![p, q].every(([px, py]) => [1, -1].every((v) => c.isPointInPath(rahmenform, (px + v * nx) * je, (py + v * ny) * je)))) ok = false;
          }
          if (ch.trim()) {
            const z = zellen(m[0], m[1], Math.max(1, Math.round(fs * .36 / 1.6)));
            if (z.some((v) => belegt.has(v))) ok = false;
            neu.push(...z);
          }
          if (folge.length) {
            const d = w - folge.at(-1).w;
            if (Math.abs(Math.atan2(Math.sin(d), Math.cos(d))) > .6) ok = false;
          }
          folge.push({ ch, p, w });
          x += adv[i];
          return ok;
        });
        if (!ok) { pos += 3; continue; }
        for (const v of neu) belegt.add(v);
        c.fillStyle = eigen ? akzent : tinte;
        for (const t of folge) {
          c.save();
          c.translate(...t.p);
          c.rotate(t.w);
          c.fillText(t.ch, 0, fs * .35);
          c.restore();
        }
        gesetzt++;
        pos += ww + luecke;
      }
      return gesetzt;
    }

    for (const g of reihen) {
      for (const zug of ketten(g.linien)) {
        if (zug.length < 2) continue;
        for (const faktor of [1, .8, .62, ...(geformt ? [.48] : [])]) if (setzen(g.name, g.rang, zug, faktor)) break;
      }
    }
    c.fillStyle = akzent;
    c.fill(zeichen(o.symbol, ...haus, 8), 'evenodd');
    c.restore();
    c.strokeStyle = tinte;
    c.lineWidth = .6;
    c.stroke(rahmenform);

    const zeile = (text, yy, familie, groesse, gewicht, sperr, farbe) => {
      c.fillStyle = farbe;
      const setze = () => { c.font = `${gewicht} ${groesse}px "${familie}"`; };
      const lang = () => [...text].reduce((a, ch) => a + c.measureText(ch).width, 0) + sperr * groesse * (text.length - 1);
      setze();
      while (lang() > r.w && groesse > 5) { groesse *= .95; setze(); }
      if (!sperr) { c.textAlign = 'center'; c.fillText(text, 250, yy); c.textAlign = 'left'; return; }
      let xx = 250 - lang() / 2;
      for (const ch of text) { c.fillText(ch, xx, yy); xx += c.measureText(ch).width + sperr * groesse; }
    };
    const u = r.y + r.h;
    zeile(((o.titel || '').trim() || 'Zuhause').toUpperCase(), u + 52, ZIER, 46, 600, .12, tinte);
    zeile((o.namen || '').trim() || 'Eure Namen', u + 80, ZIER, 24, 600, 0, tinte);
    zeile([(o.zeile || '').trim(), k.ort].filter(Boolean).join('  ·  ').toUpperCase(), u + 103, WORT, 8.5, 700, .28, akzent);
    zeile(`${k.lat.toFixed(4)}° N  ·  ${k.lon.toFixed(4)}° E`, u + 118, WORT, 7, 400, .2, tinte);
    zeile('Kartendaten © OpenStreetMap-Mitwirkende', H - 10, WORT, 5, 400, 0, tinte);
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
    if (o.motiv === 'Schriftkarte') return zeichnenSchrift(c, k, o, H);
    c.fillStyle = st.bg;
    c.fillRect(0, 0, W, H);
    const r = { x: 30, y: 30, w: 440, h: H - 184 }, s = r.w / (2 * radius(o));
    bild.hkGeo = { r, s, H };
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
    const rahmenform = umriss(o.form, r), je = pixel / W;
    c.save();
    c.clip(rahmenform);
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
    // Beschriftung nur dort, wo auch die Punkte daneben noch in der Form liegen
    const innen = (px, py) => [[-4, 0], [4, 0], [0, -4], [0, 4]].every(([dx, dy]) => c.isPointInPath(rahmenform, (px + dx) * je, (py + dy) * je));
    beschriften(c, k, st, xy, r, breite, [x, y], innen);
    const marker = zeichen(o.symbol, x, y, g);
    c.strokeStyle = st.halo;
    c.lineWidth = 4;
    c.stroke(marker);
    c.fillStyle = st.herz;
    c.fill(marker, 'evenodd');
    c.restore();
    c.strokeStyle = st.zart;
    c.lineWidth = o.form && o.form !== 'Rechteck' ? 1.4 : .8;
    c.stroke(rahmenform);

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

  function lupe(waehlen) {
    const d = document.createElement('dialog');
    d.className = 'hk-lupe';
    const img = new Image();
    img.src = rahmen.querySelector('canvas').toDataURL('image/png');
    img.alt = 'Vergrößerte Vorschau';
    img.onclick = (e) => {
      const x = e.offsetX / img.clientWidth, y = e.offsetY / img.clientHeight;
      if (waehlen) {
        const { r, s: m, H } = rahmen.querySelector('canvas').hkGeo;
        const haus = hausBei(z.karte, [(x * 500 - r.x - r.w / 2) / m, (r.y + r.h / 2 - y * H) / m]);
        if (!haus) { zu.textContent = 'Dort steht kein Haus, tippe auf ein Gebäude · Abbrechen ✕'; return; }
        hausSetzen(z.karte, haus);
        const mitte = mitteVon(haus[0]);
        z.haus = `${(z.karte.lat + mitte[1] / 111320).toFixed(6)},${(z.karte.lon + mitte[0] / (111320 * Math.cos(z.karte.lat * Math.PI / 180))).toFixed(6)}`;
        d.close();
        abgleichen();
        return;
      }
      if (d.classList.toggle('hk-nah')) d.scrollTo(x * img.clientWidth - d.clientWidth / 2, y * img.clientHeight - d.clientHeight / 2);
    };
    const zu = document.createElement('button');
    zu.type = 'button';
    zu.textContent = waehlen ? 'Tippe auf dein Haus · Abbrechen ✕' : 'Schließen ✕';
    zu.onclick = () => d.close();
    d.append(zu, img);
    d.onclose = () => d.remove();
    document.body.append(d);
    d.showModal();
    if (waehlen) {
      d.classList.add('hk-nah', 'hk-waehlen');
      img.decode().then(() => d.scrollTo((img.clientWidth - d.clientWidth) / 2, img.clientHeight * .4 - d.clientHeight / 2));
    }
  }

  window.hkPoster = { laden, zeichnen, hausBei, hausSetzen, fonts: () => Promise.all([
    document.fonts.load(`400 20px "${SCHRIFT}"`), document.fonts.load(`700 20px "${SCHRIFT}"`), document.fonts.load(`600 20px "${ZIER}"`),
    document.fonts.load(`400 20px "${WORT}"`), document.fonts.load(`700 20px "${WORT}"`)]) };

  document.addEventListener('input', (e) => {
    const k = e.target.closest?.('.hk-konf [data-k]')?.dataset.k;
    if (!k) return;
    z.felder[k] = e.target.value;
    try { sessionStorage.setItem('hk-felder', JSON.stringify(z.felder)); } catch (err) { /* ohne Speicher */ }
    if (k === 'adresse' || k === 'ort') {
      z.karte = null;
      z.status = '';
      z.unbekannt = z.trotzdem = false;
      z.haus = '';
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
    if (k.closest('.hk-lupe')) return;
    if (k.matches('[data-lupe], .hk-vorschau canvas')) return lupe();
    const kachel = k.closest('button');
    if (!kachel) return;
    const d = kachel.dataset;
    if (d.modus) z.modus = d.modus;
    if (d.groesse || d.ausf) z.angefasst = true;
    if (d.motivwahl) z.motiv = d.motivwahl;
    if (d.wahl) {
      z.felder[d.wahl] = d.wert;
      try { sessionStorage.setItem('hk-felder', JSON.stringify(z.felder)); } catch (err) { /* ohne Speicher */ }
    }
    if ('hauswahl' in d) { z.ansicht = 'poster'; abgleichen(); return lupe(true); }
    if (d.ansicht) z.ansicht = d.ansicht;
    if (d.farbe) { if (istZuhause(b)) themaWaehlen(b, d.farbe); else z.farbe = d.farbe; }
    if (d.groesse) {
      // Gibt es die Groesse nicht in der gewaehlten Ausfuehrung (A4 mit Leisten), auf ohne Rahmen wechseln
      const v = auswahl(b);
      if (v && !lesen(b, '.hk-konf-varianten').some((a) => a.farbe === v.farbe && a.groesse === d.groesse && ausf(a) === ausf(v))) themaWaehlen(b, OHNE);
      themaWaehlen(b, d.groesse);
    }
    if (d.ausf) themaWaehlen(b, d.ausf);
    // Die Kachel sofort markieren: das Theme laedt Preis und Variante erst vom Server nach
    if (d.farbe || d.groesse || d.ausf) for (const x of kachel.parentElement.children) x.setAttribute('aria-pressed', x === kachel);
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
