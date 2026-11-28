const $ = s => document.querySelector(s);
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const ic = d => `<svg class="i" viewBox="0 0 24 24" aria-hidden="true">${d}</svg>`;
const ICONS = {
  home: ic('<path d="M3 11l9-8 9 8M5 10v10h5v-6h4v6h5V10"/>'),
  history: ic('<path d="M5 4h11a3 3 0 013 3v13H8a3 3 0 01-3-3V4zM5 17a3 3 0 013-3h11"/>'),
  credit: ic('<circle cx="9" cy="8" r="3.5"/><path d="M2.5 20c0-3.6 3-6 6.5-6s6.5 2.4 6.5 6M16 5a3.2 3.2 0 010 6M18 14c2.2.6 3.5 2.3 3.5 5"/>'),
  stock: ic('<path d="M3 7.5L12 3l9 4.5v9L12 21l-9-4.5v-9zM3 7.5l9 4.5 9-4.5M12 12v9"/>'),
  reports: ic('<path d="M3 21h18M6 21V11M11 21V4M16 21v-7"/>'),
  mic: ic('<rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5 11a7 7 0 0014 0M12 18v3"/>'),
  out: ic('<path d="M9 4H5v16h4M16 8l4 4-4 4M20 12H9"/>'),
  edit: ic('<path d="M4 20h4L19 9l-4-4L4 16v4zM13 7l4 4"/>'),
  del: ic('<path d="M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13"/>')
};
const NAV = [['home','Home'],['history','History'],['credit','Customer credit'],['stock','Stock'],['reports','Reports']];
// key (server reply templates), BCP-47 code (speech engines), native name
const LANGS = [['te','te-IN','తెలుగు'],['en','en-IN','English'],['hi','hi-IN','हिन्दी'],['ta','ta-IN','தமிழ்'],
  ['kn','kn-IN','ಕನ್ನಡ'],['ml','ml-IN','മലയാളം'],['mr','mr-IN','मराठी'],['bn','bn-IN','বাংলা'],
  ['gu','gu-IN','ગુજરાતી'],['pa','pa-IN','ਪੰਜਾਬੀ'],['or','or-IN','ଓଡ଼ିଆ'],['ur','ur-IN','اردو']];
const TYPES = ['sale','expense','credit','payment','purchase'];
const YES = ['yes','yeah','yep','ok','okay','save','confirm','correct','sure','avunu','అవును','సరే','సేవ్','हाँ','हां','जी','ठीक','सेव','ஆம்','சரி','ಹೌದು','ಸರಿ','അതെ','ശരി','হ্যাঁ','হ্যা','ঠিক','હા','ਹਾਂ','ਠੀਕ','ହଁ','جی','ہاں'];
const NO = ['no','nope','cancel','stop','wrong','kaadu','కాదు','వద్దు','రద్దు','नहीं','नही','रद्द','கூடாது','இல்லை','வேண்டாம்','ಇಲ್ಲ','ಬೇಡ','അല്ല','വേണ്ട','না','বাতিল','ના','નહીં','ਨਹੀਂ','ନା','نہیں'];
let lang = localStorage.getItem('lang') || 'te', tab = 'home', pending = null, rec = null, txCache = [], user = null;
const L = () => LANGS.find(l => l[0] === lang);
const inr = n => '₹' + Math.round(n).toLocaleString('en-IN');
const MON = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
const fmt = d => { const [, m, dd] = d.split('-'); return +dd + ' ' + MON[m - 1]; };
const isOut = t => ['expense', 'purchase'].includes(t);
async function api(p, method = 'GET', body) {
  const r = await fetch('/api' + p, {method, headers: {'Content-Type': 'application/json'}, body: body ? JSON.stringify(body) : undefined});
  if (r.status === 401 && !p.startsWith('/auth')) { showLogin(); return {ok: false, d: {}}; }
  return {ok: r.ok, d: await r.json()};
}

