/* "Help me apply" in-card drawer and printable one-page office letter.
   Renders strictly from card.apply_kit sent by server.py; never calls Gemini or stores PII. */
(function () {
  'use strict';
  let seq = 0;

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

  function buildLetterSheet(letter, isSecondEnglish, labels) {
    const sheet = el('article', 'letter-sheet');
    sheet.lang = letter.lang || 'en';
    if (isSecondEnglish && labels.letter_english_copy) {
      sheet.appendChild(el('p', 'letter-copy-tag', labels.letter_english_copy));
    }
    sheet.appendChild(el('p', 'letter-date', letter.date_line));
    sheet.appendChild(el('p', 'letter-to', letter.to_line));
    sheet.appendChild(el('p', 'letter-subject', letter.subject));
    sheet.appendChild(el('p', 'letter-opening', letter.opening));

    if (letter.facts && letter.facts.length) {
      const ul = el('ul', 'letter-facts');
      for (const f of letter.facts) ul.appendChild(el('li', null, f));
      sheet.appendChild(ul);
    }

    if (letter.papers_have && letter.papers_have.length) {
      const p = el('p', 'letter-papers');
      p.appendChild(el('b', null, letter.papers_have_label + ': '));
      p.append(letter.papers_have.join(', '));
      sheet.appendChild(p);
    }
    if (letter.papers_missing && letter.papers_missing.length) {
      const p = el('p', 'letter-papers');
      p.appendChild(el('b', null, letter.papers_missing_label + ': '));
      p.append(letter.papers_missing.join(', '));
      sheet.appendChild(p);
    }

    sheet.appendChild(el('p', 'letter-request', letter.request));

    const blanksBox = el('div', 'letter-blanks');
    for (const row of letter.blanks || []) {
      const line = el('p', 'letter-blank-row');
      for (const item of row) line.appendChild(el('span', 'letter-blank-item', item));
      blanksBox.appendChild(line);
    }
    blanksBox.appendChild(el('p', 'letter-signature', letter.signature_line));
    sheet.appendChild(blanksBox);

    sheet.appendChild(el('p', 'letter-bottom', letter.bottom));
    return sheet;
  }

  function printLetterOnly(sheets) {
    let host = document.getElementById('apply-print-host');
    if (!host) {
      host = el('div');
      host.id = 'apply-print-host';
      host.setAttribute('aria-hidden', 'true');
      document.body.appendChild(host);
    }
    host.replaceChildren(...sheets.map((s) => s.cloneNode(true)));
    document.body.classList.add('printing-letter');
    let cleaned = false;
    const cleanup = () => {
      if (cleaned) return;
      cleaned = true;
      document.body.classList.remove('printing-letter');
      host.replaceChildren();
      window.removeEventListener('afterprint', cleanup);
    };
    window.addEventListener('afterprint', cleanup);
    window.print();
    setTimeout(cleanup, 1500);
  }

  function buildWhereSection(kit, L) {
    const sec = el('section', 'apply-sec');
    sec.appendChild(el('h4', null, L.where_to_go || 'Where to go'));
    const p = el('p', 'apply-office', kit.office);
    sec.appendChild(p);
    if (kit.apply_url) {
      sec.appendChild(safeLink(kit.apply_url, L.apply_online || 'Apply', 'apply-portal-link'));
    }
    return sec;
  }

  function buildStepsSection(kit, L) {
    const sec = el('section', 'apply-sec');
    sec.appendChild(el('h4', null, L.what_to_do || 'What to do'));
    const ol = el('ol', 'apply-steps');
    for (const step of kit.steps || []) ol.appendChild(el('li', null, step));
    sec.appendChild(ol);
    return sec;
  }

  function buildPapersSection(kit, L) {
    const have = (kit.papers && kit.papers.have) || [];
    const missing = (kit.papers && kit.papers.missing) || [];
    const also = kit.also_ask_about || [];
    if (!have.length && !missing.length && !also.length) return null;

    const sec = el('section', 'apply-sec');
    sec.appendChild(el('h4', null, L.your_papers || 'Your papers'));

    if (have.length || missing.length) {
      const ul = el('ul', 'apply-papers');
      for (const doc of have) {
        const li = el('li', 'paper-have');
        li.appendChild(el('span', 'paper-name', doc));
        li.appendChild(el('span', 'paper-st', L.have || 'Have'));
        ul.appendChild(li);
      }
      for (const doc of missing) {
        const li = el('li', 'paper-missing');
        li.appendChild(el('span', 'paper-name', doc));
        li.appendChild(el('span', 'paper-st', L.missing || 'Missing'));
        ul.appendChild(li);
      }
      sec.appendChild(ul);
    }

    if (also.length) {
      const sub = el('div', 'apply-also');
      sub.appendChild(el('p', 'apply-also-title', L.also_ask_about || 'The office may also ask for'));
      const ul = el('ul');
      for (const item of also) ul.appendChild(el('li', null, item));
      sub.appendChild(ul);
      sec.appendChild(sub);
    }
    return sec;
  }

  function buildDrawer(kit) {
    const L = kit.labels || {};
    const drawer = el('div', 'apply-drawer');
    drawer.id = 'apply-kit-' + (kit.scheme_id || 'scheme') + '-' + (++seq);
    drawer.hidden = true;

    if (kit.last_date_text) {
      drawer.appendChild(el('p', kit.expired ? 'apply-deadline expired' : 'apply-deadline', kit.last_date_text));
    }

    if (kit.expired) {
      if (kit.office) drawer.appendChild(buildWhereSection(kit, L));
    } else {
      const whereSec = buildWhereSection(kit, L);
      const stepsSec = buildStepsSection(kit, L);
      if (kit.lead_with_office) {
        drawer.append(whereSec, stepsSec);
      } else {
        drawer.append(stepsSec, whereSec);
      }

      const papersSec = buildPapersSection(kit, L);
      if (papersSec) drawer.appendChild(papersSec);

      if (kit.what_happens_next && kit.what_happens_next.length) {
        const nextSec = el('section', 'apply-sec');
        nextSec.appendChild(el('h4', null, L.what_happens_next || 'What happens next'));
        const ul = el('ul', 'apply-next');
        for (const item of kit.what_happens_next) ul.appendChild(el('li', null, item));
        nextSec.appendChild(ul);
        drawer.appendChild(nextSec);
      }
    }

    if (kit.confidence_note) {
      drawer.appendChild(el('p', 'apply-confidence conf-' + (kit.confirmed || 'not_confirmed'), kit.confidence_note));
    }
    if (kit.warning) {
      drawer.appendChild(el('p', 'apply-warning', kit.warning));
    }

    if (kit.can_make_letter && kit.letters && kit.letters.length) {
      const letterBtn = el('button', 'apply-make-letter', L.make_letter || 'Make my letter');
      letterBtn.type = 'button';
      letterBtn.setAttribute('aria-expanded', 'false');

      const panel = el('div', 'letter-panel');
      panel.hidden = true;

      const sheets = kit.letters.map((lt, idx) => buildLetterSheet(lt, idx > 0 && lt.lang === 'en', L));
      for (const sh of sheets) panel.appendChild(sh);

      const act = el('div', 'letter-actions');
      const prBtn = el('button', 'letter-print', L.print_letter || 'Print / save PDF');
      prBtn.type = 'button';
      prBtn.onclick = () => printLetterOnly(sheets);

      const waBtn = el('button', 'letter-wa', L.share_whatsapp || 'Share on WhatsApp');
      waBtn.type = 'button';
      waBtn.onclick = () => {
        const combined = kit.letters.map((lt) => lt.plain_text).join('\n\n---\n\n');
        window.open('https://wa.me/?text=' + encodeURIComponent(combined), '_blank', 'noopener');
      };

      act.append(prBtn, waBtn);
      panel.appendChild(act);

      letterBtn.onclick = () => {
        const open = panel.hidden;
        panel.hidden = !open;
        letterBtn.setAttribute('aria-expanded', String(open));
      };

      drawer.append(letterBtn, panel);
    }

    return drawer;
  }

  function enhanceCard(cardEl, bodyEl, cardData) {
    if (!cardData) return;

    if (!cardData.apply_kit) {
      if (cardData.pause_warning) {
        bodyEl.appendChild(el('p', 'apply-pause-note', cardData.pause_warning));
      }
      return;
    }

    const kit = cardData.apply_kit;
    const L = kit.labels || {};
    const drawer = buildDrawer(kit);

    const btn = el('button', 'apply-toggle', L.help_me_apply || 'Help me apply');
    btn.type = 'button';
    btn.setAttribute('aria-expanded', 'false');
    btn.setAttribute('aria-controls', drawer.id);
    btn.onclick = () => {
      const open = drawer.hidden;
      drawer.hidden = !open;
      btn.setAttribute('aria-expanded', String(open));
    };

    const existingGo = bodyEl.querySelector(':scope > a.go');
    const row = el('div', 'apply-row');
    if (existingGo) {
      existingGo.replaceWith(row);
      row.append(existingGo, btn);
    } else {
      row.appendChild(btn);
      bodyEl.appendChild(row);
    }
    row.after(drawer);
  }

  window.ApplyKit = { enhanceCard: enhanceCard };
})();
