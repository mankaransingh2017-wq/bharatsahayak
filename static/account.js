/* Single-screen Login/Register + Phone OTP entry gate, tabs, "My schemes" and "What's new".
   Strictly Google platforms: Google Firebase Phone Auth (reCAPTCHA + SMS) when configured,
   or our Cloud Run FastAPI backend OTP + signed HttpOnly session cookie fallback.
   The chat still works without this file: index.html only calls window.Account if it exists. */
window.Account = (() => {
  const TEXT = {
    en: {
      ask:'Ask', mine:'My schemes', news:"What's new", login:'Log in', register:'Register', demoIn:'Account', account:'Account',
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
      loginHead:'Sign in with your phone', registerHead:'Create your citizen profile',
      tagline:'Find the government schemes you qualify for', guest:'Continue as guest',
      fullName:'Full name', fullNamePh:'e.g. Lakshmi Devi', badName:'Please enter your full name (at least 2 characters).',
      prefLang:'Preferred language', stateLabel:'State', stateOther:'Other state / UT',
      phone:'Mobile number', send:'Send OTP', resend:'Resend OTP', resendIn:'Resend in',
      code:'6-digit OTP', verify:'Verify & continue',
      otpIntro:'We will verify your phone number with a one-time 6-digit code.',
      smsNote:'Google Firebase sends an SMS code with reCAPTCHA protection. Operator SMS charges may apply.',
      devCode:'Dev OTP code:', devHint:'Shown only in local dev mode (ENV=dev).',
      sent:'Enter the 6-digit OTP sent to', badPhone:'Enter a valid 10-digit Indian mobile number.',
      badCode:'That OTP is not right. Please check and try again.', tooMany:'Too many tries. Please wait before trying again.',
      smsFail:'Could not send the OTP right now. Please try again in a moment.',
      bring:'Also add the checks already on this device',
      signedInAs:'Signed in', logout:'Log out',
      saveFail:'Could not save to your account. Your last changes are only on this device.',
      removeFail:'Your data could not be deleted. Please try again.',
      relogin:'Your saved checks were deleted. To remove your phone number too, log out, log in again and tap Delete.'
    },
    te: {
      ask:'అడగండి', mine:'నా పథకాలు', news:'కొత్తవి', login:'లాగిన్', register:'నమోదు', demoIn:'ఖాతా', account:'ఖాతా',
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
      loginHead:'ఫోన్ నంబర్‌తో లాగిన్', registerHead:'కొత్త ఖాతా నమోదు',
      tagline:'మీకు అర్హత ఉన్న ప్రభుత్వ పథకాలు తెలుసుకోండి', guest:'అతిథిగా కొనసాగండి',
      fullName:'పూర్తి పేరు', fullNamePh:'ఉదా. లక్ష్మీ దేవి', badName:'దయచేసి మీ పూర్తి పేరు రాయండి (కనీసం 2 అక్షరాలు).',
      prefLang:'మీ భాష', stateLabel:'రాష్ట్రం', stateOther:'ఇతర రాష్ట్రం / కేంద్రపాలిత ప్రాంతం',
      phone:'మొబైల్ నంబర్', send:'OTP పంపండి', resend:'OTP మళ్ళీ పంపండి', resendIn:'మళ్ళీ పంపడానికి',
      code:'6 అంకెల OTP', verify:'నిర్ధారించి కొనసాగండి',
      otpIntro:'6 అంకెల వన్-టైమ్ కోడ్‌తో మీ ఫోన్ నంబర్‌ను నిర్ధారిస్తాం.',
      smsNote:'Google Firebase reCAPTCHA రక్షణతో SMS కోడ్ పంపుతుంది. SMS ఛార్జీలు ఉండవచ్చు.',
      devCode:'డెవ్ OTP కోడ్:', devHint:'స్థానిక డెవ్ మోడ్‌లో మాత్రమే కనిపిస్తుంది (ENV=dev).',
      sent:'6 అంకెల OTP పంపిన నంబర్:', badPhone:'సరైన 10 అంకెల భారతీయ మొబైల్ నంబర్ ఇవ్వండి.',
      badCode:'ఆ OTP సరిగా లేదు. మళ్ళీ చూసి ప్రయత్నించండి.', tooMany:'చాలాసార్లు ప్రయత్నించారు. కాసేపు ఆగి ప్రయత్నించండి.',
      smsFail:'ఇప్పుడు OTP పంపలేకపోయాం. కొద్దిసేపటి తర్వాత ప్రయత్నించండి.',
      bring:'ఈ ఫోన్‌లో ఉన్న పాత ఫలితాలను కూడా చేర్చండి',
      signedInAs:'లాగిన్ అయ్యారు', logout:'లాగౌట్',
      saveFail:'ఖాతాలో భద్రపరచలేకపోయాం. చివరి మార్పులు ఈ ఫోన్‌లో మాత్రమే ఉన్నాయి.',
      removeFail:'తొలగించలేకపోయాం. మళ్ళీ ప్రయత్నించండి.',
      relogin:'మీ ఫలితాలు తొలగించాం. ఫోన్ నంబర్ కూడా తొలగించడానికి లాగౌట్ చేసి, మళ్ళీ లాగిన్ అయి తొలగించండి.'
    },
    hi: {
      ask:'पूछें', mine:'मेरी योजनाएँ', news:'नया क्या है', login:'लॉग इन', register:'रजिस्टर', demoIn:'खाता', account:'खाता',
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
      loginHead:'फ़ोन नंबर से लॉग इन', registerHead:'नया नागरिक खाता बनाएँ',
      tagline:'जानें कि आप किन सरकारी योजनाओं के पात्र हैं', guest:'मेहमान के रूप में जारी रखें',
      fullName:'पूरा नाम', fullNamePh:'उदा. लक्ष्मी देवी', badName:'कृपया अपना पूरा नाम लिखें (कम से कम 2 अक्षर)।',
      prefLang:'पसंदीदा भाषा', stateLabel:'राज्य', stateOther:'अन्य राज्य / केंद्र शासित प्रदेश',
      phone:'मोबाइल नंबर', send:'OTP भेजें', resend:'OTP फिर भेजें', resendIn:'फिर भेजें',
      code:'6 अंकों का OTP', verify:'पुष्टि करें और आगे बढ़ें',
      otpIntro:'हम 6 अंकों के वन-टाइम कोड से आपका फ़ोन नंबर सत्यापित करेंगे।',
      smsNote:'Google Firebase reCAPTCHA सुरक्षा के साथ SMS कोड भेजता है। SMS शुल्क लग सकता है।',
      devCode:'देव OTP कोड:', devHint:'केवल लोकल देव मोड (ENV=dev) में दिखता है।',
      sent:'6 अंकों का OTP इस नंबर पर भेजा गया:', badPhone:'सही 10 अंकों का भारतीय मोबाइल नंबर लिखें।',
      badCode:'यह OTP सही नहीं है। कृपया जाँच कर फिर कोशिश करें।', tooMany:'बहुत बार कोशिश हुई। थोड़ी देर बाद कोशिश करें।',
      smsFail:'अभी OTP नहीं भेजा जा सका। कृपया थोड़ी देर बाद कोशिश करें।',
      bring:'इस फ़ोन की पुरानी जाँचें भी जोड़ें',
      signedInAs:'लॉग इन हैं', logout:'लॉग आउट',
      saveFail:'खाते में सहेजा नहीं जा सका। आख़िरी बदलाव सिर्फ़ इस फ़ोन पर हैं।',
      removeFail:'डेटा हटाया नहीं जा सका। फिर कोशिश करें।',
      relogin:'आपकी जाँचें हटा दी गईं। फ़ोन नंबर भी हटाने के लिए लॉग आउट करें, फिर लॉग इन करके हटाएँ।'
    },
  };

  const STATES = [
    ['telangana', {en:'Telangana', te:'తెలంగాణ', hi:'तेलंगाना'}],
    ['andhra_pradesh', {en:'Andhra Pradesh', te:'ఆంధ్రప్రదేశ్', hi:'आंध्र प्रदेश'}],
    ['maharashtra', {en:'Maharashtra', te:'మహారాష్ట్ర', hi:'महाराष्ट्र'}],
    ['other', null],
  ];

  const SDK = 'https://www.gstatic.com/firebasejs/13.5.1/';
  const GUEST = 'bs:guest', PASS = 'bs:pass', NOTE = 'bs:note', MAX = 30;
  const $ = id => document.getElementById(id);

  let cfg = {features:[], login:'off'}, news = null, view = 'ask';
  let picked = 'en', lang = 'en';
  let offered = [['en', 'English'], ['te', 'తెలుగు'], ['hi', 'हिन्दी']];
  let user = null;       // {uid, name, phone_hint, language, state, mode:'otp'|'firebase', phone?}
  let auth = null, fb = null, pending = null, note = '', armed = false;
  let authTab = 'login'; // 'login' | 'register'
  let typedPhone = '', typedName = '', typedState = 'telangana';
  let cooldownUntil = 0, cooldownTimer = null;
  let passed = false;

  const T = k => (TEXT[lang] || TEXT.en)[k] ?? TEXT.en[k] ?? k;
  const has = f => cfg.features.includes(f);
  function mk(tag, cls, text) { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }
  function btn(text, fn, cls) { const b = mk('button', cls, text); b.type = 'button'; b.onclick = fn; return b; }
  function out(href, text) { const a = mk('a', null, text); if (/^https:\/\//.test(href || '')) { a.href = href; a.target = '_blank'; a.rel = 'noopener'; } return a; }
  const day = iso => new Date(iso.length === 10 ? iso + 'T12:00:00+05:30' : iso)
    .toLocaleDateString(lang + '-IN', {day:'numeric', month:'long', year:'numeric', timeZone:'Asia/Kolkata'});

  // ---- Saved record: {checks:[{id, at, state, situation, sample, schemes, documents}], have:[document names]} ----
  const readKey = k => { try { return JSON.parse(localStorage.getItem(k)); } catch (e) { return null; } };
  const writeKey = (k, v) => { try { v == null ? localStorage.removeItem(k) : localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} };
  const blank = () => ({checks:[], have:[]});
  const valid = r => r && Array.isArray(r.checks) && Array.isArray(r.have) ? r : blank();
  const session = (k, v) => { try { if (v === undefined) return sessionStorage.getItem(k); v == null ? sessionStorage.removeItem(k) : sessionStorage.setItem(k, v); } catch (e) { return null; } };
  const myKey = () => user && user.uid ? 'bs:u:' + user.uid : GUEST;
  let mine = valid(readKey(GUEST));
  const merge = (a, b) => ({
    checks: [...new Map([...b.checks, ...a.checks].map(c => [c.id, c])).values()].sort((x, y) => y.at.localeCompare(x.at)).slice(0, MAX),
    have: [...new Set([...a.have, ...b.have])]});

  async function api(method, body) {
    const token = await auth.currentUser.getIdToken();
    const r = await fetch('/api/account/data', {
      method,
      headers: {Authorization: 'Bearer ' + token, 'Content-Type': 'application/json'},
      body: body && JSON.stringify(body),
    });
    if (!r.ok) throw new Error('account ' + r.status);
    return r.status === 204 ? null : r.json();
  }

  let saving = Promise.resolve();
  function save() {
    writeKey(myKey(), mine);
    if (!(user && user.mode === 'firebase' && auth && auth.currentUser)) return;
    const uid = user.uid;
    saving = saving.then(async () => {
      if (!user || user.uid !== uid) return;
      try {
        if (!user.synced) { mine = merge(mine, valid(await api('GET'))); writeKey(myKey(), mine); user.synced = true; }
        await api('PUT', mine);
        if (note === T('saveFail')) note = '';
      } catch (e) { note = T('saveFail'); }
      if (view === 'mine') draw();
    });
  }

  // ---- Auth gate ----
  const gated = () => 'gate' in document.body.dataset;
  function stopTimer() { if (cooldownTimer) { clearInterval(cooldownTimer); cooldownTimer = null; } }
  function lock() {
    stopTimer();
    passed = false; session(PASS, null);
    document.body.dataset.gate = 'login'; view = 'login'; document.body.dataset.view = view;
    draw(); window.scrollTo(0, 0);
  }
  function unlock() {
    stopTimer();
    delete document.body.dataset.gate;
    show('ask');
  }
  function leave(message) {
    stopTimer();
    session(PASS, null); session(NOTE, message || null);
    history.replaceState(null, '', location.pathname + location.search);
    location.reload();
  }
  function enterSample() { passed = true; if (gated()) unlock(); }

  // ---- Views ----
  function show(v) { view = v; note = ''; armed = false; document.body.dataset.view = v; draw(); window.scrollTo(0, 0); }
  const matchedIds = () => new Set(mine.checks.filter(c => !c.sample).flatMap(c => c.schemes.map(s => s.id)));
  const seen = () => new Set(readKey('bs:seen') || []);
  function draw() {
    drawTabs(); drawFlash();
    if (view === 'mine') drawMine();
    else if (view === 'news') drawNews();
    else if (view === 'login') drawLogin();
  }

  function langBar() {
    const bar = mk('div', 'langs');
    for (const [code, name] of offered) {
      const b = btn(name, () => {
        writeKey('bs:lang', code);
        setLang(code);
        document.dispatchEvent(new CustomEvent('bs:lang', {detail: code}));
      });
      b.lang = code;
      b.setAttribute('aria-pressed', String(picked === code));
      bar.append(b);
    }
    return bar;
  }
  function page(id, title) { const v = $(id); v.lang = lang; v.replaceChildren(langBar(), mk('h2', null, title)); return v; }

  function drawTabs() {
    const nav = $('tabs'); nav.lang = lang; nav.replaceChildren();
    const tab = (v, text, cls) => {
      const b = btn(text, () => show(v), cls);
      if (view === v) b.setAttribute('aria-current', 'page');
      nav.append(b); return b;
    };
    tab('ask', T('ask'));
    if (has('history')) tab('mine', T('mine'));
    if (has('news')) {
      const b = tab('news', T('news')), s = seen(), n = news ? news.items.filter(i => !s.has(i.id)).length : 0;
      if (n) b.append(mk('span', 'count', n));
    }
    if (cfg.login !== 'off') {
      if (user) {
        const who = user.name ? user.name.split(' ')[0] : T('account');
        tab('login', who, 'login');
        const outBtn = btn(T('logout'), logout, 'logout-btn');
        outBtn.id = 'logout-top';
        nav.append(outBtn);
      } else {
        const b = tab('login', T('login'), 'login');
        b.onclick = lock;
      }
    }
    nav.hidden = !(has('history') || has('news') || cfg.login !== 'off');
  }

  function drawFlash() {
    $('newsflash')?.remove();
    if (!news || !news.items.length) return;
    const ids = matchedIds(), item = news.items.find(i => i.scheme_ids.some(x => ids.has(x))) || news.items[0];
    const b = btn('', () => show('news')); b.id = 'newsflash'; b.lang = lang;
    b.append(mk('span', 'tag ' + item.type, T(item.type === 'changed' ? 'changedTag' : item.type)), item.title[lang] || item.title.en);
    $('hero').prepend(b);
  }

  function drawMine() {
    const v = page('view-mine', T('mine'));
    v.append(mk('p', 'quiet', user && user.mode === 'firebase' ? T('onAccount') : T('onDevice')));
    const err = mk('p', 'error', note); err.setAttribute('role', 'status'); if (note) v.append(err);
    v.append(mk('h3', null, T('past')));
    if (!mine.checks.length) v.append(mk('p', null, T('mineEmpty')), btn(T('askNow'), () => show('ask'), 'main'));
    for (const c of mine.checks) {
      const box = mk('div', 'entry'), where = c.state && cfg.states[c.state] ? ' · ' + cfg.states[c.state][lang] : '';
      box.append(mk('h4', null, T(c.situation || 'check') + where));
      const when = mk('div', 'quiet', `${T('checkedOn')} ${day(c.at)}`);
      if (c.sample) when.prepend(mk('span', 'tag', T('sample')));
      box.append(when);
      const ul = mk('ul');
      for (const s of c.schemes) {
        const info = cfg.schemes[s.id]; if (!info) continue;
        const li = mk('li');
        li.append(mk('span', 'tag ' + s.label, (cfg.labels[s.label] || {})[lang] || s.label), info.url ? out(info.url, info.name) : info.name);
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
    if (mine.checks.length || mine.have.length || (user && user.mode === 'firebase')) {
      const row = mk('div', 'buttons');
      row.append(btn(armed ? T('removeSure') : T('remove'), () => { if (!armed) { armed = true; draw(); } else removeAll(); }, 'danger'));
      v.append(row);
    }
  }

  async function removeAll() {
    armed = false;
    let message = T('removed');
    if (user && user.mode === 'firebase' && auth && auth.currentUser) {
      await saving;
      try { await api('DELETE'); } catch (e) { note = T('removeFail'); draw(); return; }
      writeKey(myKey(), null);
      try { await fb.deleteUser(auth.currentUser); await fetch('/api/auth/logout', {method:'POST'}); leave(message); return; }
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

  // ---- Single-screen Login / Register + Phone OTP Gate ----
  function startCooldown(seconds, targetBtn) {
    stopTimer();
    cooldownUntil = Date.now() + seconds * 1000;
    const tick = () => {
      const left = Math.max(0, Math.ceil((cooldownUntil - Date.now()) / 1000));
      if (!targetBtn || !targetBtn.isConnected) { stopTimer(); return; }
      if (left > 0) {
        targetBtn.disabled = true;
        targetBtn.textContent = `${T('resendIn')} ${left}s`;
      } else {
        targetBtn.disabled = false;
        targetBtn.textContent = T('resend');
        stopTimer();
      }
    };
    tick();
    cooldownTimer = setInterval(tick, 500);
  }

  async function requestOtp(phone, goBtn) {
    if (cfg.login === 'sms') {
      await loadFirebase();
      const check = new fb.RecaptchaVerifier(auth, goBtn, {size: 'invisible'});
      try {
        const sent = await fb.signInWithPhoneNumber(auth, '+91' + phone, check);
        return {phone, mode: authTab, sent, meta: authTab === 'register' ? {full_name: typedName.trim(), language: picked, state: typedState} : {}};
      } finally { check.clear(); }
    }
    const body = authTab === 'register'
      ? {phone, mode: 'register', full_name: typedName.trim(), language: picked, state: typedState}
      : {phone, mode: 'login'};
    const r = await fetch('/api/auth/send-otp', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify(body),
    });
    const j = await r.json().catch(() => ({}));
    if (!r.ok) {
      const err = new Error(j.detail || T('smsFail'));
      err.status = r.status;
      throw err;
    }
    return {phone, mode: authTab, devOtp: j.dev_otp || null, cooldown: j.cooldown || 30};
  }

  function applySessionUser(u, bringGuest) {
    user = u;
    mine = valid(readKey(myKey()));
    if (bringGuest) {
      const g = valid(readKey(GUEST));
      mine = merge(mine, g);
      writeKey(GUEST, null);
      save();
    }
    if (u.language && u.language !== picked) {
      writeKey('bs:lang', u.language);
      useLang(u.language);
      document.dispatchEvent(new CustomEvent('bs:lang', {detail: u.language}));
    }
  }

  function drawLogin() {
    stopTimer();
    const section = $('view-login'), v = mk('div', 'login-card');
    const isFirebase = cfg.login === 'sms';
    section.lang = lang;
    section.replaceChildren(v);

    if (gated()) {
      const brand = mk('p', 'brand', 'BharatSahayak');
      brand.setAttribute('translate', 'no');
      v.append(brand, mk('p', 'tagline', T('tagline')));
    }
    if (cfg.login === 'off') return;
    v.append(langBar());

    // Already signed in: show account summary + logout
    if (user) {
      v.append(mk(gated() ? 'h1' : 'h2', null, T('account')));
      const summary = mk('div', 'entry');
      const title = user.name ? `${user.name} (+91 ••••••${user.phone_hint || ''})` : `${T('signedInAs')} (+91 ••••••${user.phone_hint || ''})`;
      summary.append(mk('h4', null, title));
      if (user.state && cfg.states?.[user.state]) {
        summary.append(mk('p', 'quiet', `${T('stateLabel')}: ${cfg.states[user.state][lang] || cfg.states[user.state].en}`));
      }
      v.append(summary);
      const row = mk('div', 'buttons');
      if (has('history')) row.append(btn(T('mine'), () => show('mine'), 'main'));
      row.append(btn(T('logout'), logout, 'danger'));
      v.append(row);
      return;
    }

    // Two-tab segmented switcher: Login | Register
    const tablist = mk('div', 'auth-tabs');
    tablist.setAttribute('role', 'tablist');
    for (const key of ['login', 'register']) {
      const tb = btn(T(key), () => {
        if (authTab === key) return;
        authTab = key;
        pending = null;
        draw();
      }, 'auth-tab');
      tb.setAttribute('role', 'tab');
      tb.setAttribute('aria-selected', String(authTab === key));
      tablist.append(tb);
    }
    v.append(tablist);

    v.append(mk(gated() ? 'h1' : 'h2', null, authTab === 'register' ? T('registerHead') : T('loginHead')));
    if (note) { const m = mk('p', 'quiet', note); m.setAttribute('role', 'status'); v.append(m); }
    v.append(mk('p', 'quiet', isFirebase ? T('smsNote') : T('otpIntro')));

    const err = mk('p', 'error'); err.setAttribute('role', 'alert');
    const form = mk('form');

    if (!pending) {
      let nameInput = null;
      if (authTab === 'register') {
        const nl = mk('label', 'field', T('fullName'));
        nameInput = mk('input');
        nameInput.type = 'text'; nameInput.id = 'auth-name'; nameInput.name = 'full_name';
        nameInput.autocomplete = 'name'; nameInput.maxLength = 80;
        nameInput.placeholder = T('fullNamePh');
        nameInput.value = typedName;
        nameInput.oninput = () => { typedName = nameInput.value; };
        nl.htmlFor = 'auth-name';
        form.append(nl, nameInput);
      }

      const pl = mk('label', 'field', T('phone')), prow = mk('div', 'phone'), pi = mk('input');
      pi.type = 'tel'; pi.id = 'phone'; pi.name = 'phone'; pi.inputMode = 'numeric';
      pi.autocomplete = 'tel-national'; pi.maxLength = 16; pi.placeholder = '98765 43210';
      pl.htmlFor = 'phone';
      pi.value = typedPhone;
      pi.oninput = () => { typedPhone = pi.value; };
      prow.append(mk('span', 'cc', '+91'), pi);
      form.append(pl, prow);

      if (authTab === 'register') {
        const grid = mk('div', 'auth-field-grid');
        // Preferred language selector (synced with page language)
        const lw = mk('div'), ll = mk('label', 'field', T('prefLang')), ls = mk('select');
        ls.id = 'auth-lang'; ls.name = 'language'; ll.htmlFor = 'auth-lang';
        for (const [code, label] of offered) ls.append(new Option(label, code, false, code === picked));
        ls.onchange = () => {
          writeKey('bs:lang', ls.value);
          setLang(ls.value);
          document.dispatchEvent(new CustomEvent('bs:lang', {detail: ls.value}));
        };
        lw.append(ll, ls);

        // State selector
        const sw = mk('div'), sl = mk('label', 'field', T('stateLabel')), ss = mk('select');
        ss.id = 'auth-state'; ss.name = 'state'; sl.htmlFor = 'auth-state';
        for (const [val, names] of STATES) {
          const label = names ? (names[lang] || names.en) : T('stateOther');
          ss.append(new Option(label, val, false, val === typedState));
        }
        ss.onchange = () => { typedState = ss.value; };
        sw.append(sl, ss);

        grid.append(lw, sw);
        form.append(grid);
      }

      const go = mk('button', 'main', T('send')); go.type = 'submit';
      const brow = mk('div', 'buttons'); brow.append(go);
      form.append(brow, err);

      form.onsubmit = async ev => {
        ev.preventDefault();
        if (authTab === 'register') {
          const nm = (nameInput?.value || '').trim().replace(/\s+/g, ' ');
          if (nm.length < 2) { err.textContent = T('badName'); nameInput?.focus(); return; }
          typedName = nm;
        }
        const n = pi.value.replace(/\D/g, '').replace(/^(?:91|0)(?=\d{10}$)/, '');
        if (!/^[6-9]\d{9}$/.test(n)) { err.textContent = T('badPhone'); pi.focus(); return; }
        go.disabled = true; err.textContent = '';
        try {
          pending = await requestOtp(n, go);
          draw();
          $('code')?.focus();
        } catch (e) {
          console.warn('login', e.code || e);
          if (e.status === 429 || e.code === 'auth/too-many-requests') err.textContent = e.message || T('tooMany');
          else err.textContent = e.message && !e.code ? e.message : T('smsFail');
          go.disabled = false;
        }
      };
    } else {
      // Step 2: 6-digit OTP entry
      form.append(mk('p', 'otp-sent', `${T('sent')} +91 ${pending.phone}`));
      if (pending.devOtp) {
        const d = mk('div', 'demo');
        d.append(T('devCode') + ' ', mk('span', 'code', pending.devOtp), mk('div', 'quiet', T('devHint')));
        form.append(d);
      }
      const cl = mk('label', 'field', T('code')), ci = mk('input');
      ci.type = 'text'; ci.id = 'code'; ci.name = 'otp'; ci.inputMode = 'numeric';
      ci.autocomplete = 'one-time-code'; ci.maxLength = 6; ci.placeholder = '••••••';
      cl.htmlFor = 'code';
      form.append(cl, ci);

      const guest = valid(readKey(GUEST)); let bring = null;
      if (guest.checks.length || guest.have.length) {
        const l = mk('label', 'check'); bring = mk('input'); bring.type = 'checkbox';
        l.append(bring, T('bring')); form.append(l);
      }

      const go = mk('button', 'main', T('verify')); go.type = 'submit';
      const backBtn = btn('←', () => { pending = null; draw(); });
      backBtn.setAttribute('aria-label', T('phone'));
      const resendBtn = btn(T('resend'), async () => {
        err.textContent = '';
        resendBtn.disabled = true;
        try {
          pending = await requestOtp(pending.phone, resendBtn);
          draw();
          $('code')?.focus();
        } catch (e) {
          err.textContent = e.message || T('smsFail');
          resendBtn.disabled = false;
        }
      }, 'otp-resend');
      const brow = mk('div', 'buttons'); brow.append(go, backBtn);
      form.append(brow, resendBtn, err);
      startCooldown(pending.cooldown || 30, resendBtn);

      form.onsubmit = async ev => {
        ev.preventDefault();
        const code = ci.value.trim();
        if (!/^\d{6}$/.test(code)) { err.textContent = T('badCode'); ci.focus(); return; }
        go.disabled = true; err.textContent = '';
        try {
          if (isFirebase && pending.sent) {
            const cred = await pending.sent.confirm(code);
            await enterFirebase(cred.user, pending.meta || {}, !!(bring && bring.checked));
          } else {
            const r = await fetch('/api/auth/verify-otp', {
              method: 'POST',
              headers: {'Content-Type': 'application/json'},
              body: JSON.stringify({phone: pending.phone, code}),
            });
            const j = await r.json().catch(() => ({}));
            if (!r.ok) {
              const e = new Error(j.detail || T('badCode'));
              e.status = r.status;
              throw e;
            }
            applySessionUser(j.user, !!(bring && bring.checked));
          }
          pending = null; typedPhone = ''; typedName = ''; passed = false; session(PASS, null);
          unlock();
        } catch (e) {
          console.warn('verify', e.code || e);
          if (e.status === 429 || e.code === 'auth/too-many-requests') err.textContent = e.message || T('tooMany');
          else if (e.code?.startsWith('auth/invalid') || e.code === 'auth/missing-code') err.textContent = T('badCode');
          else err.textContent = e.message || T('badCode');
          go.disabled = false;
        }
      };
    }

    v.append(form);
    if (cfg.guest) {
      v.append(btn(T('guest'), () => {
        user = null; mine = valid(readKey(GUEST)); passed = true; session(PASS, 'guest'); unlock();
      }, 'guest'));
    }
  }

  async function loadFirebase() {
    if (auth) return;
    const [app, mod] = await Promise.all([import(SDK + 'firebase-app.js'), import(SDK + 'firebase-auth.js')]);
    const {emulator, ...options} = cfg.firebase;
    auth = mod.getAuth(app.initializeApp(options));
    auth.languageCode = picked;
    fb = mod;
    if (emulator) mod.connectAuthEmulator(auth, emulator, {disableWarnings: true});
  }

  async function enterFirebase(u, meta, bringGuest) {
    const idToken = await u.getIdToken();
    const r = await fetch('/api/auth/firebase', {
      method: 'POST',
      headers: {Authorization: 'Bearer ' + idToken, 'Content-Type': 'application/json'},
      body: JSON.stringify({
        full_name: meta.full_name || null,
        phone: u.phoneNumber || null,
        language: meta.language || null,
        state: meta.state || null,
      }),
    });
    const j = r.ok ? await r.json() : {user: {uid: u.uid, phone_hint: (u.phoneNumber || '').slice(-4), mode: 'firebase'}};
    applySessionUser(j.user, false);
    try { mine = valid(await api('GET')); user.synced = true; } catch (e) { note = T('saveFail'); }
    if (bringGuest) { mine = merge(mine, valid(readKey(GUEST))); writeKey(GUEST, null); }
    writeKey(myKey(), mine);
    if (bringGuest) save();
  }

  async function logout() {
    await saving;
    try { await fetch('/api/auth/logout', {method: 'POST'}); } catch (e) {}
    if (user && user.mode === 'firebase' && auth && fb) {
      try { await fb.signOut(auth); } catch (e) {}
    }
    user = null;
    pending = null;
    leave();
  }

  // ---- What index.html calls ----
  function useLang(code) { picked = code; lang = TEXT[code] ? code : 'en'; }
  function setLang(code) { if (!/^[a-z]{2,3}$/.test(code || '')) return; useLang(code); draw(); }
  function documentsHave() { return has('history') ? mine.have : undefined; }
  function onCheck(check, sessionId, sample) {
    if (!has('history') || !check || !sessionId) return;
    const {documents_have: have, ...rest} = check;
    mine = merge({checks: [{...rest, id: sessionId, at: new Date().toISOString(), sample: !!sample}], have: sample ? [] : have}, mine);
    save(); draw();
  }

  async function start() {
    try {
      const [cfgRes, sessRes] = await Promise.all([
        fetch('/api/account/config'),
        fetch('/api/auth/session').catch(() => null),
      ]);
      if (!cfgRes.ok) throw 0;
      cfg = await cfgRes.json();
      if (sessRes && sessRes.ok) {
        const s = await sessRes.json();
        if (s.authenticated && s.user) user = s.user;
      }
    } catch (e) {
      delete document.body.dataset.gate;
      show('ask');
      return;
    }

    const saved = readKey('bs:lang');
    if (typeof saved === 'string') useLang(saved);
    else if (user && user.language) useLang(user.language);

    fetch('/api/languages').then(r => r.ok ? r.json() : null).then(j => {
      if (!j) return;
      offered = j.languages.map(l => [l.code, l.native]);
      if (!offered.some(([code]) => code === picked)) useLang('en');
      draw();
    }).catch(() => {});

    if (user) {
      mine = valid(readKey(myKey()));
    } else if (cfg.guest && session(PASS)) {
      passed = true;
    }

    note = session(NOTE) || ''; session(NOTE, null);

    if (cfg.login === 'off' || user || passed) {
      if (gated()) unlock(); else draw();
      // If signed in via Firebase cookie, silently hydrate Firebase SDK in background for Firestore sync
      if (user && user.mode === 'firebase' && cfg.firebase) {
        loadFirebase().then(() => auth.authStateReady()).then(async () => {
          if (auth.currentUser) {
            try { mine = merge(mine, valid(await api('GET'))); user.synced = true; writeKey(myKey(), mine); } catch (e) {}
          }
        }).catch(() => {});
      }
    } else {
      const kept = note; lock(); note = kept; draw();
    }

    if (has('news')) fetch('/api/news').then(r => r.ok ? r.json() : null).then(n => { news = n; draw(); }).catch(() => {});
  }

  view = gated() ? 'login' : 'ask';
  document.body.dataset.view = view;
  setTimeout(start);
  return {setLang, documentsHave, onCheck, show, enterSample};
})();
