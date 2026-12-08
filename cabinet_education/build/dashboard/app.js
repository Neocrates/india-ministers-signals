{
  // ---- The method. These constants are the whole scoring rule; the page draws its tables from them. ----
  const A_SCORE = [['Below secondary', 0], ['Secondary', 25], ['Higher secondary', 40], ['Undergraduate (incomplete)', 55], ['Graduate', 75], ['Postgraduate', 90], ['Doctorate', 100]];
  const A_LABEL = { 'Below secondary': 'Below class 10', 'Secondary': 'Class 10', 'Higher secondary': 'Class 12', 'Undergraduate (incomplete)': 'College, no degree', 'Graduate': 'Graduate', 'Postgraduate': 'Postgraduate', 'Doctorate': 'Doctorate' };
  const TIER = [['T1', 100, 'Premier institution'], ['T2', 60, 'Other recognised college, attended in person'], ['T3', 25, 'Distance, open or correspondence']];
  const Q_ADJ = [['Late', -20, 'Degree taken late, while already in office'], ['Inconsistent', -20, 'Sworn declarations disagree with each other'], ['Disputed', -40, 'Authenticity publicly disputed'], ['False', null, 'A claim found false: credibility is 0']];
  const CAREER = [['None', 0, 'No profession outside politics'], ['Modest', 35, 'A few years, or at local level'], ['Substantial', 70, 'A sustained career with responsibility'], ['Distinguished', 100, 'Nationally recognised in the field']];
  const SCHOLAR = [['Some', 7, 'A few serious books or papers'], ['Substantial', 15, 'A body of serious scholarly work']];
  const DEGREE = ['Graduate', 'Postgraduate', 'Doctorate'];
  const GROUPS = ['Degree and career', 'Degree only', 'Career only', 'Neither'];
  const ERAS = [['1947-64', 1947, 1964], ['1964-77', 1964, 1977], ['1977-91', 1977, 1991], ['1991-2004', 1991, 2004], ['2004-14', 2004, 2014], ['2014-26', 2014, 2027]];
  const BASE = { wA: 35, wQ: 25, wT: 40, oldUniv: true, polCareer: false };
  const PRESETS = { baseline: [35, 25, 40], equal: [1, 1, 1], degree: [50, 30, 20], career: [20, 20, 60], degreeonly: [1, 0, 0], careeronly: [0, 0, 1] };
  const look = (pairs) => Object.fromEntries(pairs.map((p) => [p[0], p[1]]));
  const aOf = look(A_SCORE), tierOf = look(TIER), adjOf = look(Q_ADJ), carOf = look(CAREER), schOf = look(SCHOLAR);

  const settings = (raw) => {
    const p = { ...BASE, ...(raw || {}) };
    const w = [Math.max(0, +p.wA || 0), Math.max(0, +p.wQ || 0), Math.max(0, +p.wT || 0)];
    const s = w[0] + w[1] + w[2];
    return { w: s ? w.map((x) => x / s) : [0, 0, 0], oldUniv: p.oldUniv !== false, polCareer: p.polCareer === true };
  };

  // One minister's three parts, index and gap under the given settings.
  const scoreOne = (p, c) => {
    const level = p.highest_level || '', field = p.career_field || '';
    const A = level in aOf ? aOf[level] : null;
    let tier = p.institution_tier || '';
    if (tier === 'T1' && p.t1_basis === 'pre1960_rule' && !c.oldUniv) tier = 'T2';
    let Q = null;
    if (DEGREE.includes(level) && tier in tierOf) {
      Q = p.credential_integrity === 'False' ? 0
        : Math.max(0, Math.min(100, tierOf[tier] + (p.degree_timing === 'Late' ? adjOf.Late : 0) + (adjOf[p.credential_integrity] || 0)));
    }
    let T = null;
    if ((p.career_level || '') in carOf && field && field !== 'Unknown') {
      let base = carOf[p.career_level];
      if (c.polCareer && field === 'Politics/Activism only') base = Math.max(base, carOf.Modest);
      T = Math.min(100, base + (schOf[p.scholarly_output] || 0));
    }
    let index = null;
    if (A != null && T != null) {
      const parts = [[A, c.w[0]], [Q, c.w[1]], [T, c.w[2]]].filter((x) => x[0] != null);
      const s = parts.reduce((a, x) => a + x[1], 0);
      index = s ? parts.reduce((a, x) => a + x[0] * x[1], 0) / s : null;
    }
    const known = A != null && T != null;
    const worked = p.career_level !== 'None'; // a profession outside politics, whatever the switches say
    const group = !known ? '' : DEGREE.includes(level) ? (worked ? GROUPS[0] : GROUPS[1]) : (worked ? GROUPS[2] : GROUPS[3]);
    return { A, Q, T, index, gap: known ? A - T : null, group };
  };
  const r1 = (v) => (v == null ? null : Math.round(v * 10) / 10);
  const mean = (vals) => { const v = vals.filter((x) => x != null); return v.length ? r1(v.reduce((a, b) => a + b, 0) / v.length) : null; };
  const share = (rows, test) => (rows.length ? r1(100 * rows.filter(test).length / rows.length) : null);
  const summary = (rows) => {
    const g = rows.filter((r) => r.group);
    return {
      n: rows.length, index: mean(rows.map((r) => r.index)), degree: mean(rows.map((r) => r.A)), credibility: mean(rows.map((r) => r.Q)),
      career: mean(rows.map((r) => r.T)), gap: mean(rows.map((r) => r.gap)),
      pct_degree_and_career: share(g, (r) => r.group === GROUPS[0]), pct_degree_only: share(g, (r) => r.group === GROUPS[1]),
      pct_career_only: share(g, (r) => r.group === GROUPS[2]), pct_neither: share(g, (r) => r.group === GROUPS[3]),
      pct_premier: share(rows, (r) => r.tier === 'T1'), pct_politics_only: share(rows, (r) => r.field === 'Politics/Activism only'),
      pct_substantial_plus: share(rows, (r) => r.level === 'Substantial' || r.level === 'Distinguished'),
      pct_flagged: share(rows, (r) => ['Inconsistent', 'Disputed', 'False'].includes(r.integrity)),
    };
  };
  const scoreAll = (people, c) => new Map(people.map((p) => [p.person_id, {
    ...scoreOne(p, c), tier: p.institution_tier === 'T1' && p.t1_basis === 'pre1960_rule' && !c.oldUniv ? 'T2' : p.institution_tier,
    field: p.career_field, level: p.career_level, integrity: p.credential_integrity,
  }]));
  const byYear = (people, stints, c) => {
    const sc = scoreAll(people, c), out = [];
    for (let y = 1948; y <= 2026; y++) {
      const d = y + '-07-01';
      const ids = new Set(stints.filter((s) => s.cabinet_from <= d && d <= (s.cabinet_to || '9999')).map((s) => s.person_id));
      out.push({ year: y, ...summary([...ids].map((i) => sc.get(i)).filter(Boolean)) });
    }
    return out;
  };
  const byGov = (people, stints, c) => {
    const sc = scoreAll(people, c), govs = new Map();
    stints.forEach((s) => { if (!govs.has(s.government)) govs.set(s.government, { pm: s.pm, start: s.gov_start, ids: new Set() }); govs.get(s.government).ids.add(s.person_id); });
    return [...govs].map(([government, g]) => ({ government, pm: g.pm, start_year: +String(g.start).slice(0, 4), ...summary([...g.ids].map((i) => sc.get(i)).filter(Boolean)) }));
  };
  const byEra = (people, c) => {
    const base = settings(BASE);
    return ERAS.map(([era, from, to]) => {
      const ps = people.filter((p) => +p.first_year >= from && +p.first_year < to);
      const s = summary(ps.map((p) => ({ ...scoreOne(p, c) })));
      return { era, people: ps.length, index: s.index, index_baseline: mean(ps.map((p) => scoreOne(p, base).index)), degree: s.degree, credibility: s.credibility, career: s.career, pct_degree_only: s.pct_degree_only };
    });
  };
  const fitLine = (rows) => {
    const pts = rows.filter((r) => r.index != null).map((r) => [r.year, r.index]);
    const n = pts.length; if (n < 2) return [];
    const mx = pts.reduce((s, p) => s + p[0], 0) / n, my = pts.reduce((s, p) => s + p[1], 0) / n;
    const sxx = pts.reduce((s, p) => s + (p[0] - mx) ** 2, 0), sxy = pts.reduce((s, p) => s + (p[0] - mx) * (p[1] - my), 0);
    const slope = sxy / sxx, intercept = my - slope * mx;
    return [{ slope_per_decade: r1(slope * 10), slope, intercept, years: n }];
  };
  if (typeof module !== 'undefined') { module.exports = { settings, scoreOne, byYear, byGov, byEra, fitLine, BASE }; }

  if (typeof dash !== 'undefined') {
    const C = dash.colors;
    const now = () => settings(dash.params());

    dash.calc('scored', {
      title: 'Each minister, scored at the weights set on the page',
      description: 'Degree level, degree credibility and career for each minister, the index at the current weights and switches, and the gap (degree level minus career).',
      inputs: ['people'],
      fn: (people) => { const c = settings(dash.params()); return people.map((p) => { const s = scoreOne(p, c); return { person_id: p.person_id, degree: s.A, credibility: s.Q, career: s.T, index: r1(s.index), gap: s.gap, group: s.group }; }); },
    });
    dash.calc('yearly', {
      title: 'Cabinet on 1 July each year',
      description: 'Mean index and parts, and the degree-by-career split, of Cabinet-rank ministers in office on 1 July of each year, at the current weights and switches.',
      inputs: ['people', 'stints'],
      fn: (people, stints) => byYear(people, stints, settings(dash.params())),
    });
    dash.calc('govs', {
      title: 'Each government',
      description: 'The same means and shares for everyone who held Cabinet rank at any point in each of the 28 governments.',
      inputs: ['people', 'stints'],
      fn: (people, stints) => byGov(people, stints, settings(dash.params())),
    });
    dash.calc('era_table', {
      title: 'By era of first entry',
      description: 'Ministers grouped by the era in which they first reached Cabinet rank, each person counted once. Index at the current settings and at the baseline (35/25/40, both switches as published).',
      inputs: ['people'],
      fn: (people) => byEra(people, settings(dash.params())),
    });
    dash.calc('trend', {
      title: 'Straight-line trend of the index',
      description: 'Least-squares fit of the yearly index (1 July Cabinet) on year, 1948 to 2026, at the current settings.',
      inputs: ['people', 'stints'],
      fn: (people, stints) => fitLine(byYear(people, stints, settings(dash.params()))),
    });

    const fmt = (v) => (v === '' || v == null || isNaN(+v) ? '—' : (+v).toFixed(0));
    const pct = (v) => (v === '' || v == null || isNaN(+v) ? '—' : (+v).toFixed(0) + '%');
    const KEYS = [['index', 'Index'], ['degree', 'Degree level'], ['credibility', 'Degree credibility'], ['career', 'Career']];
    const GCOL = [C[1], C[4] || C[0], C[3], 'var(--cds-chart-muted)'];
    const all = (sel) => document.querySelectorAll(sel);

    // ---- controls: sliders, presets, switches ----
    const sync = () => {
      const p = { ...BASE, ...dash.params() };
      all('.cei input[data-weight]').forEach((el) => { if (document.activeElement !== el) el.value = p[el.dataset.weight]; });
      all('.cei input[data-switch]').forEach((el) => { el.checked = p[el.dataset.switch] === true; });
      all('.cei [data-sw]').forEach((s) => { s.style.background = C[+s.dataset.sw]; });
      all('.cei [data-gsw]').forEach((s) => { s.style.background = GCOL[+s.dataset.gsw]; });
      all('.cei [data-sw-dash]').forEach((s) => { s.style.borderTopColor = C[+s.dataset.swDash]; });
      const c = now(), isBase = Math.abs(c.w[0] - 0.35) < 1e-9 && Math.abs(c.w[1] - 0.25) < 1e-9 && c.oldUniv && !c.polCareer;
      all('.cei [data-when-changed]').forEach((el) => { el.hidden = isBase; });
      all('.cei [data-when-zero]').forEach((el) => { el.hidden = c.w[0] + c.w[1] + c.w[2] > 0; });
    };
    dash.onData(sync);
    all('.cei input[data-weight]').forEach((el) => el.addEventListener('input', () => dash.setParams({ [el.dataset.weight]: Number(el.value) })));
    all('.cei input[data-switch]').forEach((el) => el.addEventListener('change', () => dash.setParams({ [el.dataset.switch]: el.checked })));
    all('.cei button[data-preset]').forEach((b) => b.addEventListener('click', () => { const w = PRESETS[b.dataset.preset]; if (w) dash.setParams({ wA: w[0], wQ: w[1], wT: w[2] }); }));
    all('.cei button[data-reset]').forEach((b) => b.addEventListener('click', () => dash.resetParams()));
    [['w_a', 0], ['w_q', 1], ['w_t', 2]].forEach(([name, i]) => dash.draw(name, (el) => { el.textContent = Math.round(now().w[i] * 100) + '%'; }));

    // ---- the method's tables, drawn from the constants above ----
    const ladder = (name, rows) => dash.draw(name, (el) => {
      el.replaceChildren(...rows.map(([label, pts]) => {
        const li = document.createElement('li'), a = document.createElement('span'), b = document.createElement('span');
        a.textContent = label; b.className = 'num'; b.textContent = pts; li.append(a, b); return li;
      }));
    });
    const signed = (n) => (n > 0 ? '+' : '−') + Math.abs(n);
    ladder('ladder_a', A_SCORE.map(([k, v]) => [A_LABEL[k], v]));
    ladder('ladder_q', [...TIER.map(([, v, l]) => [l, v]), ...Q_ADJ.map(([, v, l]) => [l, v == null ? '0' : signed(v)])]);
    ladder('ladder_t', [...CAREER.map(([, v, l]) => [l, v]), ...SCHOLAR.map(([, v, l]) => [l, signed(v)])]);

    // ---- single figures ----
    const one = (name, src, field, where, f) => dash.draw(name, (el) => {
      const d = dash.data(src);
      const r = d.status === 'ok' && d.data ? d.data.find(where) : null;
      el.classList.toggle('dash-skeleton', d.status === 'loading');
      el.textContent = r ? (f || fmt)(r[field]) : '—';
    });
    const y0 = (r) => r.year === 1950, y1 = (r) => r.year === 2026;
    [['index', fmt], ['degree', fmt], ['credibility', fmt], ['career', fmt], ['pct_degree_only', pct], ['gap', fmt]].forEach(([f, ff]) => {
      one('k_' + f, 'yearly', f, y1, ff); one('k0_' + f, 'yearly', f, y0, ff);
      one('l_' + f, 'yearly', f, y1, ff); one('l0_' + f, 'yearly', f, y0, ff);
    });
    dash.draw('slope', (el) => {
      const d = dash.data('trend'), v = d.status === 'ok' && d.data && d.data[0] ? d.data[0].slope_per_decade : null;
      el.textContent = v == null ? '—' : (v > 0 ? '+' : '−') + Math.abs(v).toFixed(1);
    });

    // ---- chart helpers ----
    function tipAt(box, nodes, x, y) {
      let t = box.querySelector('.tip');
      if (!t) { t = document.createElement('div'); t.className = 'tip'; box.appendChild(t); }
      t.replaceChildren(...nodes); t.hidden = false;
      t.style.left = Math.max(0, Math.min(box.clientWidth - t.offsetWidth, x + 14)) + 'px';
      t.style.top = Math.max(0, y - 10) + 'px';
    }
    const hideTip = (box) => { const t = box.querySelector('.tip'); if (t) t.hidden = true; };
    function line(label, val, color) {
      const r = document.createElement('div'); r.className = 'row';
      const k = document.createElement('span'); k.className = 'k';
      if (color) { const s = document.createElement('i'); s.className = 'sw'; s.style.background = color; k.appendChild(s); }
      k.appendChild(document.createTextNode(label));
      const v = document.createElement('span'); v.textContent = val; r.append(k, v); return r;
    }
    const head = (text) => { const b = document.createElement('b'); b.textContent = text; return b; };
    function ready(el, d, what) {
      if (d.status === 'ok' && d.data && d.data.length) return true;
      el.replaceChildren();
      if (d.status === 'error') { const p = document.createElement('p'); p.className = 'sub'; p.textContent = 'Could not load ' + what + '.'; el.appendChild(p); }
      else el.textContent = '—';
      return false;
    }

    // ---- trend ----
    dash.draw('trend', (el) => {
      const d = dash.data('yearly');
      if (!ready(el, d, 'the yearly series')) return;
      const rows = d.data;
      el.replaceChildren();
      const W = el.clientWidth, narrow = W < 560, H = narrow ? 300 : 380;
      const m = { l: 34, r: narrow ? 12 : 150, t: 22, b: 26 };
      const x = d3.scaleLinear([1948, 2026], [m.l, W - m.r]), y = d3.scaleLinear([0, 100], [H - m.b, m.t]);
      const svg = d3.select(el).append('svg').attr('height', H).attr('role', 'img')
        .attr('aria-label', 'Line chart, 1948 to 2026, of the index and its three parts for the Cabinet in office on 1 July each year.');
      svg.append('g').selectAll('line').data([0, 25, 50, 75, 100]).join('line').attr('x1', m.l).attr('x2', W - m.r).attr('y1', y).attr('y2', y).style('stroke', 'var(--cds-chart-grid)');
      svg.append('g').selectAll('text').data([0, 25, 50, 75, 100]).join('text').attr('x', m.l - 6).attr('y', (v) => y(v) + 4).attr('text-anchor', 'end').text((v) => v);
      const ticks = narrow ? [1950, 1970, 1990, 2010] : [1950, 1960, 1970, 1980, 1990, 2000, 2010, 2020];
      svg.append('g').selectAll('text').data(ticks).join('text').attr('x', x).attr('y', H - 6).attr('text-anchor', 'middle').text((v) => v);
      const eras = [[1964, 'Shastri'], [1977, 'Janata'], [1991, 'Rao'], [2004, 'Manmohan'], [2014, 'Modi']];
      const eg = svg.append('g');
      eg.selectAll('line').data(eras).join('line').attr('x1', (e) => x(e[0])).attr('x2', (e) => x(e[0])).attr('y1', m.t - 4).attr('y2', H - m.b).style('stroke', 'var(--cds-chart-reference)').style('stroke-dasharray', '3 4');
      if (!narrow) eg.selectAll('text').data(eras).join('text').attr('x', (e) => x(e[0]) + 4).attr('y', m.t - 8).text((e) => e[1]);
      KEYS.forEach(([k], i) => {
        svg.append('path').datum(rows.filter((r) => r[k] != null)).attr('fill', 'none').style('stroke', C[i]).attr('stroke-width', i === 0 ? 3.5 : 2).attr('stroke-linejoin', 'round')
          .attr('d', d3.line().x((r) => x(r.year)).y((r) => y(r[k])));
      });
      const tr = dash.data('trend');
      if (tr.status === 'ok' && tr.data && tr.data[0]) {
        const f = tr.data[0];
        svg.append('line').attr('x1', x(1948)).attr('x2', x(2026)).attr('y1', y(f.intercept + f.slope * 1948)).attr('y2', y(f.intercept + f.slope * 2026))
          .style('stroke', C[0]).attr('stroke-width', 2.5).attr('stroke-dasharray', '1 6').attr('stroke-linecap', 'round');
      }
      if (!narrow) {
        const last = rows[rows.length - 1];
        const ends = KEYS.filter(([k]) => last[k] != null).map(([k, lab]) => ({ y: y(last[k]), lab: lab + ' ' + fmt(last[k]) })).sort((a, b) => a.y - b.y);
        for (let j = 1; j < ends.length; j++) if (ends[j].y - ends[j - 1].y < 15) ends[j].y = ends[j - 1].y + 15;
        svg.append('g').selectAll('text').data(ends).join('text').attr('class', 'lbl').attr('x', W - m.r + 8).attr('y', (e) => e.y + 4).text((e) => e.lab);
      }
      const cross = svg.append('line').attr('y1', m.t).attr('y2', H - m.b).style('stroke', 'var(--cds-chart-axis)').attr('visibility', 'hidden');
      const dots = svg.append('g');
      svg.append('rect').attr('x', m.l).attr('y', m.t).attr('width', Math.max(0, W - m.l - m.r)).attr('height', H - m.t - m.b).attr('fill', 'transparent')
        .on('pointermove', (ev) => {
          const [px, py] = d3.pointer(ev, el);
          const yr = Math.round(x.invert(px)), r = rows.find((q) => q.year === yr); if (!r) return;
          cross.attr('x1', x(yr)).attr('x2', x(yr)).attr('visibility', 'visible');
          dots.selectAll('circle').data(KEYS.map(([k], i) => ({ k, i })).filter((q) => r[q.k] != null)).join('circle').attr('cx', x(yr)).attr('cy', (q) => y(r[q.k])).attr('r', 4.5)
            .style('fill', (q) => C[q.i]).style('stroke', 'var(--color-panel)').attr('stroke-width', 2);
          tipAt(el, [head('1 July ' + yr + ' · ' + r.n + ' ministers'), ...KEYS.map(([k, lab], i) => line(lab, fmt(r[k]), C[i])), line('Degree, no career', pct(r.pct_degree_only))], px, py);
        })
        .on('pointerleave', () => { cross.attr('visibility', 'hidden'); dots.selectAll('circle').remove(); hideTip(el); });
    });

    // ---- degree x career, by government ----
    const GF = ['pct_degree_and_career', 'pct_degree_only', 'pct_career_only', 'pct_neither'];
    const GL = ['Degree and a career', 'Degree, no career', 'Career, no degree', 'Neither'];
    dash.draw('split', (el) => {
      const d = dash.data('govs');
      if (!ready(el, d, 'the government table')) return;
      const rows = d.data;
      el.replaceChildren();
      const W = el.clientWidth, narrow = W < 560, rh = 22;
      const short = (s) => (narrow ? s.replace(/\s*\(.*\)$/, '') : s);
      const m = { l: narrow ? 104 : 176, r: 44, t: 18, b: 22 }, H = m.t + m.b + rows.length * rh;
      const x = d3.scaleLinear([0, 100], [m.l, W - m.r]), y = (i) => m.t + i * rh;
      const svg = d3.select(el).append('svg').attr('height', H).attr('role', 'img')
        .attr('aria-label', 'For each of 28 governments, the share of Cabinet ministers with a degree and a career, a degree and no career, a career and no degree, or neither.');
      svg.append('g').selectAll('text').data([0, 25, 50, 75, 100]).join('text').attr('x', x).attr('y', H - 6).attr('text-anchor', 'middle').text((v) => v + '%');
      const g = svg.append('g').selectAll('g').data(rows).join('g');
      g.append('text').attr('class', 'lbl').attr('x', m.l - 10).attr('y', (_, i) => y(i) + rh / 2 + 4).attr('text-anchor', 'end').text((r) => short(r.government));
      g.each(function (r, i) {
        let acc = 0;
        GF.forEach((f, j) => {
          const v = r[f] || 0;
          d3.select(this).append('rect').attr('x', x(acc) + 1).attr('width', Math.max(0, x(acc + v) - x(acc) - 2)).attr('y', y(i) + 3).attr('height', rh - 6).attr('rx', 2).style('fill', GCOL[j]);
          acc += v;
        });
      });
      g.append('text').attr('x', W - m.r + 6).attr('y', (_, i) => y(i) + rh / 2 + 4).style('font-variant-numeric', 'tabular-nums').text((r) => pct(r.pct_degree_only));
      g.append('rect').attr('x', 0).attr('width', W).attr('y', (_, i) => y(i)).attr('height', rh).attr('fill', 'transparent')
        .on('pointermove', (ev, r) => { const [px, py] = d3.pointer(ev, el); tipAt(el, [head(r.government), line('Ministers', r.n), ...GF.map((f, j) => line(GL[j], pct(r[f]), GCOL[j]))], px, py); })
        .on('pointerleave', () => hideTip(el));
    });

    // ---- gap in points, by government ----
    dash.draw('dumbbell', (el) => {
      const d = dash.data('govs');
      if (!ready(el, d, 'the government table')) return;
      const rows = d.data;
      el.replaceChildren();
      const W = el.clientWidth, narrow = W < 560, rh = 22;
      const short = (s) => (narrow ? s.replace(/\s*\(.*\)$/, '') : s);
      const m = { l: narrow ? 104 : 176, r: 44, t: 18, b: 22 }, H = m.t + m.b + rows.length * rh;
      const x = d3.scaleLinear([0, 100], [m.l, W - m.r]), y = (i) => m.t + i * rh + rh / 2;
      const svg = d3.select(el).append('svg').attr('height', H).attr('role', 'img')
        .attr('aria-label', 'For each of 28 governments, mean degree level and mean career score, and the gap between them in points.');
      svg.append('g').selectAll('line').data([0, 25, 50, 75, 100]).join('line').attr('x1', x).attr('x2', x).attr('y1', m.t - 4).attr('y2', H - m.b).style('stroke', 'var(--cds-chart-grid)');
      svg.append('g').selectAll('text').data([0, 25, 50, 75, 100]).join('text').attr('x', x).attr('y', H - 6).attr('text-anchor', 'middle').text((v) => v);
      svg.append('text').attr('x', W - m.r + 6).attr('y', m.t - 6).text('Gap');
      const g = svg.append('g').selectAll('g').data(rows).join('g');
      g.append('text').attr('class', 'lbl').attr('x', m.l - 10).attr('y', (_, i) => y(i) + 4).attr('text-anchor', 'end').text((r) => short(r.government));
      g.append('line').attr('x1', (r) => x(Math.min(r.degree, r.career))).attr('x2', (r) => x(Math.max(r.degree, r.career))).attr('y1', (_, i) => y(i)).attr('y2', (_, i) => y(i))
        .style('stroke', 'var(--cds-chart-muted)').attr('stroke-width', 3).attr('stroke-linecap', 'round');
      g.append('circle').attr('cx', (r) => x(r.career)).attr('cy', (_, i) => y(i)).attr('r', 5.5).style('fill', C[3]).style('stroke', 'var(--color-panel)').attr('stroke-width', 2);
      g.append('circle').attr('cx', (r) => x(r.degree)).attr('cy', (_, i) => y(i)).attr('r', 5.5).style('fill', C[1]).style('stroke', 'var(--color-panel)').attr('stroke-width', 2);
      g.append('text').attr('x', W - m.r + 6).attr('y', (_, i) => y(i) + 4).style('font-variant-numeric', 'tabular-nums').text((r) => fmt(r.gap));
      g.append('rect').attr('x', 0).attr('width', W).attr('y', (_, i) => y(i) - rh / 2).attr('height', rh).attr('fill', 'transparent')
        .on('pointermove', (ev, r) => { const [px, py] = d3.pointer(ev, el); tipAt(el, [head(r.government), line('Ministers', r.n), line('Degree level', fmt(r.degree), C[1]), line('Career', fmt(r.career), C[3]), line('Gap', fmt(r.gap)), line('Index', fmt(r.index), C[0])], px, py); })
        .on('pointerleave', () => hideTip(el));
    });

    // ---- small multiples ----
    const multi = (name, field, label) => dash.draw(name, (el) => {
      const d = dash.data('govs');
      if (!ready(el, d, 'the government table')) return;
      const rows = d.data.map((r) => ({ g: r.government, yr: r.start_year, v: r[field] })).filter((r) => r.v != null);
      el.replaceChildren();
      const W = el.clientWidth, H = 180, m = { l: 34, r: 40, t: 12, b: 22 };
      const x = d3.scaleLinear([1947, 2026], [m.l, W - m.r]), y = d3.scaleLinear([0, 100], [H - m.b, m.t]);
      const svg = d3.select(el).append('svg').attr('height', H).attr('role', 'img').attr('aria-label', label + ', share of Cabinet ministers by government, 1947 to 2024.');
      svg.append('g').selectAll('line').data([0, 50, 100]).join('line').attr('x1', m.l).attr('x2', W - m.r).attr('y1', y).attr('y2', y).style('stroke', 'var(--cds-chart-grid)');
      svg.append('g').selectAll('text').data([0, 50, 100]).join('text').attr('x', m.l - 6).attr('y', (v) => y(v) + 4).attr('text-anchor', 'end').text((v) => v + '%');
      svg.append('g').selectAll('text').data([1950, 1990, 2020]).join('text').attr('x', x).attr('y', H - 4).attr('text-anchor', 'middle').text((v) => v);
      svg.append('path').datum(rows).attr('fill', 'none').style('stroke', C[0]).attr('stroke-width', 2).attr('d', d3.line().x((r) => x(r.yr)).y((r) => y(r.v)));
      svg.append('g').selectAll('circle').data(rows).join('circle').attr('cx', (r) => x(r.yr)).attr('cy', (r) => y(r.v)).attr('r', 3.5).style('fill', C[0]).style('stroke', 'var(--color-panel)').attr('stroke-width', 1.5);
      const last = rows[rows.length - 1], first = rows[0];
      svg.append('text').attr('class', 'lbl').attr('x', x(last.yr) + 7).attr('y', y(last.v) + 4).text(pct(last.v));
      svg.append('text').attr('class', 'lbl').attr('x', x(first.yr)).attr('y', y(first.v) + (first.v > 85 ? 16 : -8)).text(pct(first.v));
      svg.append('g').selectAll('rect').data(rows).join('rect').attr('x', (r) => x(r.yr) - 7).attr('width', 14).attr('y', m.t).attr('height', H - m.t - m.b).attr('fill', 'transparent')
        .on('pointermove', (ev, r) => { const [px, py] = d3.pointer(ev, el); tipAt(el, [head(r.g), line(label, pct(r.v))], px, py); })
        .on('pointerleave', () => hideTip(el));
    });
    multi('m_t1', 'pct_premier', 'Premier institution');
    multi('m_pol', 'pct_politics_only', 'No outside profession');
    multi('m_sub', 'pct_substantial_plus', 'Substantial or distinguished');
    multi('m_int', 'pct_flagged', 'Credential flagged');

    // ---- era table ----
    dash.draw('eras', (tb) => {
      const d = dash.data('era_table');
      tb.replaceChildren();
      if (d.status !== 'ok' || !d.data) return;
      d.data.forEach((r) => {
        const tr = document.createElement('tr'); tr.dataset.key = r.era;
        [r.era.replace('-', '–'), r.people, fmt(r.index), fmt(r.index_baseline), fmt(r.degree), fmt(r.credibility), fmt(r.career), pct(r.pct_degree_only)]
          .forEach((v, i) => { const td = document.createElement('td'); td.textContent = v; if (i) td.className = 'n'; tr.appendChild(td); });
        tb.appendChild(tr);
      });
    });

    // ---- people table ----
    dash.draw('people', (tb) => {
      const d = dash.data('people'), s = dash.data('scored');
      tb.replaceChildren();
      if (d.status !== 'ok' || s.status !== 'ok' || !s.data) return;
      const sc = new Map(s.data.map((r) => [r.person_id, r]));
      const q = [...all('#people-q')].map((e) => e.value).join(' ').trim().toLowerCase();
      const sort = [...all('#people-sort')].map((e) => e.value)[0] || 'desc';
      const v = (r, k) => { const x = sc.get(r.person_id); return x && x[k] != null ? x[k] : null; };
      const by = {
        desc: (a, b) => (v(b, 'index') ?? -1) - (v(a, 'index') ?? -1), asc: (a, b) => (v(a, 'index') ?? 999) - (v(b, 'index') ?? 999),
        gap: (a, b) => (v(b, 'gap') ?? -999) - (v(a, 'gap') ?? -999), name: (a, b) => a.name.localeCompare(b.name),
      };
      d.data.filter((r) => !q || [r.name, r.career_field, r.career_detail, r.governments].join(' ').toLowerCase().includes(q)).sort(by[sort] || by.desc).forEach((r) => {
        const tr = document.createElement('tr'); tr.dataset.key = r.person_id;
        const tier = { T1: 'Premier', T2: 'Regular', T3: 'Distance' }[r.institution_tier] || '';
        [[r.name, ''], [A_LABEL[r.highest_level] || r.highest_level, ''], [tier, 'hide-sm'], [r.career_field, 'hide-sm'], [r.career_level, ''],
          [fmt(v(r, 'degree')), 'n hide-sm'], [fmt(v(r, 'credibility')), 'n hide-sm'], [fmt(v(r, 'career')), 'n hide-sm'], [fmt(v(r, 'gap')), 'n'], [fmt(v(r, 'index')), 'n']]
          .forEach(([val, c], i) => { const td = document.createElement('td'); td.textContent = val || '—'; if (c) td.className = c; if (i === 0 && r.governments) td.title = r.governments; if (i === 4 && r.career_detail) td.title = r.career_detail; tr.appendChild(td); });
        tb.appendChild(tr);
      });
    });
    all('#people-q').forEach((e) => e.addEventListener('input', () => dash.draw('people')));
    all('#people-sort').forEach((e) => e.addEventListener('change', () => dash.draw('people')));
  }
}