/* ---------- sign in ---------- */
let registering = false;
function showLogin() { closeSheet(); user = null; $('#app').hidden = true; $('#login').hidden = false; $('#phone').focus(); }
function setMode(reg) {
  registering = reg; $('#regFields').hidden = !reg; $('#err').textContent = '';
  $('#formTitle').textContent = reg ? 'Create your account' : 'Sign in';
  $('#formSub').textContent = reg ? 'Each shop gets its own private ledger.' : 'Open your shop’s khata.';
  $('#go').textContent = reg ? 'Create account' : 'Sign in';
  $('#swText').textContent = reg ? 'Already have an account?' : 'New shopkeeper?';
  $('#swLink').textContent = reg ? 'Sign in' : 'Create an account';
}
async function auth(body) {
  const path = registering && !body.demo ? '/auth/register' : '/auth/login';
  const {ok, d} = await api(path, 'POST', body);
  if (!ok) return $('#err').textContent = d.error || 'Something went wrong. Try again.';
  enter(d.user);
}
$('#swLink').onclick = e => { e.preventDefault(); setMode(!registering); };
$('#loginForm').onsubmit = e => { e.preventDefault();
  auth({phone: $('#phone').value.trim(), pin: $('#pin').value, name: $('#rName').value, shop: $('#rShop').value}); };
$('#demo').onclick = () => { setMode(false); auth({phone: '9999900000', pin: '1234', demo: true}); };
$('#logout').onclick = async () => { await api('/auth/logout', 'POST'); $('#pin').value = ''; setMode(false); showLogin(); };

function enter(u) {
  user = u; $('#login').hidden = true; $('#app').hidden = false;
  $('#uName').textContent = u.name; $('#uShop').textContent = u.shop; $('#shopTop').textContent = u.shop;
  $('#sidenav').innerHTML = NAV.map(([k, n]) => `<button data-t="${k}" class="${k === tab ? 'on' : ''}">${ICONS[k]}${n}</button>`).join('');
  $('#botnav').innerHTML = NAV.map(([k, n]) => `<button data-t="${k}" class="${k === tab ? 'on' : ''}">${ICONS[k]}<span>${n.split(' ')[0]}</span></button>`).join('');
  $('#logout').innerHTML = ICONS.out + 'Sign out'; $('#micTop').innerHTML = ICONS.mic + 'Speak';
  $('#mic').innerHTML = ICONS.mic; $('#again').innerHTML = ICONS.mic;
  $('#lang').innerHTML = LANGS.map(l => `<option value="${l[0]}">${l[2]}</option>`).join(''); $('#lang').value = lang;
  render();
}

/* ---------- voice: speech-to-text and text-to-speech (browser engines) ---------- */
function speak(text, cb) {
  if (!('speechSynthesis' in window)) return cb && cb();
  speechSynthesis.cancel();
  const u = new SpeechSynthesisUtterance(text), code = L()[1];
  u.lang = code;
  const vs = speechSynthesis.getVoices();
  const v = vs.find(v => v.lang.replace('_', '-') === code) || vs.find(v => v.lang.startsWith(lang));
  if (v) u.voice = v;
  u.onend = u.onerror = () => cb && cb();
  speechSynthesis.speak(u);
}
const setStatus = t => $('#status').textContent = t;
const sheetOpen = () => $('#sheet').classList.contains('open');
function say(t, relisten) { setStatus(t); speak(t, () => { if (relisten && sheetOpen()) listen(); }); }
function listen() {
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SR) return setStatus('Voice input needs Chrome, Edge or Safari. You can type below instead.');
  try { rec && rec.abort(); } catch {}
  speechSynthesis.cancel();
  rec = new SR(); rec.lang = L()[1]; rec.interimResults = true;
  let txt = '', conf = 1;
  rec.onstart = () => { $('#sheet').classList.add('live'); setStatus('Listening…'); $('#transcript').textContent = ''; };
  rec.onresult = e => { txt = ''; for (const r of e.results) { txt += r[0].transcript; conf = r[0].confidence || 1; } $('#transcript').textContent = txt; };
  rec.onerror = e => { $('#sheet').classList.remove('live');
    setStatus(['not-allowed', 'service-not-allowed'].includes(e.error) ? 'The microphone is blocked. Allow it in the browser, or type below.' : 'I could not hear you clearly. Press the mic again or type below.'); };
  rec.onend = () => { $('#sheet').classList.remove('live'); if (txt.trim()) handle(txt.trim(), conf); };
  rec.start();
}
function openSheet(auto = true) {
  $('#sheet').classList.add('open'); $('#result').innerHTML = ''; $('#transcript').textContent = '';
  setStatus('Tap the mic and speak'); pending = null; if (auto) listen();
}
function closeSheet() { try { rec && rec.abort(); } catch {} if ('speechSynthesis' in window) speechSynthesis.cancel(); $('#sheet').classList.remove('open', 'live'); pending = null; }
function yesno(t) {
  const w = t.toLowerCase().replace(/[.,!?।]/g, ' ').split(/\s+/).filter(Boolean);
  if (w.length > 4) return null;
  if (w.some(x => NO.includes(x))) return 'no';
  if (w.some(x => YES.includes(x))) return 'yes';
  return null;
}

