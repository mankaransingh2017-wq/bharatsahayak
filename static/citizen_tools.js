/* Saved / Compare Pin Tray (strictly non-PII scheme metadata in localStorage['bs:pinned']).
   Lets citizens pin schemes from results, compare at a glance, and jump directly to "Help me apply". */
(function () {
  'use strict';

  const KEY = 'bs:pinned';
  const MAX_PINS = 6;
  const LABELS = {
    en: {
      pin: 'Pin', pinned: 'Pinned', savedTitle: 'Saved / Compare', clear: 'Clear',
      jumpApply: 'Help me apply', jumpCard: 'View card', expand: 'Expand', collapse: 'Hide',
      remove: 'Remove', empty: 'Pin schemes to compare them here.',
    },
    te: {
      pin: 'సేవ్', pinned: 'సేవ్ అయింది', savedTitle: 'సేవ్ చేసిన / పోల్చండి', clear: 'అన్నీ తొలగించు',
      jumpApply: 'దరఖాస్తుకు సహాయం', jumpCard: 'కార్డు చూడండి', expand: 'చూడండి', collapse: 'దాచు',
      remove: 'తొలగించు', empty: 'పోల్చడానికి పథకాలను సేవ్ చేయండి.',
    },
    hi: {
      pin: 'पिन करें', pinned: 'पिन किया', savedTitle: 'सहेजी गई / तुलना', clear: 'हटाएँ',
      jumpApply: 'आवेदन में मदद', jumpCard: 'कार्ड देखें', expand: 'खोलें', collapse: 'छिपाएँ',
      remove: 'हटाएँ', empty: 'तुलना के लिए योजनाएँ पिन करें।',
    },
  };

  let curLang = 'en';
  let collapsed = false;
  let pins = loadPins();

  function T(k) {
    return (LABELS[curLang] || LABELS.en)[k] || LABELS.en[k] || k;
  }

  function loadPins() {
    try {
      const raw = JSON.parse(localStorage.getItem(KEY) || '[]');
      return Array.isArray(raw) ? raw.filter((x) => x && x.id && x.name).slice(0, MAX_PINS) : [];
    } catch (e) {
      return [];
    }
  }

  function savePins() {
    try { localStorage.setItem(KEY, JSON.stringify(pins)); } catch (e) {}
  }

  function el(tag, cls, text) {
    const e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text != null) e.textContent = text;
    return e;
  }

  function isPinned(id) {
    return pins.some((p) => p.id === id);
  }

  function togglePin(meta) {
    if (isPinned(meta.id)) {
      pins = pins.filter((p) => p.id !== meta.id);
    } else {
      pins = [meta, ...pins.filter((p) => p.id !== meta.id)].slice(0, MAX_PINS);
      collapsed = false;
    }
    savePins();
    syncCardButtons();
    renderTray();
  }

  function syncCardButtons() {
    document.querySelectorAll('.pin-btn[data-scheme-id]').forEach((b) => {
      const on = isPinned(b.dataset.schemeId);
      b.setAttribute('aria-pressed', String(on));
      b.classList.toggle('is-pinned', on);
      const lbl = b.querySelector('.pin-lbl');
      if (lbl) lbl.textContent = on ? T('pinned') : T('pin');
    });
  }

  function jumpToScheme(id, openKit) {
    const cards = [...document.querySelectorAll('article.card[data-scheme-id]')];
    const target = cards.reverse().find((c) => c.dataset.schemeId === id);
    if (!target) return;
    // Unhide if filtered out by results filter bar
    const parentGrid = target.closest('.results-group');
    if (parentGrid && parentGrid.hidden) {
      const allBtn = target.closest('.cards')?.querySelector('.results-filter-bar button[data-filter="all"]');
      allBtn?.click();
    }
    target.scrollIntoView({ behavior: 'smooth', block: 'center' });
    if (openKit) {
      const toggle = target.querySelector('.apply-toggle');
      if (toggle && toggle.getAttribute('aria-expanded') !== 'true') {
        toggle.click();
      }
      setTimeout(() => {
        target.querySelector('.apply-drawer')?.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
      }, 180);
    }
  }

  function renderTray() {
    let tray = document.getElementById('pin-tray');
    if (!pins.length) {
      tray?.remove();
      document.body.classList.remove('has-pin-tray');
      return;
    }
    if (!tray) {
      tray = el('aside', 'pin-tray');
      tray.id = 'pin-tray';
      tray.setAttribute('aria-label', T('savedTitle'));
      document.body.appendChild(tray);
    }
    document.body.classList.add('has-pin-tray');
    tray.classList.toggle('is-collapsed', collapsed);
    tray.replaceChildren();

    const bar = el('div', 'pin-tray-bar');
    const title = el('span', 'pin-tray-title', `${T('savedTitle')} (${pins.length})`);
    const controls = el('div', 'pin-tray-ctrl');

    const toggleBtn = el('button', 'pin-tray-btn', collapsed ? T('expand') : T('collapse'));
    toggleBtn.type = 'button';
    toggleBtn.setAttribute('aria-expanded', String(!collapsed));
    toggleBtn.onclick = () => { collapsed = !collapsed; renderTray(); };

    const clearBtn = el('button', 'pin-tray-btn subtle', T('clear'));
    clearBtn.type = 'button';
    clearBtn.onclick = () => { pins = []; savePins(); syncCardButtons(); renderTray(); };

    controls.append(toggleBtn, clearBtn);
    bar.append(title, controls);
    tray.appendChild(bar);

    if (!collapsed) {
      const rail = el('div', 'pin-tray-list');
      for (const p of pins) {
        const chip = el('div', 'pin-item st-' + (p.label || 'Verified').replace(/ /g, '-'));
        const top = el('div', 'pin-item-top');
        top.append(
          el('span', 'pin-item-badge', p.label_text || p.label),
          p.agency_text ? el('span', 'pin-item-agency', p.agency_text) : el('span')
        );
        const rm = el('button', 'pin-rm', '×');
        rm.type = 'button';
        rm.setAttribute('aria-label', `${T('remove')} ${p.name}`);
        rm.onclick = () => { pins = pins.filter((x) => x.id !== p.id); savePins(); syncCardButtons(); renderTray(); };
        top.appendChild(rm);

        chip.append(top, el('p', 'pin-item-name', p.name));
        if (p.benefit_line) chip.appendChild(el('p', 'pin-item-ben', p.benefit_line));

        const jump = el('button', 'pin-jump', p.has_kit ? T('jumpApply') : T('jumpCard'));
        jump.type = 'button';
        jump.onclick = () => jumpToScheme(p.id, !!p.has_kit);
        chip.appendChild(jump);

        rail.appendChild(chip);
      }
      tray.appendChild(rail);
    }
  }

  function enhanceCard(cardEl, bodyEl, cardData) {
    if (!cardEl || !cardData || !cardData.id) return;
    cardEl.dataset.schemeId = cardData.id;
    if (cardData.label === 'Not eligible') return;

    const benefit = cardData.benefit || {};
    const meta = {
      id: cardData.id,
      name: cardData.name,
      label: cardData.label,
      label_text: cardData.label_text || cardData.label,
      agency_text: cardData.agency_text || '',
      benefit_line: benefit.line || benefit.headline || cardData.benefit_type_text || '',
      has_kit: !!cardData.apply_kit,
    };

    const btn = el('button', 'pin-btn');
    btn.type = 'button';
    btn.dataset.schemeId = cardData.id;
    const pinned = isPinned(cardData.id);
    btn.setAttribute('aria-pressed', String(pinned));
    if (pinned) btn.classList.add('is-pinned');
    btn.innerHTML = '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M4 2.5h8v11l-4-2.6-4 2.6z"/></svg>';
    btn.appendChild(el('span', 'pin-lbl', pinned ? T('pinned') : T('pin')));
    btn.onclick = () => togglePin(meta);

    const applyRow = bodyEl.querySelector(':scope > .apply-row');
    if (applyRow) {
      applyRow.appendChild(btn);
    } else {
      const existingGo = bodyEl.querySelector(':scope > a.go');
      const row = el('div', 'apply-row');
      if (existingGo) {
        existingGo.replaceWith(row);
        row.append(existingGo, btn);
      } else {
        row.appendChild(btn);
        const metaEl = bodyEl.querySelector(':scope > p.meta');
        if (metaEl) metaEl.before(row);
        else bodyEl.appendChild(row);
      }
    }
  }

  function setLang(code) {
    curLang = (code === 'te' || code === 'hi') ? code : 'en';
    syncCardButtons();
    renderTray();
  }

  document.addEventListener('bs:lang', (e) => { if (e.detail) setLang(e.detail); });
  window.CitizenTools = { enhanceCard: enhanceCard, setLang: setLang, renderTray: renderTray };

  const initial = (() => {
    try { return JSON.parse(localStorage.getItem('bs:lang')) || document.documentElement.lang || 'en'; }
    catch (e) { return document.documentElement.lang || 'en'; }
  })();
  curLang = (initial === 'te' || initial === 'hi') ? initial : 'en';
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', renderTray);
  else renderTray();
})();
