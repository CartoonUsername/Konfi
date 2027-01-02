// Prüft, ob der Duobande-Server mit Shopify sprechen kann. Gibt nie Schlüssel oder Kundendaten aus.
const { SHOP, CLIENT_ID, CLIENT_SECRET } = process.env;

(async () => {
  const r = await fetch(`https://${SHOP}/admin/oauth/access_token`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    body: new URLSearchParams({ grant_type: 'client_credentials', client_id: CLIENT_ID, client_secret: CLIENT_SECRET }),
  });
  if (!r.ok) throw new Error(`Anmeldung abgelehnt (HTTP ${r.status}). ID und Secret prüfen, und ob die App im Shop installiert ist.`);
  const { access_token, scope } = await r.json();
  console.log('Anmeldung: ok');
  console.log('Rechte:', scope);
  const q = await fetch(`https://${SHOP}/admin/api/2026-07/graphql.json`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'X-Shopify-Access-Token': access_token },
    body: JSON.stringify({ query: '{ orders(first: 1) { nodes { shippingAddress { city } } } }' }),
  });
  const d = await q.json();
  if (d.errors) console.log('Bestellungen: FEHLER -', [].concat(d.errors).map((e) => e.message || e).join('; '));
  else console.log('Bestellungen: ok');
})().catch((e) => { console.error(e.message); process.exit(1); });