/* ---------- conversation ---------- */
async function handle(text, conf) {
  setStatus('Working on it…');
  if (pending) {
    const y = yesno(text);
    if (y === 'no') return cancel();
    if (y === 'yes' && !pending.need) return save();
    if (pending.need) {
      const {d} = await api('/check', 'POST', {items: pending.items, lang, say: text});
      if (d.changed) { pending.items = d.items; pending.need = d.need; renderPending(); return say(d.speak, true); }
    }
  }
  const {ok, d} = await api('/parse', 'POST', {text, lang, conf}); if (!ok) return;
  if (d.kind === 'tx') { pending = {items: d.items, need: d.need}; renderPending(); say(d.speak, true); }
  else if (d.kind === 'unclear') say(d.speak, true);        // ask again instead of guessing
  else { pending = null; $('#result').innerHTML = `<div class="ans">${esc(d.speak)}</div>`; say(d.speak, false); }
}
function renderPending() {
  const p = pending;
  $('#result').innerHTML = p.items.map((it, i) => {
    const cr = ['credit', 'payment'].includes(it.type);
    return `<div class="edit ${p.need && p.need.idx === i ? 'need' : ''}" data-i="${i}">
      <div class="chips">${TYPES.map(t => `<button class="chip ${it.type === t ? 'on' : ''}" data-f="type" data-v="${t}">${t}</button>`).join('')}</div>
      <div class="grid"><input data-f="item" placeholder="Item" value="${esc(it.item)}">
      <input data-f="amount" type="number" inputmode="decimal" placeholder="Amount ₹" value="${it.amount || ''}">
      ${cr ? `<input class="full" data-f="customer" placeholder="Customer name" value="${esc(it.customer || '')}">` : ''}</div></div>`;
  }).join('') + `<div class="btns"><button class="btn ok" id="saveBtn">${p.editId ? 'Update entry' : 'Save'}</button><button class="btn no" id="cancelBtn">Cancel</button></div>`;
}
async function sync() {
  const {d} = await api('/check', 'POST', {items: pending.items, lang});
  pending.items = d.items; pending.need = d.need; renderPending();
}
$('#result').addEventListener('click', e => {
  const b = e.target.closest('button'); if (!b || !pending) return;
  if (b.id === 'saveBtn') return save();
  if (b.id === 'cancelBtn') return cancel();
  if (b.dataset.f === 'type') { pending.items[b.closest('.edit').dataset.i].type = b.dataset.v; sync(); }
});
$('#result').addEventListener('change', e => {
  const f = e.target.dataset.f; if (!f || !pending) return;
  pending.items[e.target.closest('.edit').dataset.i][f] = f === 'amount' ? parseFloat(e.target.value) || null : e.target.value;
  sync();
});
async function save() {
  if (!pending) return;
  const r = pending.editId ? await api('/transactions/' + pending.editId, 'PUT', {...pending.items[0], lang})
                           : await api('/transactions', 'POST', {items: pending.items, lang});
  if (!r.ok) { pending.need = r.d.need; renderPending(); return say(r.d.speak || 'Please check the entry.', true); }
  pending = null; $('#result').innerHTML = `<div class="ans ok">${esc(r.d.speak)}</div>`;
  say(r.d.speak, false); render();
}
async function cancel() {
  pending = null; $('#result').innerHTML = '';
  const {d} = await api(`/phrase?k=cancelled&lang=${lang}`); say(d.speak, false);
}
$('#typed').addEventListener('keydown', e => e.key === 'Enter' && $('#send').click());
$('#send').onclick = () => { const t = $('#typed').value.trim(); if (t) { $('#typed').value = ''; $('#transcript').textContent = t; handle(t, null); } };
$('#again').onclick = listen; $('#close').onclick = closeSheet;
$('#mic').onclick = $('#micTop').onclick = () => openSheet(true);
$('#lang').onchange = e => { lang = e.target.value; localStorage.setItem('lang', lang); if (tab === 'home') render(); };

/* ---------- screens ---------- */
const txRow = (t, actions) => `<div class="tx"><span class="d">${fmt(t.date)}</span>
  <div class="m"><b>${esc(t.item)}${t.customer ? ' — ' + esc(t.customer) : ''}</b><small>${t.type}</small></div>
  <span class="amt ${isOut(t.type) ? 'red' : 'grn'}">${isOut(t.type) ? '−' : '+'}${inr(t.amount)}</span>
  ${actions ? `<span class="act"><button data-edit="${t.id}" aria-label="Edit entry">${ICONS.edit}</button><button data-del="${t.id}" aria-label="Delete entry">${ICONS.del}</button></span>` : '<span></span>'}</div>`;
