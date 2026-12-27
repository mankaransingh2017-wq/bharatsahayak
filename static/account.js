/* The login screen people see first, the tabs, "My schemes" (past checks and document ticks) and "What's new".
   While <body> has data-gate, only the login screen shows. The server sets it, so the page never flashes first.
   The chat works without this file: index.html only calls window.Account if it exists. */
window.Account = (() => {
  const TEXT = {
    en: {ask:'Ask', mine:'My schemes', news:"What's new", login:'Log in', demoIn:'Demo login', account:'Account',
      mineEmpty:'No checks yet. Ask about your situation, and the schemes you qualify for will be listed here.', askNow:'Ask now',
      onDevice:'Kept only in this browser on this device. We save scheme names, dates and your ticks, not your words, income or ID numbers.',
      onAccount:'Saved to your account. We save scheme names, dates and your ticks, not your words, income or ID numbers.',
      past:'Schemes you qualified for', checkedOn:'Checked on', sample:'Sample story', changed:'Status has changed since. Check again.', confirm:'Rules can change. Ask again before you apply.',
      docs:'Your documents', docsHelp:'Tick what you already have. We remember the tick, never the document. New checks will use your ticks.',
      docsEmpty:'After your first check, the documents you need will be listed here.',
      digi:'Open DigiLocker to get your official documents', remove:'Delete my data', removeSure:'Tap again to delete everything', removed:'Your data was deleted.',
      business:'Business', farmer:'Farming', student:'Studies', women_welfare:'Family and welfare', check:'Scheme check',
      newsLead:'Picked from official government pages. Last checked on', matched:'You matched this scheme', who:'Who it is for:', source:'Official source', lastDate:'Last date', allIndia:'All India',
      new:'New', update:'Update', deadline:'Last date', ended:'Ended', changedTag:'Changed', newsDown:'News could not be loaded. Please try again later.',
      loginHead:'Log in with your phone', tagline:'Find the government schemes you qualify for', guest:'Continue as guest',
      loginWhy:'Logging in lets you see your past checks on another phone.', phone:'Mobile number', send:'Send code', code:'6-digit code', verify:'Log in',
      demoTitle:'Demo: no SMS is sent and your number is not checked.', demoNote:'Your number stays on this page and is not sent anywhere. Your checks stay in this browser.', demoCode:'Demo code:',
      smsNote:'We will send a code by SMS. Google Firebase sends it and stores your number to run the login. Your operator may charge for SMS.',
      sent:'Code sent to', badPhone:'Enter a 10-digit Indian mobile number.', badCode:'That code is not right. Please check it.', tooMany:'Too many tries. Please wait and try again.', smsFail:'The code could not be sent. Please try again later.',
      bring:'Also add the checks already on this device', inDemo:'You are using the demo login', notVerified:'This is a demo. The number was not verified.', inSms:'You are logged in as', logout:'Log out',
      saveFail:'Could not save to your account. Your last changes are only on this device.', removeFail:'Your data could not be deleted. Please try again.', relogin:'Your saved checks were deleted. To remove your phone number too, log out, log in again and tap Delete.'},
    te: {ask:'అడగండి', mine:'నా పథకాలు', news:'కొత్తవి', login:'లాగిన్', demoIn:'డెమో లాగిన్', account:'ఖాతా',
      mineEmpty:'ఇంకా ఏమీ లేవు. మీ పరిస్థితి చెప్పండి, మీకు అర్హత ఉన్న పథకాలు ఇక్కడ కనిపిస్తాయి.', askNow:'ఇప్పుడే అడగండి',
      onDevice:'ఈ ఫోన్‌లోని ఈ బ్రౌజర్‌లో మాత్రమే ఉంటాయి. పథకాల పేర్లు, తేదీలు, మీ టిక్‌లు మాత్రమే దాస్తాం. మీ మాటలు, ఆదాయం, ID నంబర్లు దాచం.',
      onAccount:'మీ ఖాతాలో భద్రపరిచాం. పథకాల పేర్లు, తేదీలు, మీ టిక్‌లు మాత్రమే దాస్తాం. మీ మాటలు, ఆదాయం, ID నంబర్లు దాచం.',
      past:'మీకు అర్హత ఉన్న పథకాలు', checkedOn:'చూసిన తేదీ', sample:'నమూనా కథ', changed:'తర్వాత స్థితి మారింది. మళ్ళీ చూడండి.', confirm:'నియమాలు మారవచ్చు. దరఖాస్తుకు ముందు మళ్ళీ అడగండి.',
      docs:'మీ పత్రాలు', docsHelp:'మీ దగ్గర ఉన్నవి టిక్ చేయండి. టిక్ మాత్రమే గుర్తుంచుకుంటాం, పత్రం కాదు. కొత్తగా అడిగినప్పుడు వీటిని వాడతాం.',
      docsEmpty:'మొదటిసారి అడిగాక, కావలసిన పత్రాలు ఇక్కడ కనిపిస్తాయి.',
      digi:'అధికారిక పత్రాల కోసం DigiLocker తెరవండి', remove:'నా సమాచారం తొలగించండి', removeSure:'అన్నీ తొలగించడానికి మళ్ళీ నొక్కండి', removed:'మీ సమాచారం తొలగించాం.',
      business:'వ్యాపారం', farmer:'వ్యవసాయం', student:'చదువు', women_welfare:'కుటుంబం, సంక్షేమం', check:'పథకాల తనిఖీ',
      newsLead:'అధికారిక ప్రభుత్వ పేజీల నుంచి ఎంచుకున్నవి. చివరిగా చూసిన తేదీ', matched:'మీకు సరిపోయిన పథకం', who:'ఎవరికి:', source:'అధికారిక ఆధారం', lastDate:'చివరి తేదీ', allIndia:'దేశమంతా',
      new:'కొత్త', update:'అప్‌డేట్', deadline:'చివరి తేదీ', ended:'ముగిసింది', changedTag:'మార్పు', newsDown:'వార్తలు తెరుచుకోలేదు. తర్వాత ప్రయత్నించండి.',
      loginHead:'ఫోన్ నంబర్‌తో లాగిన్', tagline:'మీకు అర్హత ఉన్న ప్రభుత్వ పథకాలు తెలుసుకోండి', guest:'అతిథిగా కొనసాగండి',
      loginWhy:'లాగిన్ అయితే మీ పాత ఫలితాలు మరో ఫోన్‌లో కూడా కనిపిస్తాయి.', phone:'మొబైల్ నంబర్', send:'కోడ్ పంపండి', code:'6 అంకెల కోడ్', verify:'లాగిన్',
      demoTitle:'డెమో: SMS పంపడం లేదు, మీ నంబర్‌ను సరిచూడడం లేదు.', demoNote:'మీ నంబర్ ఈ పేజీలోనే ఉంటుంది, ఎక్కడికీ పంపము. మీ ఫలితాలు ఈ బ్రౌజర్‌లోనే ఉంటాయి.', demoCode:'డెమో కోడ్:',
      smsNote:'SMS ద్వారా కోడ్ పంపుతాం. Google Firebase దీన్ని పంపి, లాగిన్ కోసం మీ నంబర్‌ను భద్రపరుస్తుంది. SMS ఛార్జీలు ఉండవచ్చు.',
      sent:'కోడ్ పంపిన నంబర్', badPhone:'10 అంకెల భారతీయ మొబైల్ నంబర్ ఇవ్వండి.', badCode:'కోడ్ సరిగా లేదు. మళ్ళీ చూడండి.', tooMany:'చాలాసార్లు ప్రయత్నించారు. కాసేపు ఆగి ప్రయత్నించండి.', smsFail:'కోడ్ పంపలేకపోయాం. తర్వాత ప్రయత్నించండి.',
      bring:'ఈ ఫోన్‌లో ఉన్న పాత ఫలితాలను కూడా చేర్చండి', inDemo:'మీరు డెమో లాగిన్ వాడుతున్నారు', notVerified:'ఇది డెమో. నంబర్‌ను సరిచూడలేదు.', inSms:'మీరు లాగిన్ అయిన నంబర్', logout:'లాగౌట్',
      saveFail:'ఖాతాలో భద్రపరచలేకపోయాం. చివరి మార్పులు ఈ ఫోన్‌లో మాత్రమే ఉన్నాయి.', removeFail:'తొలగించలేకపోయాం. మళ్ళీ ప్రయత్నించండి.', relogin:'మీ ఫలితాలు తొలగించాం. ఫోన్ నంబర్ కూడా తొలగించడానికి లాగౌట్ చేసి, మళ్ళీ లాగిన్ అయి తొలగించండి.'},
    hi: {ask:'पूछें', mine:'मेरी योजनाएँ', news:'नया क्या है', login:'लॉग इन', demoIn:'डेमो लॉग इन', account:'खाता',
      mineEmpty:'अभी कुछ नहीं है। अपनी स्थिति बताएँ, आप जिन योजनाओं के पात्र हैं वे यहाँ दिखेंगी।', askNow:'अभी पूछें',
      onDevice:'यह सिर्फ़ इस फ़ोन के इस ब्राउज़र में रहता है। हम योजनाओं के नाम, तारीखें और आपके टिक रखते हैं, आपकी बातें, आय या ID नंबर नहीं।',
      onAccount:'आपके खाते में सहेजा गया। हम योजनाओं के नाम, तारीखें और आपके टिक रखते हैं, आपकी बातें, आय या ID नंबर नहीं।',
      past:'जिन योजनाओं के आप पात्र थे', checkedOn:'जाँच की तारीख', sample:'नमूना कहानी', changed:'इसके बाद स्थिति बदली है। फिर से जाँचें।', confirm:'नियम बदल सकते हैं। आवेदन से पहले फिर पूछें।',
      docs:'आपके दस्तावेज़', docsHelp:'जो आपके पास हैं उन पर टिक करें। हम सिर्फ़ टिक याद रखते हैं, दस्तावेज़ नहीं। नई जाँच में ये टिक काम आएँगे।',
      docsEmpty:'पहली जाँच के बाद ज़रूरी दस्तावेज़ यहाँ दिखेंगे।',
      digi:'आधिकारिक दस्तावेज़ों के लिए DigiLocker खोलें', remove:'मेरा डेटा हटाएँ', removeSure:'सब हटाने के लिए फिर दबाएँ', removed:'आपका डेटा हटा दिया गया।',
      business:'व्यवसाय', farmer:'खेती', student:'पढ़ाई', women_welfare:'परिवार और कल्याण', check:'योजना जाँच',
      newsLead:'आधिकारिक सरकारी पेजों से चुना गया। आख़िरी जाँच', matched:'आप इस योजना के पात्र थे', who:'किसके लिए:', source:'आधिकारिक स्रोत', lastDate:'आख़िरी तारीख', allIndia:'पूरा भारत',
      new:'नई', update:'अपडेट', deadline:'आख़िरी तारीख', ended:'समाप्त', changedTag:'बदलाव', newsDown:'समाचार नहीं खुले। बाद में कोशिश करें।',
      loginHead:'फ़ोन नंबर से लॉग इन', tagline:'जानें कि आप किन सरकारी योजनाओं के पात्र हैं', guest:'मेहमान के रूप में जारी रखें',
      loginWhy:'लॉग इन करने पर पुरानी जाँचें दूसरे फ़ोन पर भी दिखेंगी।', phone:'मोबाइल नंबर', send:'कोड भेजें', code:'6 अंकों का कोड', verify:'लॉग इन',
      demoTitle:'डेमो: कोई SMS नहीं भेजा जाता और आपका नंबर जाँचा नहीं जाता।', demoNote:'आपका नंबर इसी पेज पर रहता है, कहीं नहीं भेजा जाता। आपकी जाँचें इसी ब्राउज़र में रहती हैं।', demoCode:'डेमो कोड:',
      smsNote:'हम SMS से कोड भेजेंगे। Google Firebase इसे भेजता है और लॉग इन के लिए आपका नंबर रखता है। SMS का शुल्क लग सकता है।',
      sent:'कोड इस नंबर पर भेजा:', badPhone:'10 अंकों का भारतीय मोबाइल नंबर लिखें।', badCode:'कोड सही नहीं है। फिर देखें।', tooMany:'बहुत बार कोशिश हुई। थोड़ी देर बाद कोशिश करें।', smsFail:'कोड नहीं भेजा जा सका। बाद में कोशिश करें।',
      bring:'इस फ़ोन की पुरानी जाँचें भी जोड़ें', inDemo:'आप डेमो लॉग इन इस्तेमाल कर रहे हैं', notVerified:'यह डेमो है। नंबर की पुष्टि नहीं हुई।', inSms:'आप इस नंबर से लॉग इन हैं:', logout:'लॉग आउट',
      saveFail:'खाते में सहेजा नहीं जा सका। आख़िरी बदलाव सिर्फ़ इस फ़ोन पर हैं।', removeFail:'डेटा हटाया नहीं जा सका। फिर कोशिश करें।', relogin:'आपकी जाँचें हटा दी गईं। फ़ोन नंबर भी हटाने के लिए लॉग आउट करें, फिर लॉग इन करके हटाएँ।'},
  };
  const SDK = 'https://www.gstatic.com/firebasejs/13.5.1/';
  const GUEST = 'bs:guest', PASS = 'bs:pass', NOTE = 'bs:note', MAX = 30;
  const $ = id => document.getElementById(id);
  let cfg = {features:[], login:'off'}, news = null, view = 'ask';
  let picked = 'en', lang = 'en';  // the page's language, and the one these screens have text for (else English)
  let offered = [['te', 'తెలుగు'], ['hi', 'हिंदी'], ['en', 'English']];
  let user = null;          // null, {demo:true, hint} or {uid, phone} for a real SMS login
  let auth = null, fb = null, pending = null, note = '', armed = false, typed = '';
  let passed = false;       // looking around without a login: as a guest, or through a sample-story link

  const T = k => (TEXT[lang] || TEXT.en)[k] ?? TEXT.en[k] ?? k;
  const has = f => cfg.features.includes(f);
  function mk(tag, cls, text) { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }
  function btn(text, fn, cls) { const b = mk('button', cls, text); b.type = 'button'; b.onclick = fn; return b; }
  function out(href, text) { const a = mk('a', null, text); if (/^https:\/\//.test(href || '')) { a.href = href; a.target = '_blank'; a.rel = 'noopener'; } return a; }
  const day = iso => new Date(iso.length === 10 ? iso + 'T12:00:00+05:30' : iso)
    .toLocaleDateString(lang + '-IN', {day:'numeric', month:'long', year:'numeric', timeZone:'Asia/Kolkata'});

  // ---- Saved record: {checks:[{id, at, state, situation, sample, schemes, documents}], have:[document names]} ----
  const readKey = k => { try { return JSON.parse(localStorage.getItem(k)); } catch (e) { return null; } };
  const writeKey = (k, v) => { try { v == null ? localStorage.removeItem(k) : localStorage.setItem(k, JSON.stringify(v)); } catch (e) { /* private mode: nothing is kept */ } };
  const blank = () => ({checks:[], have:[]});
  const valid = r => r && Array.isArray(r.checks) && Array.isArray(r.have) ? r : blank();
  const session = (k, v) => { try { if (v === undefined) return sessionStorage.getItem(k); v == null ? sessionStorage.removeItem(k) : sessionStorage.setItem(k, v); } catch (e) { return null; } };
  const myKey = () => user && user.uid ? 'bs:u:' + user.uid : user && user.key ? 'bs:d:' + user.key : GUEST;
  // Demo logins on one device keep separate lists. This short code can't be turned back into the number.
  const shortCode = n => { let h = 7; for (const c of n) h = (h * 31 + c.charCodeAt(0)) >>> 0; return (h % 65536).toString(16); };
  let mine = valid(readKey(GUEST));
  const merge = (a, b) => ({
    checks: [...new Map([...b.checks, ...a.checks].map(c => [c.id, c])).values()].sort((x, y) => y.at.localeCompare(x.at)).slice(0, MAX),
    have: [...new Set([...a.have, ...b.have])]});

  async function api(method, body) {
    const token = await auth.currentUser.getIdToken();
    const r = await fetch('/api/account/data', {method, headers:{Authorization:'Bearer ' + token, 'Content-Type':'application/json'}, body: body && JSON.stringify(body)});
    if (!r.ok) throw new Error('account ' + r.status);
    return r.status === 204 ? null : r.json();
  }
  let saving = Promise.resolve();
  function save() {
    writeKey(myKey(), mine);
    if (!(user && user.uid)) return;
    const uid = user.uid;
    saving = saving.then(async () => {  // one at a time, so an older save never lands on top of a newer one
      if (!user || user.uid !== uid) return;
      try {
        if (!user.synced) { mine = merge(mine, valid(await api('GET'))); writeKey(myKey(), mine); user.synced = true; }  // the account could not be read at login
        await api('PUT', mine); if (note === T('saveFail')) note = ''; } catch (e) { note = T('saveFail'); }
      if (view === 'mine') draw();
    });
  }

  // ---- Login first ----
  const gated = () => 'gate' in document.body.dataset;
  function lock() { passed = false; session(PASS, null); document.body.dataset.gate = 'login'; view = 'login'; document.body.dataset.view = view; draw(); window.scrollTo(0, 0); }
  function unlock() { delete document.body.dataset.gate; show('ask'); }
  function leave(message) {  // a fresh page, so the next person never sees this person's chat
    session(PASS, null); session(NOTE, message || null);
    history.replaceState(null, '', location.pathname + location.search); location.reload();
  }
  function enterSample() { passed = true; if (gated()) unlock(); }  // a #try= link opens its story straight away

  // ---- Views ----
  function show(v) { view = v; note = ''; armed = false; document.body.dataset.view = v; draw(); window.scrollTo(0, 0); }
  const matchedIds = () => new Set(mine.checks.filter(c => !c.sample).flatMap(c => c.schemes.map(s => s.id)));
  const seen = () => new Set(readKey('bs:seen') || []);
  function draw() {
    drawTabs(); drawFlash();
    if (view === 'mine') drawMine(); else if (view === 'news') drawNews(); else if (view === 'login') drawLogin();
  }
  function langBar() {
    const bar = mk('div', 'langs');
    for (const [code, name] of offered) {
      const b = btn(name, () => { writeKey('bs:lang', code); setLang(code); document.dispatchEvent(new CustomEvent('bs:lang', {detail:code})); }); b.lang = code; b.setAttribute('aria-pressed', String(picked === code)); bar.append(b);
    }
    return bar;
  }
  function page(id, title) { const v = $(id); v.lang = lang; v.replaceChildren(langBar(), mk('h2', null, title)); return v; }

  function drawTabs() {
    const nav = $('tabs'); nav.lang = lang; nav.replaceChildren();
    const tab = (v, text, cls) => { const b = btn(text, () => show(v), cls); if (view === v) b.setAttribute('aria-current', 'page'); nav.append(b); return b; };
    tab('ask', T('ask'));
    if (has('history')) tab('mine', T('mine'));
    if (has('news')) {
      const b = tab('news', T('news')), s = seen(), n = news ? news.items.filter(i => !s.has(i.id)).length : 0;
      if (n) b.append(mk('span', 'count', n));
    }
    if (cfg.login !== 'off') {
      const b = tab('login', user ? (user.demo ? T('demoIn') : T('account')) : T('login'), 'login');
      if (!user) b.onclick = lock;
    }
    nav.hidden = !(has('history') || has('news') || cfg.login !== 'off');
  }

  function drawFlash() {  // one line on the opening screen: news about a scheme they matched, else the first item
    $('newsflash')?.remove();
    if (!news || !news.items.length) return;
    const ids = matchedIds(), item = news.items.find(i => i.scheme_ids.some(x => ids.has(x))) || news.items[0];
    const b = btn('', () => show('news')); b.id = 'newsflash'; b.lang = lang;
    b.append(mk('span', 'tag ' + item.type, T(item.type === 'changed' ? 'changedTag' : item.type)), item.title[lang] || item.title.en);
    $('hero').prepend(b);
  }

  function drawMine() {
    const v = page('view-mine', T('mine'));
    v.append(mk('p', 'quiet', user && user.uid ? T('onAccount') : T('onDevice')));
    const err = mk('p', 'error', note); err.setAttribute('role', 'status'); if (note) v.append(err);
    v.append(mk('h3', null, T('past')));
    if (!mine.checks.length) v.append(mk('p', null, T('mineEmpty')), btn(T('askNow'), () => show('ask'), 'main'));
    for (const c of mine.checks) {
      const box = mk('div', 'entry'), where = c.state && cfg.states[c.state] ? ' · ' + cfg.states[c.state][lang] : '';
      box.append(mk('h4', null, T(c.situation || 'check') + where));
      const when = mk('div', 'quiet', `${T('checkedOn')} ${day(c.at)}`); if (c.sample) when.prepend(mk('span', 'tag', T('sample'))); box.append(when);
      const ul = mk('ul');
      for (const s of c.schemes) {
        const info = cfg.schemes[s.id]; if (!info) continue;
        const li = mk('li'); li.append(mk('span', 'tag ' + s.label, (cfg.labels[s.label] || {})[lang] || s.label), info.url ? out(info.url, info.name) : info.name);
        if (s.label === 'Verified' && info.status !== 'active') li.append(mk('div', 'quiet', T('changed')));
        ul.append(li);
      }
      box.append(ul); v.append(box);
    }
    if (mine.checks.length) v.append(mk('p', 'quiet', T('confirm')));
    v.append(mk('h3', null, T('docs')));
    const docs = [...new Set([...mine.checks.filter(c => !c.sample).flatMap(c => c.documents), ...mine.have])];
    if (!docs.length) for (const c of mine.checks) docs.push(...c.documents.filter(d => !docs.includes(d)));
    if (docs.length) {
      v.append(mk('p', 'quiet', T('docsHelp')));
      const box = mk('div', 'ticks');
      for (const d of docs) {
        const l = mk('label'), i = mk('input'); i.type = 'checkbox'; i.checked = mine.have.includes(d);
        i.onchange = () => { mine.have = i.checked ? [...mine.have, d] : mine.have.filter(x => x !== d); save(); };
        l.append(i, (cfg.documents[d] || {})[lang] || d); box.append(l);
      }
      v.append(box);
    } else v.append(mk('p', 'quiet', T('docsEmpty')));
    const p = mk('p'); p.append(out('https://www.digilocker.gov.in/', T('digi') + ' ↗')); v.append(p);
    if (mine.checks.length || mine.have.length || (user && user.uid)) {
      const row = mk('div', 'buttons');
      row.append(btn(armed ? T('removeSure') : T('remove'), () => { if (!armed) { armed = true; draw(); } else removeAll(); }, 'danger')); v.append(row);
    }
  }

  async function removeAll() {
    armed = false;
    let message = T('removed');
    if (user && user.uid) {
      await saving;
      try { await api('DELETE'); } catch (e) { note = T('removeFail'); draw(); return; }
      writeKey(myKey(), null);
      try { await fb.deleteUser(auth.currentUser); writeKey('bs:signedin', null); leave(message); return; }  // removes the phone number too
      catch (e) { message = T('relogin'); }
      mine = blank();
    } else { writeKey(myKey(), null); mine = blank(); }
    note = message; draw();
  }

  function drawNews() {
    const v = page('view-news', T('news'));
    if (!news) { v.append(mk('p', null, T('newsDown'))); return; }
    v.append(mk('p', 'quiet', `${T('newsLead')} ${day(news.checked_on)}.`));
    const ids = matchedIds();
    for (const n of news.items) {
      const box = mk('article', 'news'), tags = mk('div');
      tags.append(mk('span', 'tag ' + n.type, T(n.type === 'changed' ? 'changedTag' : n.type)));
      if (n.scheme_ids.some(x => ids.has(x))) tags.append(mk('span', 'tag mine', T('matched')));
      const where = n.states.includes('ALL') ? T('allIndia') : n.states.map(s => cfg.states?.[s]?.[lang] || s).join(', ');
      box.append(tags, mk('h4', null, n.title[lang] || n.title.en),
        mk('div', 'quiet', `${n.deadline ? T('lastDate') + ' ' + day(n.deadline) : day(n.date)} · ${where}`),
        mk('p', null, `${T('who')} ${n.who[lang] || n.who.en}`));
      const src = mk('div'); src.append(out(n.source_url, `${T('source')}: ${n.source_name} ↗`)); box.append(src); v.append(box);
    }
    writeKey('bs:seen', news.items.map(i => i.id)); drawTabs();
  }

  // ---- Login ----
  function drawLogin() {
    const section = $('view-login'), v = mk('div', 'login-card'), demo = cfg.login === 'demo'; section.lang = lang; section.replaceChildren(v);
    if (gated()) v.append(mk('p', 'brand', 'BharatSahayak'), mk('p', 'tagline', T('tagline')));
    if (cfg.login === 'off') return;  // the settings have not arrived yet
    v.append(langBar(), mk(gated() ? 'h1' : 'h2', null, user ? T(user.demo ? 'demoIn' : 'account') : T('loginHead')));
    if (user) {
      if (user.demo) { const d = mk('div', 'demo'); d.append(mk('b', null, `${T('inDemo')} (…${user.hint})`), mk('div', null, T('notVerified'))); v.append(d); }
      else v.append(mk('p', null, `${T('inSms')} ${user.phone || ''}`));
      const row = mk('div', 'buttons'); if (has('history')) row.append(btn(T('mine'), () => show('mine'), 'main')); row.append(btn(T('logout'), logout)); v.append(row); return;
    }
    if (note) { const m = mk('p', 'quiet', note); m.setAttribute('role', 'status'); v.append(m); }
    if (demo) { const d = mk('div', 'demo'); d.append(mk('b', null, T('demoTitle')), mk('div', null, T('demoNote'))); v.append(d); }
    else v.append(mk('p', null, T('loginWhy')), mk('p', 'quiet', T('smsNote')));
    const err = mk('p', 'error'); err.setAttribute('role', 'alert');
    const form = mk('form');
    if (!pending) {
      const label = mk('label', 'field', T('phone')), row = mk('div', 'phone'), i = mk('input');
      i.type = 'tel'; i.id = 'phone'; i.inputMode = 'numeric'; i.autocomplete = 'tel-national'; i.maxLength = 16; label.htmlFor = 'phone';
      i.value = typed; i.oninput = () => { typed = i.value; };
      row.append(mk('span', null, '+91'), i); form.append(label, row);
      const go = mk('button', 'main', T('send')); go.type = 'submit'; const b = mk('div', 'buttons'); b.append(go); form.append(b, err);
      form.onsubmit = async ev => {
        ev.preventDefault(); const n = i.value.replace(/\D/g, '').replace(/^(?:91|0)(?=\d{10}$)/, '');
        if (!/^[6-9]\d{9}$/.test(n)) { err.textContent = T('badPhone'); return; }
        go.disabled = true; err.textContent = '';
        try {
          if (demo) pending = {phone:n, code:String(100000 + crypto.getRandomValues(new Uint32Array(1))[0] % 900000)};
          else {
            await loadFirebase();
            const check = new fb.RecaptchaVerifier(auth, go, {size:'invisible'});
            try { pending = {phone:n, sent:await fb.signInWithPhoneNumber(auth, '+91' + n, check)}; } finally { check.clear(); }
          }
          draw(); $('code')?.focus();
        } catch (e) { console.warn('login', e.code || e); err.textContent = T(e.code === 'auth/too-many-requests' ? 'tooMany' : 'smsFail'); go.disabled = false; }
      };
    } else {
      if (demo) { const d = mk('div', 'demo'); d.append(T('demoCode') + ' ', mk('span', 'code', pending.code)); form.append(d); }
      else form.append(mk('p', null, `${T('sent')} +91 ${pending.phone}`));
      const label = mk('label', 'field', T('code')), i = mk('input'); i.type = 'text'; i.id = 'code'; i.inputMode = 'numeric'; i.autocomplete = 'one-time-code'; i.maxLength = 6; label.htmlFor = 'code';
      form.append(label, i);
      const guest = valid(readKey(GUEST)); let bring = null;
      if (guest.checks.length || guest.have.length) {
        const l = mk('label', 'check'); bring = mk('input'); bring.type = 'checkbox'; l.append(bring, T('bring')); form.append(l);
      }
      const go = mk('button', 'main', T('verify')); go.type = 'submit'; const b = mk('div', 'buttons'); b.append(go, btn('←', () => { pending = null; draw(); })); form.append(b, err);
      b.lastChild.setAttribute('aria-label', T('phone'));
      form.onsubmit = async ev => {
        ev.preventDefault(); const code = i.value.trim(); go.disabled = true; err.textContent = '';
        try {
          if (demo) {
            if (code !== pending.code) throw {code:'auth/invalid-verification-code'};
            user = {demo:true, hint:pending.phone.slice(-2), key:shortCode(pending.phone)}; writeKey('bs:demo', user);
            mine = valid(readKey(myKey()));
            if (bring && bring.checked) { mine = merge(mine, guest); writeKey(GUEST, null); save(); }
          } else { const u = (await pending.sent.confirm(code)).user; await enter(u, bring && bring.checked); }
          pending = null; typed = ''; passed = false; session(PASS, null); unlock();
        } catch (e) { console.warn('login', e.code || e); err.textContent = T(e.code === 'auth/too-many-requests' ? 'tooMany' : e.code?.startsWith('auth/invalid') || e.code === 'auth/missing-code' ? 'badCode' : 'smsFail'); go.disabled = false; }
      };
    }
    v.append(form);
    if (cfg.guest) v.append(btn(T('guest'), () => { user = null; mine = valid(readKey(GUEST)); passed = true; session(PASS, 'guest'); unlock(); }, 'guest'));
  }

  async function loadFirebase() {
    if (auth) return;
    const base = SDK;
    const [app, mod] = await Promise.all([import(base + 'firebase-app.js'), import(base + 'firebase-auth.js')]);
    const {emulator, ...options} = cfg.firebase;
    auth = mod.getAuth(app.initializeApp(options)); auth.languageCode = picked; fb = mod;
    if (emulator) mod.connectAuthEmulator(auth, emulator, {disableWarnings:true});  // local tests only
  }
  async function enter(u, bringGuest) {  // after a real SMS login, or when a signed-in person comes back
    user = {uid:u.uid, phone:u.phoneNumber}; writeKey('bs:signedin', 1);
    mine = valid(readKey(myKey()));
    try { mine = valid(await api('GET')); user.synced = true; } catch (e) { note = T('saveFail'); }
    if (bringGuest) { mine = merge(mine, valid(readKey(GUEST))); writeKey(GUEST, null); }
    writeKey(myKey(), mine);
    if (bringGuest) save();
  }
  async function logout() {
    if (user && user.uid) { await saving; writeKey(myKey(), null); try { await fb.signOut(auth); } catch (e) { /* already out */ } writeKey('bs:signedin', null); }
    writeKey('bs:demo', null); leave();
  }

  // ---- What index.html calls ----
  // Shows a language. It is saved only when the person picks it, so a language guessed from a message isn't kept.
  function useLang(code) { picked = code; lang = TEXT[code] ? code : 'en'; }
  function setLang(code) { if (!/^[a-z]{2,3}$/.test(code || '')) return; useLang(code); draw(); }
  function documentsHave() { return has('history') ? mine.have : undefined; }
  function onCheck(check, sessionId, sample) {  // the same chat updates its own entry instead of adding another
    if (!has('history') || !check || !sessionId) return;
    const {documents_have:have, ...rest} = check;
    mine = merge({checks:[{...rest, id:sessionId, at:new Date().toISOString(), sample:!!sample}], have:sample ? [] : have}, mine);
    save(); draw();
  }

  async function start() {
    try { cfg = await fetch('/api/account/config').then(r => { if (!r.ok) throw 0; return r.json(); }); } catch (e) { delete document.body.dataset.gate; show('ask'); return; }
    const saved = readKey('bs:lang'); if (typeof saved === 'string') useLang(saved);
    fetch('/api/languages').then(r => r.ok ? r.json() : null).then(j => {
      if (!j) return;
      offered = j.languages.map(l => [l.code, l.native]);
      if (!offered.some(([code]) => code === picked)) useLang('en');
      draw();
    }).catch(() => {});
    if (cfg.login === 'demo') { user = readKey('bs:demo'); mine = valid(readKey(myKey())); }
    if (cfg.guest && session(PASS)) passed = true;
    note = session(NOTE) || ''; session(NOTE, null);
    const back = cfg.login === 'sms' && readKey('bs:signedin');  // logged in before: wait for Firebase, not the form
    if (cfg.login === 'off' || user || passed) { if (gated()) unlock(); else draw(); }
    else if (back) document.body.dataset.gate = 'wait';
    else { const kept = note; lock(); note = kept; draw(); }
    if (has('news')) fetch('/api/news').then(r => r.ok ? r.json() : null).then(n => { news = n; draw(); }).catch(() => {});
    if (back) {
      const slow = new Promise((_, no) => setTimeout(no, 10000, 'Firebase did not answer'));
      try {
        await Promise.race([loadFirebase().then(() => auth.authStateReady()), slow]);
        if (auth.currentUser) await enter(auth.currentUser, false); else writeKey('bs:signedin', null);
      } catch (e) { console.warn('login', e); }
      if (!user && !passed) lock(); else if (gated()) unlock(); else draw();
    }
  }
  view = gated() ? 'login' : 'ask'; document.body.dataset.view = view;
  setTimeout(start);  // after index.html's own script, so a #try= link starts first
  return {setLang, documentsHave, onCheck, show, enterSample};
})();
