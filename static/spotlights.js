/* Interactive "Explore Popular Spotlights" discovery row + filter pills backed strictly by /api/spotlights (schemes.json). */
(function () {
  'use strict';

  const ICONS = {
    women_telangana: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3a4 4 0 1 0 0 8 4 4 0 0 0 0-8z"/><path d="M5 20a7 7 0 0 1 14 0"/><path d="M17.5 6.5l1.2 2.4 2.6.4-1.9 1.8.5 2.6-2.4-1.3-2.4 1.3.5-2.6-1.9-1.8 2.6-.4z"/></svg>',
    students_mh: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M2 9l10-5 10 5-10 5z"/><path d="M6 11v5c0 1.8 2.7 3 6 3s6-1.2 6-3v-5"/><path d="M22 9v6"/></svg>',
    women_business: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 9l1.5-5h13L20 9"/><path d="M3 9h18v2a3 3 0 0 1-6 0 3 3 0 0 1-6 0 3 3 0 0 1-6 0z"/><path d="M5 12v8h14v-8"/><path d="M10 20v-5h4v5"/></svg>',
    farmers_rural: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 21V9"/><path d="M12 13c-3.5 0-6-2.2-6-6 3.5 0 6 2.2 6 6z"/><path d="M12 11c3.5 0 6-2.2 6-6-3.5 0-6 2.2-6 6z"/><path d="M4 21h16"/></svg>',
  };

  const FILTER_LABELS = {
    en: { all: 'All', women_telangana: 'Women · Telangana', students_mh: 'Students', women_business: 'MSME', check_first: 'Check first' },
    te: { all: 'అన్నీ', women_telangana: 'మహిళలు · తెలంగాణ', students_mh: 'విద్యార్థులు', women_business: 'MSME', check_first: 'ముందు సరిచూడండి' },
    hi: { all: 'सभी', women_telangana: 'महिलाएँ · तेलंगाना', students_mh: 'छात्र', women_business: 'MSME', check_first: 'पहले जाँचें' },
  };

  let curLang = 'en';
  let data = null;
  let activeFilter = 'all';
  let openId = null;
  let inflight = 0;

  function el(tag, cls, text) {
    const e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text != null) e.textContent = text;
    return e;
  }

  function safeLink(href, text, cls) {
    const a = el('a', cls || null, text);
    if (/^https:\/\//.test(href || '')) {
      a.href = href;
      a.target = '_blank';
      a.rel = 'noopener';
    }
    return a;
  }

  function hostOf(url) {
    try { return new URL(url).hostname.replace(/^www\./, ''); } catch (e) { return ''; }
  }

  function checkFirstSchemes() {
    if (!data || !data.spotlights) return [];
    const seen = new Set();
    const out = [];
    for (const sp of data.spotlights) {
      for (const s of sp.schemes) {
        if ((s.status === 'verify' || s.status === 'paused') && !seen.has(s.id)) {
          seen.add(s.id);
          out.push(s);
        }
      }
    }
    return out;
  }

  function renderSchemeItem(s, ui) {
    const item = el('article', 'sp-scheme st-' + s.status);
    const top = el('div', 'sp-scheme-top');
    top.append(
      el('span', 'sp-agency', s.agency),
      el('span', 'sp-status st-' + s.status, s.status_text)
    );
    item.append(top, el('h5', null, s.name));

    const pills = el('div', 'sp-pills');
    if (s.benefit_type_text) pills.appendChild(el('span', 'sp-pill kind', s.benefit_type_text));
    if (s.benefit_line) pills.appendChild(el('span', 'sp-pill amt-pill', s.benefit_line));
    if (s.deadline_text) pills.appendChild(el('span', 'sp-pill deadline-pill', s.deadline_text));
    item.appendChild(pills);

    if (s.about) item.appendChild(el('p', 'sp-about', s.about));
    if (s.watch_out) item.appendChild(el('p', 'sp-watch', s.watch_out));

    const meta = el('div', 'sp-meta');
    if (s.source_url) {
      const host = hostOf(s.source_url);
      if (host) {
        const gp = el('span', 'gov-pill');
        gp.innerHTML = '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M8 1.5l5 2v4c0 3.2-2.1 5.6-5 6.8-2.9-1.2-5-3.6-5-6.8v-4l5-2z"/><path d="M5.7 8.1l1.6 1.6 3.2-3.4"/></svg>';
        gp.appendChild(el('span', null, host));
        meta.appendChild(gp);
      }
      meta.appendChild(safeLink(s.source_url, ui.official_source || 'Official source', 'sp-link'));
    }
    if (s.last_checked) {
      meta.appendChild(el('span', 'sp-checked', (ui.last_checked || 'Checked') + ' ' + s.last_checked));
    }
    item.appendChild(meta);
    return item;
  }

  function draw() {
    const mount = document.getElementById('spotlights-mount');
    if (!mount || !data || !data.spotlights) return;
    const ui = data.ui || {};
    const FL = FILTER_LABELS[data.language] || FILTER_LABELS.en;
    mount.lang = data.language || curLang;
    mount.replaceChildren();

    const cfList = checkFirstSchemes();
    const byId = Object.fromEntries(data.spotlights.map((s) => [s.id, s]));
    const totalUnique = new Set(data.spotlights.flatMap((sp) => sp.schemes.map((s) => s.id))).size;

    const head = el('div', 'spotlights-head');
    head.appendChild(el('h3', null, ui.spotlights_heading || 'Explore popular spotlights'));
    if (ui.spotlights_sub) head.appendChild(el('p', 'spotlights-sub', ui.spotlights_sub));

    // Filter pills with live counts
    const fbar = el('div', 'filter-pills');
    fbar.setAttribute('role', 'group');
    fbar.setAttribute('aria-label', 'Filter spotlights');
    const defs = [
      ['all', FL.all, totalUnique],
      ['women_telangana', FL.women_telangana, byId.women_telangana?.schemes.length || 0],
      ['students_mh', FL.students_mh, byId.students_mh?.schemes.length || 0],
      ['women_business', FL.women_business, byId.women_business?.schemes.length || 0],
      ['check_first', FL.check_first, cfList.length],
    ];
    for (const [key, label, count] of defs) {
      const b = el('button', 'filter-pill' + (activeFilter === key ? ' is-active' : ''));
      b.type = 'button';
      b.dataset.filter = key;
      b.setAttribute('aria-pressed', String(activeFilter === key));
      b.append(el('span', null, label), el('span', 'pill-count', String(count)));
      b.onclick = () => {
        activeFilter = key;
        if (key === 'women_telangana' || key === 'students_mh' || key === 'women_business') openId = key;
        else if (key === 'all') openId = null;
        draw();
      };
      fbar.appendChild(b);
    }
    head.appendChild(fbar);
    mount.appendChild(head);

    if (activeFilter === 'check_first') {
      const drawer = el('div', 'spotlight-drawer accent-saffron');
      drawer.setAttribute('role', 'region');
      drawer.setAttribute('aria-label', FL.check_first);
      const dHead = el('div', 'sp-drawer-head');
      const dWrap = el('div');
      dWrap.append(
        el('span', 'sp-badge', `${FL.check_first} · ${cfList.length}`),
        el('h4', null, FL.check_first)
      );
      const closeBtn = el('button', 'sp-close', ui.close || 'Close');
      closeBtn.type = 'button';
      closeBtn.onclick = () => { activeFilter = 'all'; draw(); };
      dHead.append(dWrap, closeBtn);
      drawer.appendChild(dHead);
      const list = el('div', 'sp-scheme-grid');
      for (const s of cfList) list.appendChild(renderSchemeItem(s, ui));
      drawer.appendChild(list);
      mount.appendChild(drawer);
      return;
    }

    const visibleTracks = activeFilter === 'all'
      ? data.spotlights
      : data.spotlights.filter((sp) => sp.id === activeFilter);

    const rail = el('div', 'spotlights-rail' + (visibleTracks.length === 1 ? ' is-single' : ''));
    for (const sp of visibleTracks) {
      const card = el('button', 'spotlight-card accent-' + sp.accent);
      card.type = 'button';
      const active = openId === sp.id;
      card.setAttribute('aria-expanded', String(active));
      if (active) card.classList.add('is-open');

      const top = el('div', 'sp-top');
      const icon = el('span', 'sp-icon');
      icon.innerHTML = ICONS[sp.id] || ICONS.women_telangana;
      top.append(icon, el('span', 'sp-badge', sp.badge));

      const countTxt = (ui.schemes_count || '{n} schemes').replace('{n}', String(sp.schemes.length));
      card.append(
        top,
        el('span', 'sp-title', sp.title),
        el('span', 'sp-sub', sp.subtitle),
        el('span', 'sp-foot', countTxt)
      );

      card.onclick = () => {
        openId = openId === sp.id ? null : sp.id;
        draw();
        if (openId) {
          mount.querySelector('.spotlight-drawer')?.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
        }
      };
      rail.appendChild(card);
    }
    mount.appendChild(rail);

    const selected = visibleTracks.find((s) => s.id === openId);
    if (!selected) return;

    const drawer = el('div', 'spotlight-drawer accent-' + selected.accent);
    drawer.setAttribute('role', 'region');
    drawer.setAttribute('aria-label', selected.title);

    const dHead = el('div', 'sp-drawer-head');
    const dTitleWrap = el('div');
    dTitleWrap.append(
      el('span', 'sp-badge', selected.badge),
      el('h4', null, selected.title),
      el('p', 'sp-drawer-sub', selected.subtitle)
    );
    const closeBtn = el('button', 'sp-close', ui.close || 'Close');
    closeBtn.type = 'button';
    closeBtn.onclick = () => { openId = null; if (activeFilter !== 'all') activeFilter = 'all'; draw(); };
    dHead.append(dTitleWrap, closeBtn);
    drawer.appendChild(dHead);

    const list = el('div', 'sp-scheme-grid');
    for (const s of selected.schemes) list.appendChild(renderSchemeItem(s, ui));
    drawer.appendChild(list);

    const ctaRow = el('div', 'sp-drawer-cta');
    const checkBtn = el('button', 'sp-check-btn', ui.check_track || 'Check my eligibility for this track');
    checkBtn.type = 'button';
    checkBtn.onclick = () => {
      if (typeof window.BharatSend === 'function') window.BharatSend(selected.prompt);
    };
    ctaRow.appendChild(checkBtn);
    drawer.appendChild(ctaRow);

    mount.appendChild(drawer);
  }

  async function load(lang) {
    const code = (lang === 'te' || lang === 'hi') ? lang : 'en';
    curLang = code;
    const req = ++inflight;
    try {
      const r = await fetch('/api/spotlights?lang=' + encodeURIComponent(code));
      if (!r.ok) return;
      const j = await r.json();
      if (req !== inflight) return;
      data = j;
      draw();
    } catch (e) {}
  }

  function setLang(code) {
    const next = (code === 'te' || code === 'hi') ? code : 'en';
    if (next === curLang && data) return;
    load(next);
  }

  document.addEventListener('bs:lang', (e) => { if (e.detail) setLang(e.detail); });
  window.Spotlights = { setLang: setLang, load: load };

  const initial = (() => {
    try { return JSON.parse(localStorage.getItem('bs:lang')) || document.documentElement.lang || 'en'; }
    catch (e) { return document.documentElement.lang || 'en'; }
  })();
  load(initial);
})();