const screens = {
  async home() {
    const {d} = await api('/dashboard'); if (!d.today) return;
    const t = d.today, diff = t.profit - d.yesterday.profit;
    const greet = {te: 'నమస్తే', hi: 'नमस्ते'}[lang] || 'Namaste';
    const long = new Date().toLocaleDateString('en-IN', {weekday: 'long', day: 'numeric', month: 'long'});
    $('#view').innerHTML = `<div class="hello"><h2>${greet}, ${esc(user.name.split(' ')[0])}</h2><p>${long}</p></div>
    <div class="dash">
      <div class="micCard c5"><button class="bigmic" id="bigmic" aria-label="Start speaking">${ICONS.mic}</button>
        <div><h3>Speak to your khata</h3><p>“Today I sold rice for 2000 rupees”</p><p>“Ravi took groceries worth 500 on credit”</p><p>“How much did I earn today?”</p></div></div>
      <div class="kpis c7">
        <div class="kpi"><small>Sales today</small><b class="grn">${inr(t.sales)}</b></div>
        <div class="kpi"><small>Expenses today</small><b class="red">${inr(t.expenses)}</b></div>
        <div class="kpi profit"><small>Estimated profit</small><b>${inr(t.profit)}</b><small>${diff >= 0 ? 'Up' : 'Down'} ${inr(Math.abs(diff))} from yesterday</small></div>
        <div class="kpi"><small>Pending from customers</small><b>${inr(d.credit)}</b></div></div>
      <section class="c7"><h3>Recent entries</h3><div class="ledger">${d.recent.map(x => txRow(x)).join('') || '<p class="empty">Nothing recorded yet. Press Speak and say what you sold.</p>'}</div></section>
      <section class="c5"><h3>Who owes you</h3><div class="panel2">${d.debtors.map(c => `<div class="line"><span>${esc(c.name)}</span><b class="num red">${inr(c.balance)}</b></div>`).join('') || '<p class="empty">No pending payments.</p>'}</div>
        ${d.low.length ? `<div class="alert"><b>Running low:</b> ${d.low.map(p => esc(p.name) + ' (' + p.qty + ' ' + esc(p.unit) + ')').join(', ')}</div>` : ''}</section>
    </div>`;
    $('#bigmic').onclick = () => openSheet(true);
  },
  async history() {
    const {d} = await api('/transactions?limit=100'); txCache = d;
    $('#view').innerHTML = `<h2 style="margin-bottom:1rem">All entries</h2><div class="ledger">${d.map(x => txRow(x, true)).join('') || '<p class="empty">Nothing recorded yet. Press Speak and say what you sold.</p>'}</div>`;
  },
  async credit() {
    const {d} = await api('/customers');
    $('#view').innerHTML = `<h2 style="margin-bottom:1rem">Customer credit</h2><div class="cards3">` + d.map(c => `<div class="cust" data-c="${c.id}">
      <div class="between line" style="border:0;padding:0"><b>${esc(c.name)}</b></div><div class="mut">${esc(c.phone || '')}</div>
      <div class="num ${c.balance > 0 ? 'red' : 'grn'}">${inr(c.balance)}</div><div class="mut">${c.balance > 0 ? 'Still to pay. Click to open.' : 'All settled.'}</div><div class="hist"></div></div>`).join('') + `</div>`;
  },
  async stock() {
    const {d} = await api('/inventory');
    $('#view').innerHTML = `<h2 style="margin-bottom:1rem">Stock</h2><div class="twocol"><div class="panel2">` +
      (d.map(p => `<div class="stk"><div><b>${esc(p.name)}</b>${p.qty <= p.low_threshold ? '<span class="badge">LOW</span>' : ''}<div class="mut">Alert below ${p.low_threshold} ${esc(p.unit)}</div></div>
      <div class="stepper"><button data-p="${p.id}" data-d="-1" aria-label="Reduce">−</button><b>${p.qty} ${esc(p.unit)}</b><button data-p="${p.id}" data-d="1" aria-label="Add one">+</button></div></div>`).join('') || '<p class="empty">No products yet.</p>') +
      `</div><div class="panel2" style="padding:1rem 1.2rem"><h3>Add a product</h3><label>Name<input id="pn"></label>
       <div class="row2"><label style="flex:1">Quantity<input id="pq" type="number"></label><label style="flex:1">Unit<input id="pu" value="kg"></label></div>
       <label>Warn me when stock is below<input id="pl" type="number" value="5"></label><button class="btn ok" id="addp">Add product</button></div></div>`;
  },
  async reports(days = 7) {
    const {d} = await api('/reports?days=' + days); if (!d.series) return;
    const max = Math.max(1, ...d.series.map(x => Math.max(x.sales, x.expenses)));
    $('#view').innerHTML = `<div class="between line" style="border:0"><h2>Business report</h2><select id="days" style="width:auto"><option value="7">Last 7 days</option><option value="30">Last 30 days</option></select></div>
      <div class="kpis" style="grid-template-columns:repeat(3,1fr);margin-bottom:1.2rem"><div class="kpi"><small>Sales</small><b class="grn">${inr(d.totals.sales)}</b></div>
      <div class="kpi"><small>Expenses</small><b class="red">${inr(d.totals.expenses)}</b></div><div class="kpi profit"><small>Estimated profit</small><b>${inr(d.totals.profit)}</b></div></div>
      <div class="twocol"><div class="panel2" style="padding:1rem 1.2rem"><h3>Daily sales (blue) and expenses (yellow)</h3>
      <div class="bars">${d.series.map(x => `<div title="${fmt(x.date)}: sales ${inr(x.sales)}, expenses ${inr(x.expenses)}"><i class="s" style="height:${x.sales / max * 100}%"></i><i class="e" style="height:${x.expenses / max * 100}%"></i></div>`).join('')}</div>
      <div class="lbl">${d.series.map(x => `<span>${x.date.slice(8)}</span>`).join('')}</div></div>
      <div><div class="panel2" style="margin-bottom:1rem"><h3 style="padding-top:.6rem">Best sellers</h3>${d.top_sales.map(x => `<div class="line"><span>${esc(x.item)}</span><b class="num">${inr(x.amount)}</b></div>`).join('') || '<p class="empty">No sales yet.</p>'}</div>
      <div class="panel2"><h3 style="padding-top:.6rem">Biggest expenses</h3>${d.top_expenses.map(x => `<div class="line"><span>${esc(x.item)}</span><b class="num">${inr(x.amount)}</b></div>`).join('') || '<p class="empty">No expenses yet.</p>'}</div></div></div>`;
    $('#days').value = days; $('#days').onchange = e => screens.reports(+e.target.value);
  }
};
const render = () => screens[tab]();
function goto(t) { tab = t; document.querySelectorAll('#sidenav button,#botnav button').forEach(x => x.classList.toggle('on', x.dataset.t === t)); render(); }
$('#sidenav').onclick = $('#botnav').onclick = e => { const b = e.target.closest('button'); if (b) goto(b.dataset.t); };
$('#view').addEventListener('click', async e => {
  const b = e.target.closest('button'), c = e.target.closest('[data-c]');
  if (b && b.dataset.del) { if (confirm('Delete this entry? Your totals will change.')) { await api('/transactions/' + b.dataset.del, 'DELETE'); render(); } return; }
  if (b && b.dataset.edit) { const t = txCache.find(x => x.id == b.dataset.edit); openSheet(false);
    pending = {items: [{...t}], need: null, editId: t.id}; setStatus('Change what is wrong, then update'); return renderPending(); }
  if (b && b.dataset.p) { await api('/inventory/' + b.dataset.p, 'PUT', {delta: +b.dataset.d}); return render(); }
  if (b && b.id === 'addp') { await api('/inventory', 'POST', {name: $('#pn').value, qty: $('#pq').value, unit: $('#pu').value, low_threshold: $('#pl').value}); return render(); }
  if (b && b.dataset.pay) { const a = +$('#pay' + b.dataset.pay).value; if (a > 0) { await api(`/customers/${b.dataset.pay}/payment`, 'POST', {amount: a}); render(); } return; }
  if (e.target.closest('.hist') && !b) return;
  if (c) { const h = c.querySelector('.hist'); if (h.innerHTML) return h.innerHTML = '';
    const {d} = await api('/customers/' + c.dataset.c);
    h.innerHTML = `<div class="row2"><input id="pay${c.dataset.c}" type="number" placeholder="Amount received ₹"><button class="btn ok" data-pay="${c.dataset.c}">Received</button></div>` + d.map(x => txRow({...x, customer: ''})).join(''); }
});
if ('speechSynthesis' in window) speechSynthesis.getVoices();
(async () => { const r = await fetch('/api/auth/me'); const d = await r.json(); setMode(false); d.user ? enter(d.user) : showLogin(); })();
