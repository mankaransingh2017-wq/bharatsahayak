/* Gate-only Login (Phone + Password) & Register (Name + Phone -> OTP -> Password) flow,
   plus "My schemes" and "What's new" tabs once authenticated.
   Strictly Google platforms: Google Firebase Phone Auth (reCAPTCHA + SMS) when configured,
   or Cloud Run backend OTP + salted scrypt password hashing + signed HttpOnly session cookies.
   Zero demo/dev OTP codes are ever exposed or rendered in the client. */
window.Account = (() => {
  const TEXT = {
    en: {
      ask:'Ask', mine:'My schemes', news:"What's new", login:'Log in', register:'Register', account:'Account',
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
      loginHead:'Sign in to your account', registerHead:'Create your citizen account',
      tagline:'Find the government schemes you qualify for', guest:'Continue as guest',
      showcaseLead:'Official rules checked in code, live .gov.in source checks, document checklists, and bilingual office letters.',
      trustGov:'.gov.in verified', trustLang:'Telugu · Hindi · English', trustVoice:'Voice + Photo',
      showcaseStat:'52 Central & State Schemes · Zero PII stored',
      loginIntro:'Enter your registered mobile number and password.',
      registerIntro:'Verify your mobile number via OTP, then choose a password.',
      smsNote:'Google Firebase verifies your mobile number by SMS with reCAPTCHA protection.',
      otpSetupNote:'OTP SMS pending Firebase setup — guest mode remains available.',
      step1:'1. Details', step2:'2. OTP', step3:'3. Password',
      fullName:'Full name', fullNamePh:'e.g. Lakshmi Devi', badName:'Please enter your full name (at least 2 characters).',
      prefLang:'Preferred language', stateLabel:'State', stateOther:'Other state / UT',
      phone:'Mobile number', password:'Password', confirmPassword:'Confirm password',
      passwordHint:'At least 8 characters', passwordPh:'Enter password', newPasswordPh:'Create a password (min 8 chars)',
      confirmPasswordPh:'Re-enter password',
      badPassword:'Password must be at least 8 characters.',
      passwordMismatch:'Passwords do not match. Please check and try again.',
      signInBtn:'Log in', signingIn:'Signing in…',
      send:'Send OTP', sendingOtp:'Sending OTP…', resend:'Resend OTP', resendIn:'Resend in',
      code:'6-digit OTP', verifyOtp:'Verify OTP', verifyingOtp:'Verifying OTP…',
      otpSent:'OTP sent to', otpVerified:'Mobile number verified ✓ — set your password to finish.',
      createAccount:'Create account', creatingAccount:'Creating account…',
      badPhone:'Enter a valid 10-digit Indian mobile number.',
      badCode:'Enter the 6-digit OTP code.',
      tooMany:'Too many tries. Please wait before trying again.',
      smsFail:'Could not send the OTP right now. Please try again in a moment.',
      loginFail:'Invalid phone number or password.',
      bring:'Also add the checks already on this device',
      signedInAs:'Signed in', logout:'Log out',
      saveFail:'Could not save to your account. Your last changes are only on this device.',
      removeFail:'Your data could not be deleted. Please try again.',
      relogin:'Your saved checks were deleted. To remove your phone number too, log out, log in again and tap Delete.'
    },
    te: {
      ask:'అడగండి', mine:'నా పథకాలు', news:'కొత్తవి', login:'లాగిన్', register:'నమోదు', account:'ఖాతా',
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
      loginHead:'మీ ఖాతాలోకి లాగిన్ అవ్వండి', registerHead:'కొత్త ఖాతా నమోదు చేసుకోండి',
      tagline:'మీకు అర్హత ఉన్న ప్రభుత్వ పథకాలు తెలుసుకోండి', guest:'అతిథిగా కొనసాగండి',
      showcaseLead:'అధికారిక నియమాలు, .gov.in ఆధారాలు, పత్రాల జాబితా మరియు కార్యాలయ లేఖతో సులభంగా దరఖాస్తు చేయండి.',
      trustGov:'.gov.in ధృవీకరణ', trustLang:'తెలుగు · హిందీ · ఇంగ్లీష్', trustVoice:'వాయిస్ + ఫోటో',
      showcaseStat:'52 కేంద్ర & రాష్ట్ర పథకాలు · వ్యక్తిగత వివరాలు దాచం',
      loginIntro:'మీ నమోదైన మొబైల్ నంబర్ మరియు పాస్‌వర్డ్ ఇవ్వండి.',
      registerIntro:'ముందుగా OTP తో మొబైల్ నంబర్ ధృవీకరించి, తర్వాత పాస్‌వర్డ్ సెట్ చేయండి.',
      smsNote:'Google Firebase reCAPTCHA రక్షణతో SMS OTP ద్వారా మీ నంబర్‌ను ధృవీకరిస్తుంది.',
      otpSetupNote:'SMS OTP కోసం Firebase సెటప్ పెండింగ్‌లో ఉంది — అతిథి మోడ్ అందుబాటులో ఉంది.',
      step1:'1. వివరాలు', step2:'2. OTP', step3:'3. పాస్‌వర్డ్',
      fullName:'పూర్తి పేరు', fullNamePh:'ఉదా. లక్ష్మీ దేవి', badName:'దయచేసి మీ పూర్తి పేరు రాయండి (కనీసం 2 అక్షరాలు).',
      prefLang:'మీ భాష', stateLabel:'రాష్ట్రం', stateOther:'ఇతర రాష్ట్రం / కేంద్రపాలిత ప్రాంతం',
      phone:'మొబైల్ నంబర్', password:'పాస్‌వర్డ్', confirmPassword:'పాస్‌వర్డ్ మళ్ళీ రాయండి',
      passwordHint:'కనీసం 8 అక్షరాలు', passwordPh:'పాస్‌వర్డ్ ఇవ్వండి', newPasswordPh:'కొత్త పాస్‌వర్డ్ (కనీసం 8 అక్షరాలు)',
      confirmPasswordPh:'పాస్‌వర్డ్ మళ్ళీ ఇవ్వండి',
      badPassword:'పాస్‌వర్డ్ కనీసం 8 అక్షరాలు ఉండాలి.',
      passwordMismatch:'రెండు పాస్‌వర్డ్‌లు ఒకేలా లేవు. మళ్ళీ చూడండి.',
      signInBtn:'లాగిన్', signingIn:'లాగిన్ అవుతోంది…',
      send:'OTP పంపండి', sendingOtp:'OTP పంపుతోంది…', resend:'OTP మళ్ళీ పంపండి', resendIn:'మళ్ళీ పంపడానికి',
      code:'6 అంకెల OTP', verifyOtp:'OTP నిర్ధారించండి', verifyingOtp:'OTP సరిచూస్తోంది…',
      otpSent:'OTP పంపిన నంబర్:', otpVerified:'మొబైల్ నంబర్ ధృవీకరించబడింది ✓ — పూర్తి చేయడానికి పాస్‌వర్డ్ సెట్ చేయండి.',
      createAccount:'ఖాతా సృష్టించండి', creatingAccount:'ఖాతా సిద్ధమవుతోంది…',
      badPhone:'సరైన 10 అంకెల భారతీయ మొబైల్ నంబర్ ఇవ్వండి.',
      badCode:'6 అంకెల OTP కోడ్ ఇవ్వండి.',
      tooMany:'చాలాసార్లు ప్రయత్నించారు. కాసేపు ఆగి ప్రయత్నించండి.',
      smsFail:'ఇప్పుడు OTP పంపలేకపోయాం. కొద్దిసేపటి తర్వాత ప్రయత్నించండి.',
      loginFail:'మొబైల్ నంబర్ లేదా పాస్‌వర్డ్ తప్పుగా ఉంది.',
      bring:'ఈ ఫోన్‌లో ఉన్న పాత ఫలితాలను కూడా చేర్చండి',
      signedInAs:'లాగిన్ అయ్యారు', logout:'లాగౌట్',
      saveFail:'ఖాతాలో భద్రపరచలేకపోయాం. చివరి మార్పులు ఈ ఫోన్‌లో మాత్రమే ఉన్నాయి.',
      removeFail:'తొలగించలేకపోయాం. మళ్ళీ ప్రయత్నించండి.',
      relogin:'మీ ఫలితాలు తొలగించాం. ఫోన్ నంబర్ కూడా తొలగించడానికి లాగౌట్ చేసి, మళ్ళీ లాగిన్ అయి తొలగించండి.'
    },
    hi: {
      ask:'पूछें', mine:'मेरी योजनाएँ', news:'नया क्या है', login:'लॉग इन', register:'रजिस्टर', account:'खाता',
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
      loginHead:'अपने खाते में लॉग इन करें', registerHead:'नया नागरिक खाता बनाएँ',
      tagline:'जानें कि आप किन सरकारी योजनाओं के पात्र हैं', guest:'मेहमान के रूप में जारी रखें',
      showcaseLead:'आधिकारिक नियमों से पात्रता जाँच, .gov.in स्रोत सत्यापन, दस्तावेज़ सूची और कार्यालय के लिए पत्र — एक ही जगह।',
      trustGov:'.gov.in सत्यापित', trustLang:'तेलुगु · हिंदी · अंग्रेज़ी', trustVoice:'आवाज़ + फ़ोटो',
      showcaseStat:'52 केंद्र व राज्य योजनाएँ · कोई निजी डेटा सहेजा नहीं जाता',
      loginIntro:'अपना पंजीकृत मोबाइल नंबर और पासवर्ड डालें।',
      registerIntro:'पहले OTP से मोबाइल नंबर सत्यापित करें, फिर पासवर्ड चुनें।',
      smsNote:'Google Firebase reCAPTCHA सुरक्षा के साथ SMS OTP द्वारा आपका नंबर सत्यापित करता है।',
      otpSetupNote:'SMS OTP के लिए Firebase सेटअप लंबित है — मेहमान मोड उपलब्ध है।',
      step1:'1. विवरण', step2:'2. OTP', step3:'3. पासवर्ड',
      fullName:'पूरा नाम', fullNamePh:'उदा. लक्ष्मी देवी', badName:'कृपया अपना पूरा नाम लिखें (कम से कम 2 अक्षर)।',
      prefLang:'पसंदीदा भाषा', stateLabel:'राज्य', stateOther:'अन्य राज्य / केंद्र शासित प्रदेश',
      phone:'मोबाइल नंबर', password:'पासवर्ड', confirmPassword:'पासवर्ड की पुष्टि करें',
      passwordHint:'कम से कम 8 अक्षर', passwordPh:'पासवर्ड लिखें', newPasswordPh:'नया पासवर्ड (कम से कम 8 अक्षर)',
      confirmPasswordPh:'पासवर्ड फिर लिखें',
      badPassword:'पासवर्ड कम से कम 8 अक्षरों का होना चाहिए।',
      passwordMismatch:'दोनों पासवर्ड मेल नहीं खाते। कृपया फिर जाँचें।',
      signInBtn:'लॉग इन', signingIn:'लॉग इन हो रहा है…',
      send:'OTP भेजें', sendingOtp:'OTP भेजा जा रहा है…', resend:'OTP फिर भेजें', resendIn:'फिर भेजें',
      code:'6 अंकों का OTP', verifyOtp:'OTP सत्यापित करें', verifyingOtp:'OTP जाँचा जा रहा है…',
      otpSent:'OTP इस नंबर पर भेजा गया:', otpVerified:'मोबाइल नंबर सत्यापित ✓ — पूरा करने के लिए पासवर्ड सेट करें।',
      createAccount:'खाता बनाएँ', creatingAccount:'खाता बन रहा है…',
      badPhone:'सही 10 अंकों का भारतीय मोबाइल नंबर लिखें।',
      badCode:'6 अंकों का OTP कोड लिखें।',
      tooMany:'बहुत बार कोशिश हुई। थोड़ी देर बाद कोशिश करें।',
      smsFail:'अभी OTP नहीं भेजा जा सका। कृपया थोड़ी देर बाद कोशिश करें।',
      loginFail:'मोबाइल नंबर या पासवर्ड ग़लत है।',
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
  const GUEST = 'bs:guest', NOTE = 'bs:note', MAX = 30;
  const $ = id => document.getElementById(id);

  let cfg = {features:['history', 'news', 'login'], login: ('gate' in document.body.dataset) ? 'demo' : 'off', guest: true}, news = null, view = 'ask';
  let picked = 'en', lang = 'en';
  let offered = [['en', 'English'], ['te', 'తెలుగు'], ['hi', 'हिन्दी']];
  let user = null;       // {uid, name, phone_hint, language, state, mode}
  let auth = null, fb = null, note = '', armed = false;
  let authTab = 'login'; // 'login' | 'register'
  let regStep = 'details'; // 'details' | 'otp' | 'password'
  let regState = null;   // {phone, full_name, language, state, sent?, verification_token?, firebase_token?, cooldown?}
  let typedPhone = '', typedName = '', typedState = 'telangana';
  let cooldownUntil = 0, cooldownTimer = null;

  const T = k => (TEXT[lang] || TEXT.en)[k] ?? TEXT.en[k] ?? k;
  const has = f => cfg.features.includes(f);
  const gated = () => 'gate' in document.body.dataset;
  function mk(tag, cls, text) { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }
  function btn(text, fn, cls) { const b = mk('button', cls, text); b.type = 'button'; b.onclick = fn; return b; }
  function out(href, text) { const a = mk('a', null, text); if (/^https:\/\//.test(href || '')) { a.href = href; a.target = '_blank'; a.rel = 'noopener'; } return a; }
  const day = iso => new Date(iso.length === 10 ? iso + 'T12:00:00+05:30' : iso)
    .toLocaleDateString(lang + '-IN', {day:'numeric', month:'long', year:'numeric', timeZone:'Asia/Kolkata'});

  // ---- Saved record ----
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

  // ---- Gate & Navigation ----
  function stopTimer() { if (cooldownTimer) { clearInterval(cooldownTimer); cooldownTimer = null; } }
  function enterMainApp() {
    stopTimer();
    if (gated()) {
      location.replace('/' + location.search + location.hash);
      return;
    }
    show('ask');
  }
  async function returnToGate(message) {
    stopTimer();
    session(NOTE, message || null);
    try { await fetch('/api/auth/logout', {method: 'POST'}); } catch (e) {}
    location.replace('/' + location.search);
  }
  function enterSample() { /* sample links unlock via /api/auth/guest when gated */ }

  function show(v) {
    if (gated() && v !== 'login') return;
    view = v; note = ''; armed = false;
    document.body.dataset.view = v;
    draw();
    window.scrollTo(0, 0);
  }
  const matchedIds = () => new Set(mine.checks.filter(c => !c.sample).flatMap(c => c.schemes.map(s => s.id)));
  const seen = () => new Set(readKey('bs:seen') || []);

  function draw() {
    if (!gated()) { drawTabs(); drawFlash(); }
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
  function page(id, title) {
    const v = $(id);
    if (!v) return null;
    v.lang = lang;
    v.replaceChildren(langBar(), mk('h2', null, title));
    return v;
  }

  function drawTabs() {
    const nav = $('tabs');
    if (!nav) return;
    nav.lang = lang; nav.replaceChildren();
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
        b.onclick = () => returnToGate();
      }
    }
    nav.hidden = !(has('history') || has('news') || cfg.login !== 'off');
  }

  function drawFlash() {
    $('newsflash')?.remove();
    const hero = $('hero');
    if (!hero || !news || !news.items.length) return;
    const ids = matchedIds(), item = news.items.find(i => i.scheme_ids.some(x => ids.has(x))) || news.items[0];
    const b = btn('', () => show('news')); b.id = 'newsflash'; b.lang = lang;
    b.append(mk('span', 'tag ' + item.type, T(item.type === 'changed' ? 'changedTag' : item.type)), item.title[lang] || item.title.en);
    hero.prepend(b);
  }

  function drawMine() {
    const v = page('view-mine', T('mine'));
    if (!v) return;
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
      try { await fb.deleteUser(auth.currentUser); await returnToGate(message); return; }
      catch (e) { message = T('relogin'); }
      mine = blank();
    } else { writeKey(myKey(), null); mine = blank(); }
    note = message; draw();
  }

  function drawNews() {
    const v = page('view-news', T('news'));
    if (!v) return;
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

  // ---- OTP Cooldown Timer ----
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

  async function requestRegisterOtp(phone, goBtn) {
    if (cfg.login === 'sms') {
      await loadFirebase();
      const check = new fb.RecaptchaVerifier(auth, goBtn, {size: 'invisible'});
      try {
        const sent = await fb.signInWithPhoneNumber(auth, '+91' + phone, check);
        return {phone, full_name: typedName.trim(), language: picked, state: typedState, sent, cooldown: 30};
      } finally { check.clear(); }
    }
    const r = await fetch('/api/auth/send-otp', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({
        phone, mode: 'register', full_name: typedName.trim(), language: picked, state: typedState,
      }),
    });
    const j = await r.json().catch(() => ({}));
    if (!r.ok) {
      const err = new Error(j.detail || T('smsFail'));
      err.status = r.status;
      throw err;
    }
    return {phone, full_name: typedName.trim(), language: picked, state: typedState, cooldown: j.cooldown || 30};
  }

  function applyLocalUser(u, bringGuest) {
    user = u;
    mine = valid(readKey(myKey()));
    if (bringGuest) {
      const g = valid(readKey(GUEST));
      mine = merge(mine, g);
      writeKey(GUEST, null);
      save();
    }
    if (u.language) {
      writeKey('bs:lang', u.language);
      useLang(u.language);
    }
  }

  function normalizePhoneClient(raw) {
    return (raw || '').replace(/\D/g, '').replace(/^(?:91|0)(?=\d{10}$)/, '');
  }

  // ---- Gate-Only Single Screen: Login (Phone + Password) & Register (OTP + Password) ----
  function drawLogin() {
    stopTimer();
    const section = $('view-login');
    if (!section) return;
    const card = mk('div', 'login-card');
    const isFirebase = cfg.login === 'sms';
    section.lang = lang;
    section.replaceChildren(card);

    let v = card;
    if (gated()) {
      card.classList.add('login-split');
      const side = mk('div', 'login-showcase');
      const brand = mk('p', 'brand', 'BharatSahayak');
      brand.setAttribute('translate', 'no');
      side.append(brand, mk('p', 'tagline', T('tagline')), mk('p', 'showcase-lead', T('showcaseLead')));
      const badges = mk('div', 'trust-badges');
      const badgeData = [
        ['<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M8 1.5l5 2v4c0 3.2-2.1 5.6-5 6.8-2.9-1.2-5-3.6-5-6.8v-4l5-2z"/><path d="M5.7 8.1l1.6 1.6 3.2-3.4"/></svg>', T('trustGov')],
        ['<svg viewBox="0 0 16 16" aria-hidden="true"><circle cx="8" cy="8" r="6"/><path d="M2 8h12M8 2a9 9 0 0 1 0 12M8 2a9 9 0 0 0 0 12"/></svg>', T('trustLang')],
        ['<svg viewBox="0 0 16 16" aria-hidden="true"><rect x="6" y="2" width="4" height="7" rx="2"/><path d="M3.5 7.5a4.5 4.5 0 0 0 9 0M8 12v2.5"/></svg>', T('trustVoice')],
      ];
      for (const [svg, label] of badgeData) {
        const b = mk('span', 'trust-badge');
        b.innerHTML = svg;
        b.append(mk('span', null, label));
        badges.append(b);
      }
      side.append(badges, mk('p', 'showcase-stat', T('showcaseStat')));
      const pane = mk('div', 'login-form-pane');
      card.append(side, pane);
      v = pane;
    }
    if (cfg.login === 'off') return;
    v.append(langBar());

    // Signed-in account summary (when viewing Account tab inside main app)
    if (user) {
      v.append(mk(gated() ? 'h1' : 'h2', null, T('account')));
      const summary = mk('div', 'entry');
      const title = user.name
        ? `${user.name} (+91 ••••••${user.phone_hint || ''})`
        : `${T('signedInAs')} (+91 ••••••${user.phone_hint || ''})`;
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

    // Two-tab switcher: Login | Register
    const tablist = mk('div', 'auth-tabs');
    tablist.setAttribute('role', 'tablist');
    for (const key of ['login', 'register']) {
      const tb = btn(T(key), () => {
        if (authTab === key) return;
        authTab = key;
        regStep = 'details';
        regState = null;
        draw();
      }, 'auth-tab');
      tb.setAttribute('role', 'tab');
      tb.setAttribute('aria-selected', String(authTab === key));
      tablist.append(tb);
    }
    v.append(tablist);

    v.append(mk(gated() ? 'h1' : 'h2', null, authTab === 'register' ? T('registerHead') : T('loginHead')));
    if (note) { const m = mk('p', 'quiet', note); m.setAttribute('role', 'status'); v.append(m); }

    const statusLine = mk('p', 'otp-status');
    statusLine.setAttribute('aria-live', 'polite');
    const err = mk('p', 'error');
    err.setAttribute('role', 'alert');

    // ---------------- LOGIN TAB: Phone + Password ----------------
    if (authTab === 'login') {
      v.append(mk('p', 'quiet', T('loginIntro')));
      const form = mk('form');
      const pl = mk('label', 'field', T('phone')), prow = mk('div', 'phone'), pi = mk('input');
      pi.type = 'tel'; pi.id = 'phone'; pi.name = 'phone'; pi.inputMode = 'numeric';
      pi.autocomplete = 'tel-national'; pi.maxLength = 16; pi.placeholder = '98765 43210';
      pl.htmlFor = 'phone'; pi.value = typedPhone;
      pi.oninput = () => { typedPhone = pi.value; };
      prow.append(mk('span', 'cc', '+91'), pi);

      const pwl = mk('label', 'field', T('password')), pwi = mk('input');
      pwi.type = 'password'; pwi.id = 'login-password'; pwi.name = 'password';
      pwi.autocomplete = 'current-password'; pwi.placeholder = T('passwordPh'); pwi.maxLength = 128;
      pwl.htmlFor = 'login-password';

      const go = mk('button', 'main', T('signInBtn')); go.type = 'submit';
      const brow = mk('div', 'buttons'); brow.append(go);
      form.append(pl, prow, pwl, pwi, brow, statusLine, err);

      form.onsubmit = async ev => {
        ev.preventDefault();
        const n = normalizePhoneClient(pi.value);
        if (!/^[6-9]\d{9}$/.test(n)) { err.textContent = T('badPhone'); pi.focus(); return; }
        if (!pwi.value) { err.textContent = T('badPassword'); pwi.focus(); return; }
        go.disabled = true; err.textContent = ''; statusLine.textContent = T('signingIn');
        try {
          const r = await fetch('/api/auth/login', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({phone: n, password: pwi.value}),
          });
          const j = await r.json().catch(() => ({}));
          if (!r.ok) {
            const e = new Error(j.detail || T('loginFail'));
            e.status = r.status;
            throw e;
          }
          applyLocalUser(j.user, false);
          typedPhone = '';
          enterMainApp();
        } catch (e) {
          statusLine.textContent = '';
          err.textContent = e.status === 429 ? (e.message || T('tooMany')) : (e.message || T('loginFail'));
          go.disabled = false;
        }
      };
      v.append(form);
    }

    // ---------------- REGISTER TAB: 1. Details -> 2. OTP -> 3. Password ----------------
    else {
      const stepper = mk('div', 'reg-steps');
      stepper.setAttribute('aria-label', 'Registration steps');
      const steps = [['details', T('step1')], ['otp', T('step2')], ['password', T('step3')]];
      const idx = steps.findIndex(([k]) => k === regStep);
      steps.forEach(([k, label], i) => {
        const s = mk('span', 'reg-step' + (i === idx ? ' active' : i < idx ? ' done' : ''), label);
        stepper.append(s);
      });
      v.append(stepper);

      const form = mk('form');

      if (regStep === 'details') {
        v.append(mk('p', 'quiet', isFirebase ? T('smsNote') : T('registerIntro')));
        if (!isFirebase) {
          const noteEl = mk('p', 'otp-setup-note', T('otpSetupNote'));
          noteEl.setAttribute('role', 'status');
          v.append(noteEl);
        }

        const nl = mk('label', 'field', T('fullName')), ni = mk('input');
        ni.type = 'text'; ni.id = 'auth-name'; ni.name = 'full_name';
        ni.autocomplete = 'name'; ni.maxLength = 80; ni.placeholder = T('fullNamePh');
        ni.value = typedName; ni.oninput = () => { typedName = ni.value; };
        nl.htmlFor = 'auth-name';

        const pl = mk('label', 'field', T('phone')), prow = mk('div', 'phone'), pi = mk('input');
        pi.type = 'tel'; pi.id = 'phone'; pi.name = 'phone'; pi.inputMode = 'numeric';
        pi.autocomplete = 'tel-national'; pi.maxLength = 16; pi.placeholder = '98765 43210';
        pl.htmlFor = 'phone'; pi.value = typedPhone; pi.oninput = () => { typedPhone = pi.value; };
        prow.append(mk('span', 'cc', '+91'), pi);

        const grid = mk('div', 'auth-field-grid');
        const lw = mk('div'), ll = mk('label', 'field', T('prefLang')), ls = mk('select');
        ls.id = 'auth-lang'; ls.name = 'language'; ll.htmlFor = 'auth-lang';
        for (const [code, label] of offered) ls.append(new Option(label, code, false, code === picked));
        ls.onchange = () => {
          writeKey('bs:lang', ls.value);
          setLang(ls.value);
          document.dispatchEvent(new CustomEvent('bs:lang', {detail: ls.value}));
        };
        lw.append(ll, ls);

        const sw = mk('div'), sl = mk('label', 'field', T('stateLabel')), ss = mk('select');
        ss.id = 'auth-state'; ss.name = 'state'; sl.htmlFor = 'auth-state';
        for (const [val, names] of STATES) {
          ss.append(new Option(names ? (names[lang] || names.en) : T('stateOther'), val, false, val === typedState));
        }
        ss.onchange = () => { typedState = ss.value; };
        sw.append(sl, ss);
        grid.append(lw, sw);

        const go = mk('button', 'main', T('send')); go.type = 'submit';
        const brow = mk('div', 'buttons'); brow.append(go);
        form.append(nl, ni, pl, prow, grid, brow, statusLine, err);

        form.onsubmit = async ev => {
          ev.preventDefault();
          const nm = (ni.value || '').trim().replace(/\s+/g, ' ');
          if (nm.length < 2) { err.textContent = T('badName'); ni.focus(); return; }
          typedName = nm;
          const n = normalizePhoneClient(pi.value);
          if (!/^[6-9]\d{9}$/.test(n)) { err.textContent = T('badPhone'); pi.focus(); return; }
          go.disabled = true; err.textContent = ''; statusLine.textContent = T('sendingOtp');
          try {
            regState = await requestRegisterOtp(n, go);
            regStep = 'otp';
            draw();
            $('code')?.focus();
          } catch (e) {
            statusLine.textContent = '';
            err.textContent = (e.status === 429 || e.code === 'auth/too-many-requests')
              ? (e.message || T('tooMany'))
              : (e.message && !e.code ? e.message : T('smsFail'));
            go.disabled = false;
          }
        };
      }

      else if (regStep === 'otp' && regState) {
        const masked = `+91 ••••••${regState.phone.slice(-4)}`;
        form.append(mk('p', 'otp-sent', `${T('otpSent')} ${masked}`));

        const cl = mk('label', 'field', T('code')), ci = mk('input');
        ci.type = 'text'; ci.id = 'code'; ci.name = 'otp'; ci.inputMode = 'numeric';
        ci.autocomplete = 'one-time-code'; ci.maxLength = 6; ci.placeholder = '••••••';
        cl.htmlFor = 'code';

        const go = mk('button', 'main', T('verifyOtp')); go.type = 'submit';
        const backBtn = btn('←', () => { regStep = 'details'; draw(); });
        backBtn.setAttribute('aria-label', T('step1'));

        const resendBtn = btn(T('resend'), async () => {
          err.textContent = ''; statusLine.textContent = T('sendingOtp'); resendBtn.disabled = true;
          try {
            regState = await requestRegisterOtp(regState.phone, resendBtn);
            draw();
            $('code')?.focus();
          } catch (e) {
            statusLine.textContent = '';
            err.textContent = e.message || T('smsFail');
            resendBtn.disabled = false;
          }
        }, 'otp-resend');

        const brow = mk('div', 'buttons'); brow.append(go, backBtn);
        form.append(cl, ci, brow, resendBtn, statusLine, err);
        startCooldown(regState.cooldown || 30, resendBtn);

        form.onsubmit = async ev => {
          ev.preventDefault();
          const code = ci.value.trim();
          if (!/^\d{6}$/.test(code)) { err.textContent = T('badCode'); ci.focus(); return; }
          go.disabled = true; err.textContent = ''; statusLine.textContent = T('verifyingOtp');
          try {
            if (isFirebase && regState.sent) {
              const cred = await regState.sent.confirm(code);
              regState.firebase_token = await cred.user.getIdToken();
            } else {
              const r = await fetch('/api/auth/verify-otp', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({phone: regState.phone, code}),
              });
              const j = await r.json().catch(() => ({}));
              if (!r.ok) {
                const e = new Error(j.detail || T('badCode'));
                e.status = r.status;
                throw e;
              }
              regState.verification_token = j.verification_token;
            }
            regStep = 'password';
            draw();
            $('reg-password')?.focus();
          } catch (e) {
            statusLine.textContent = '';
            if (e.status === 429 || e.code === 'auth/too-many-requests') err.textContent = e.message || T('tooMany');
            else if (e.code?.startsWith('auth/invalid') || e.code === 'auth/missing-code') err.textContent = T('badCode');
            else err.textContent = e.message || T('badCode');
            go.disabled = false;
          }
        };
      }

      else if (regStep === 'password' && regState) {
        const verifiedNote = mk('p', 'otp-verified-pill', T('otpVerified'));
        verifiedNote.setAttribute('role', 'status');
        form.append(verifiedNote);

        const p1l = mk('label', 'field', `${T('password')} (${T('passwordHint')})`), p1 = mk('input');
        p1.type = 'password'; p1.id = 'reg-password'; p1.name = 'new_password';
        p1.autocomplete = 'new-password'; p1.minLength = 8; p1.maxLength = 128; p1.placeholder = T('newPasswordPh');
        p1l.htmlFor = 'reg-password';

        const p2l = mk('label', 'field', T('confirmPassword')), p2 = mk('input');
        p2.type = 'password'; p2.id = 'reg-password-confirm'; p2.name = 'confirm_password';
        p2.autocomplete = 'new-password'; p2.minLength = 8; p2.maxLength = 128; p2.placeholder = T('confirmPasswordPh');
        p2l.htmlFor = 'reg-password-confirm';

        const guest = valid(readKey(GUEST)); let bring = null;
        if (guest.checks.length || guest.have.length) {
          const l = mk('label', 'check'); bring = mk('input'); bring.type = 'checkbox';
          l.append(bring, T('bring')); form.append(p1l, p1, p2l, p2, l);
        } else {
          form.append(p1l, p1, p2l, p2);
        }

        const go = mk('button', 'main', T('createAccount')); go.type = 'submit';
        const brow = mk('div', 'buttons'); brow.append(go);
        form.append(brow, statusLine, err);

        form.onsubmit = async ev => {
          ev.preventDefault();
          if ((p1.value || '').length < 8) { err.textContent = T('badPassword'); p1.focus(); return; }
          if (p1.value !== p2.value) { err.textContent = T('passwordMismatch'); p2.focus(); return; }
          go.disabled = true; err.textContent = ''; statusLine.textContent = T('creatingAccount');
          try {
            const headers = {'Content-Type': 'application/json'};
            if (regState.firebase_token) headers.Authorization = 'Bearer ' + regState.firebase_token;
            const r = await fetch('/api/auth/register', {
              method: 'POST',
              headers,
              body: JSON.stringify({
                phone: regState.phone,
                password: p1.value,
                full_name: regState.full_name,
                language: regState.language,
                state: regState.state,
                verification_token: regState.verification_token || null,
              }),
            });
            const j = await r.json().catch(() => ({}));
            if (!r.ok) {
              const e = new Error(j.detail || T('smsFail'));
              e.status = r.status;
              throw e;
            }
            applyLocalUser(j.user, !!(bring && bring.checked));
            regState = null; regStep = 'details'; typedPhone = ''; typedName = '';
            enterMainApp();
          } catch (e) {
            statusLine.textContent = '';
            err.textContent = e.message || T('smsFail');
            go.disabled = false;
          }
        };
      }

      v.append(form);
    }

    if (cfg.guest) {
      v.append(btn(T('guest'), async () => {
        try {
          const r = await fetch('/api/auth/guest', {method: 'POST'});
          if (r.ok) enterMainApp();
        } catch (e) {}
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

  async function logout() {
    await saving;
    if (user && user.mode === 'firebase' && auth && fb) {
      try { await fb.signOut(auth); } catch (e) {}
    }
    user = null;
    regState = null;
    regStep = 'details';
    await returnToGate();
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
    // Clear legacy client-side auth keys from earlier versions so normal browsers match incognito cleanly.
    writeKey('bs:demo', null);
    writeKey('bs:signedin', null);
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
      if (gated()) { view = 'login'; document.body.dataset.view = 'login'; draw(); }
      else show('ask');
      return;
    }

    if (gated() && cfg.login === 'off') {
      location.replace('/' + location.search + location.hash);
      return;
    }

    const saved = readKey('bs:lang');
    if (typeof saved === 'string') useLang(saved);
    else if (user && user.language) useLang(user.language);

    // If a #try= sample link lands on auth.html and guest access is enabled, unlock directly into the sample
    if (gated() && cfg.guest && /try=(lakshmi|farmer|student)\b/.test(location.hash)) {
      const gr = await fetch('/api/auth/guest', {method: 'POST'}).catch(() => null);
      if (gr && gr.ok) { enterMainApp(); return; }
    }

    fetch('/api/languages').then(r => r.ok ? r.json() : null).then(j => {
      if (!j) return;
      offered = j.languages.map(l => [l.code, l.native]);
      if (!offered.some(([code]) => code === picked)) useLang('en');
      draw();
    }).catch(() => {});

    if (user) {
      mine = valid(readKey(myKey()));
      if (gated()) { enterMainApp(); return; }
    }

    note = session(NOTE) || ''; session(NOTE, null);

    if (gated()) {
      view = 'login';
      document.body.dataset.view = 'login';
      draw();
      return;
    }

    show('ask');
    if (has('news')) fetch('/api/news').then(r => r.ok ? r.json() : null).then(n => { news = n; draw(); }).catch(() => {});

    if (user && user.mode === 'firebase' && cfg.firebase) {
      loadFirebase().then(() => auth.authStateReady()).then(async () => {
        if (auth.currentUser) {
          try { mine = merge(mine, valid(await api('GET'))); user.synced = true; writeKey(myKey(), mine); } catch (e) {}
        }
      }).catch(() => {});
    }
  }

  view = gated() ? 'login' : 'ask';
  document.body.dataset.view = view;
  if (gated()) drawLogin();  // paint auth gate immediately on frame 1 (never blank while config loads)
  setTimeout(start);
  return {setLang, documentsHave, onCheck, show, enterSample};
})();
