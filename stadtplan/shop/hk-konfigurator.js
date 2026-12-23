/* Konfigurator: 2D-Vorschau und Warenkorb. Layout und Farben wie generator/zuhause.py. */
(() => {
  if (window.hkKonf) return;
  window.hkKonf = true;
  const skript = document.currentScript;
  const SCHRIFT = skript.dataset.schrift, ZIER = skript.dataset.zier;
  // Grund, Strassen, Wasser, Gruen, Gebaeude, Schrift, Herz
  const STILE = {
    'Weiß': ['#FFFFFF', '#161616', '#C9D9E0', null, null, '#161616', '#C8102E'],
    'Schwarz': ['#141414', '#F2EFE8', '#2C3A42', null, null, '#F2EFE8', '#E0313F'],
    'Salbei': ['#EEF0E8', '#24362A', '#7FA3AE', '#C3D3AC', null, '#24362A', '#B0492A'],
    'Häuser': ['#F5F1E8', '#FFFFFF', '#A9C3CB', '#D7DEC4', '#D9CDB8', '#2A2420', '#C8102E'],
  };
  const BREITE = { motorway: 4.2, trunk: 4, primary: 3.6, secondary: 3, tertiary: 2.5, residential: 1.7, unclassified: 1.7,
    living_street: 1.5, pedestrian: 1.3, service: .8, footway: .35, path: .35, cycleway: .35, steps: .35, track: .5 };
  const RADIUS = 450;
  // Zustand lebt ausserhalb des DOM: beim Groessenwechsel baut das Theme die Produktdetails neu auf.
  const z = { modus: 'bild', farbe: 'Weiß', felder: {}, karte: null, status: '', laedt: false };

  const box = () => document.querySelector('.hk-konf');
  const istZuhause = (b) => b.dataset.zuhause === 'true';
  const formular = (b) => document.getElementById(b.dataset.form);
  const lesen = (b, klasse) => JSON.parse(b.querySelector(klasse).textContent);

  function auswahl(b) {
    const id = Number(formular(b)?.querySelector('[name="id"]')?.value);
    const alle = lesen(b, '.hk-konf-varianten');
    if (istZuhause(b)) return alle.find((v) => v.id === id) || alle[0];
    const titel = (lesen(b, '.hk-konf-eigene').find((v) => v.id === id) || {}).titel;
    return alle.find((v) => v.farbe === z.farbe && v.groesse === titel);
  }

  function abgleichen() {
    const b = box();
    if (!b) return;
    const eigen = istZuhause(b) || z.modus === 'eigen';
    const bereich = b.querySelector('.hk-eigen');
    if (bereich.hidden === eigen) bereich.hidden = !eigen;
    for (const r of b.querySelectorAll('[name="hk-modus"]')) r.checked = r.value === z.modus;
    for (const r of b.querySelectorAll('[name="hk-farbe"]')) r.checked = r.value === z.farbe;
    for (const i of b.querySelectorAll('[data-k]')) {
      i.disabled = !eigen;
      i.required = eigen && i.dataset.k !== 'zeile';
      if (z.felder[i.dataset.k] !== undefined && i !== document.activeElement) i.value = z.felder[i.dataset.k];
    }
    const status = b.querySelector('.hk-status');
    if (status.textContent !== z.status) status.textContent = z.status;
    b.querySelector('.hk-knopf').disabled = z.laedt;
    const bild = b.querySelector('.hk-bild');
    bild.hidden = !z.karte;
    if (z.karte) {
      const v = auswahl(b);
      const marke = v && `${v.id}|${z.felder.namen}|${z.felder.zeile}|${z.karte.nr}`;
      if (v && bild.dataset.marke !== marke) {
        bild.dataset.marke = marke;
        zeichnen(bild, v);
      }
    }
  }

  async function suchen() {
    const strasse = (z.felder.adresse || '').trim(), ort = (z.felder.ort || '').trim();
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

  async function laden() {
    const { lat, lon, ort } = await suchen();
    const mLat = 111320, mLon = 111320 * Math.cos(lat * Math.PI / 180), halb = RADIUS * 1.4;
    const bb = [lat - halb / mLat, lon - halb / mLon, lat + halb / mLat, lon + halb / mLon].map((v) => v.toFixed(5)).join(',');
    const teile = [
      `way["highway"~"^(motorway|trunk|primary|secondary|tertiary|unclassified|residential|living_street|pedestrian|service|cycleway|footway|path|track|steps)(_link)?$"](${bb});`,
      `way["natural"="water"](${bb});`, `relation["natural"="water"](${bb});`, `way["waterway"="riverbank"](${bb});`,
      `way["leisure"~"^(park|garden|nature_reserve)$"](${bb});`, `relation["leisure"~"^(park|garden)$"](${bb});`,
      `way["landuse"~"^(forest|grass|meadow|recreation_ground|village_green|cemetery|allotments)$"](${bb});`,
      `way["natural"~"^(wood|scrub|grassland)$"](${bb});`, `way["building"](${bb});`, `relation["building"](${bb});`,
    ];
    const antwort = await fetch('https://overpass.openstreetmap.fr/api/interpreter', {
      method: 'POST', body: new URLSearchParams({ data: `[out:json][timeout:60];(${teile.join('')});out geom;` }),
    });
    if (!antwort.ok) throw new Error('Der Kartendienst ist gerade überlastet. Bitte gleich noch einmal versuchen.');
    const punkt = (p) => [(p.lon - lon) * mLon, (p.lat - lat) * mLat];
    const k = { lat, lon, ort, nr: Date.now(), wege: [], wasser: [], gruen: [], haeuser: [] };
    for (const el of (await antwort.json()).elements) {
      const t = el.tags || {};
      // Relationen: nur die Ringe, gefuellt mit "evenodd", damit Innenhoefe frei bleiben
      const ringe = el.type === 'relation'
        ? verbinden((el.members || []).filter((m) => m.geometry).map((m) => m.geometry.map(punkt)))
        : [(el.geometry || []).map(punkt)];
      if (t.highway) k.wege.push({ art: t.highway.replace('_link', ''), pts: ringe[0] });
      else if (t.building) k.haeuser.push(ringe);
      else if (t.natural === 'water' || t.waterway === 'riverbank') k.wasser.push(ringe);
      else k.gruen.push(ringe);
    }
    if (!k.wege.length || !k.haeuser.length) throw new Error('Für diese Adresse gibt es zu wenig Kartendaten.');
    k.haus = k.haeuser.reduce((best, h) => (abstand(h) < abstand(best) ? h : best));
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

  function zeichnen(bild, v) {
    const [bg, strasse, wasser, gruen, geb, schrift, rot] = STILE[v.farbe];
    const [bcm, hcm] = v.groesse.match(/\d+/g).map(Number);
    const W = 500, H = 500 * hcm / bcm, k = z.karte;
    bild.width = 1000;
    bild.height = Math.round(1000 * H / W);
    const c = bild.getContext('2d');
    c.scale(2, 2);
    c.fillStyle = bg;
    c.fillRect(0, 0, W, H);
    const fx = 38, fy = 38, fw = 424, fh = H - 200, s = fw / (2 * RADIUS);
    const xy = (p) => [fx + fw / 2 + p[0] * s, fy + fh / 2 - p[1] * s];
    const pfad = (pts) => pts.forEach((p, i) => (i ? c.lineTo(...xy(p)) : c.moveTo(...xy(p))));
    const flaechen = (liste, farbe) => {
      if (!farbe) return;
      c.fillStyle = farbe;
      for (const ringe of liste) {
        c.beginPath();
        for (const r of ringe) { pfad(r); c.closePath(); }
        c.fill('evenodd');
      }
    };
    c.save();
    c.beginPath();
    c.rect(fx, fy, fw, fh);
    c.clip();
    flaechen(k.gruen, gruen);
    flaechen(k.wasser, wasser);
    flaechen(k.haeuser, geb);
    c.lineCap = c.lineJoin = 'round';
    c.strokeStyle = strasse;
    for (const w of k.wege) {
      c.lineWidth = BREITE[w.art] || .6;
      c.beginPath();
      pfad(w.pts);
      c.stroke();
    }
    flaechen([k.haus], rot);
    const ecken = k.haus[0].slice(0, -1);
    const mitte = xy([0, 1].map((i) => ecken.reduce((a, p) => a + p[i], 0) / ecken.length));
    const x = mitte[0], y = mitte[1] - 9, r = 11;
    c.beginPath();
    c.moveTo(x, y + r);
    c.bezierCurveTo(x - r * 1.9, y - r * .25, x - r * .75, y - r * 1.45, x, y - r * .45);
    c.bezierCurveTo(x + r * .75, y - r * 1.45, x + r * 1.9, y - r * .25, x, y + r);
    c.closePath();
    c.strokeStyle = bg;
    c.lineWidth = 3.5;
    c.stroke();
    c.fillStyle = rot;
    c.fill();
    c.restore();

    const zeile = (text, yy, familie, groesse, fett, sperr) => {
      c.fillStyle = schrift;
      c.textBaseline = 'alphabetic';
      const breite = () => [...text].reduce((a, ch) => a + c.measureText(ch).width, 0) + sperr * groesse * (text.length - 1);
      const setzen = () => { c.font = `${fett ? 700 : 400} ${groesse}px "${familie}"`; };
      setzen();
      while (breite() > fw && groesse > 6) { groesse *= .95; setzen(); }
      if (!sperr) { c.textAlign = 'center'; c.fillText(text, W / 2, yy); return; }
      c.textAlign = 'left';
      let xx = W / 2 - breite() / 2;
      for (const ch of text) { c.fillText(ch, xx, yy); xx += c.measureText(ch).width + sperr * groesse; }
    };
    zeile('ZUHAUSE', H - 98, SCHRIFT, 46, false, .28);
    zeile(z.felder.namen || 'Eure Namen', H - 66, ZIER, 27, true, 0);
    zeile([(z.felder.zeile || '').trim(), k.ort].filter(Boolean).join('  ·  ').toUpperCase(), H - 44, SCHRIFT, 9.5, false, .22);
    zeile(`${k.lat.toFixed(4)}° N  ·  ${k.lon.toFixed(4)}° E`, H - 28, SCHRIFT, 8, false, .2);
    zeile('Kartendaten © OpenStreetMap-Mitwirkende', H - 10, SCHRIFT, 5, false, 0);
  }

  document.addEventListener('input', (e) => {
    const k = e.target.closest?.('.hk-konf [data-k]')?.dataset.k;
    if (!k) return;
    z.felder[k] = e.target.value;
    // andere Adresse: alte Karte nicht stehen lassen
    if (k === 'adresse' || k === 'ort') z.karte = null;
    abgleichen();
  });

  document.addEventListener('change', (e) => {
    if (!e.target.closest?.('.hk-konf')) return;
    if (e.target.name === 'hk-modus') z.modus = e.target.value;
    if (e.target.name === 'hk-farbe') z.farbe = e.target.value;
    abgleichen();
  });

  document.addEventListener('click', async (e) => {
    if (!e.target.closest?.('.hk-knopf') || z.laedt) return;
    z.laedt = true;
    z.karte = null;
    z.status = 'Deine Karte wird gezeichnet …';
    abgleichen();
    try {
      await Promise.all([document.fonts.load(`400 20px "${SCHRIFT}"`), document.fonts.load(`700 20px "${ZIER}"`)]);
      z.karte = await laden();
      z.status = '';
    } catch (err) {
      z.status = err instanceof TypeError ? 'Keine Verbindung zum Kartendienst. Bitte noch einmal versuchen.' : err.message;
    }
    z.laedt = false;
    abgleichen();
  });

  // Vor dem Theme abfangen: bei eigener Adresse die Zuhause-Variante in den Warenkorb legen
  window.addEventListener('submit', (e) => {
    const b = box();
    if (!b || istZuhause(b) || z.modus !== 'eigen' || e.target !== formular(b)) return;
    const feld = e.target.querySelector('[name="id"]');
    const v = auswahl(b);
    if (!feld || !v) { e.preventDefault(); e.stopImmediatePropagation(); return; }
    const vorher = feld.value;
    feld.value = v.id;
    setTimeout(() => { feld.value = vorher; });
  }, true);

  setInterval(abgleichen, 400);
  abgleichen();
})();
