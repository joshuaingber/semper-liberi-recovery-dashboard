/* Semper Liberi dashboard: inline SVG, no libraries. Reads the payload `D`
   injected by build.py: D.T (aggregate tables), D.ctx (public context), D.geo. */
(function () {
  'use strict';
  const T = D.T, $ = (id) => document.getElementById(id);
  const S = 'S';
  const isNum = (v) => typeof v === 'number';
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const fmt = (v, unit) => v === S ? 'Hidden' : v === null || v === undefined ? '—'
    : unit === '%' ? v.toFixed(0) + '%' : Math.round(v).toLocaleString('en-US');
  const col = (t, name) => t.columns.indexOf(name);
  const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  const monthName = (k) => { const [y, m] = k.split('-'); return MON[+m - 1] + ' ' + y; };
  let uid = 0;
  const draws = [];
  const widthOf = (el) => Math.max(300, Math.round(el.clientWidth || 620));
  const draw = (fn) => { draws.push(fn); fn(); };

  const HATCH = (id) => `<defs><pattern id="${id}" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="6" height="6" fill="var(--hatch-bg)"/><line x1="0" y1="0" x2="0" y2="6" stroke="var(--hatch)" stroke-width="2"/></pattern></defs>`;

  // ── Data table + download link under every chart ──────────────────────────
  function dtable(name, t, head) {
    const box = $('d-' + name);
    if (!box) return;
    const cols = head || t.columns;
    const rows = t.rows.map((r) => '<tr>' + r.map((v) => `<td>${v === S ? 'S' : esc(v)}</td>`).join('') + '</tr>').join('');
    box.innerHTML = `<details class="dt"><summary>${esc(box.dataset.label || 'Data table')}<span class="sr-only">: ${esc(t.title)}</span></summary>` +
      `<div class="tscroll"><table><caption class="sr-only">${esc(t.title)}</caption><thead><tr>${cols.map((c) => `<th scope="col">${esc(c)}</th>`).join('')}</tr></thead><tbody>${rows}</tbody></table></div>` +
      `<p class="src">S = hidden (1 to 10 people, or would reveal such a count). <a href="data/${name}.csv">Download ${esc(t.title)} (CSV)</a></p></details>`;
  }

  // ── Line chart. series: [{name, cls, vals:[number|S|null]}], x: labels ─────
  function lineChart(id, x, series, o) {
    const el0 = $(id), W = widthOf(el0), H = W < 520 ? 240 : 280, m = { l: 40, r: o.dots ? 30 : (W < 520 ? 92 : 120), t: 16, b: 28 };
    const iw = W - m.l - m.r, ih = H - m.t - m.b;
    const all = series.flatMap((s) => s.vals.filter(isNum)).concat(o.extra || []);
    const ymax = o.ymax || Math.ceil(Math.max(...all) / (o.step || 10)) * (o.step || 10);
    const ymin = o.ymin || 0;
    const X = (i) => m.l + (x.length === 1 ? iw / 2 : (i / (x.length - 1)) * iw);
    const Y = (v) => m.t + ih - ((v - ymin) / (ymax - ymin)) * ih;
    const hid = 'h' + (++uid);
    let g = HATCH(hid);
    const ticks = o.ticks || [0, 1, 2, 3, 4].map((k) => ymin + (k * (ymax - ymin)) / 4);
    ticks.forEach((v) => { g += `<line class="grid" x1="${m.l}" x2="${m.l + iw}" y1="${Y(v)}" y2="${Y(v)}"/><text x="${m.l - 6}" y="${Y(v) + 4}" text-anchor="end">${v}${o.pct ? '%' : ''}</text>`; });
    // x ticks: label first entry of each year (or every point if few)
    let lastX = -1e9;
    x.forEach((lab, i) => {
      const yr = String(lab).slice(0, 4);
      const first = i === 0 || String(x[i - 1]).slice(0, 4) !== yr;
      if (!o.xAll && first && X(i) - lastX < 36) return;
      if (o.xAll || (first && /^\d{4}/.test(lab))) lastX = X(i);
      if (o.xAll || (first && /^\d{4}/.test(lab))) g += `<text x="${X(i)}" y="${H - 6}" text-anchor="${o.xAll ? 'middle' : 'start'}">${o.xAll ? esc(lab) : yr}</text>`;
    });
    // suppressed spans (first series)
    if (o.supBand) {
      const v = series[0].vals; let i = 0;
      while (i < v.length) {
        if (v[i] === S) { let j = i; while (j + 1 < v.length && v[j + 1] === S) j++;
          const x0 = X(Math.max(i - 0.5, 0)), x1 = X(Math.min(j + 0.5, v.length - 1));
          g += `<rect x="${x0}" y="${m.t}" width="${Math.max(x1 - x0, 3)}" height="${ih}" fill="url(#${hid})" opacity=".85"/>`;
          if (j - i > 3) g += `<text x="${(x0 + x1) / 2}" y="${m.t + 14}" text-anchor="middle" class="lab">Hidden</text>`;
          i = j + 1; } else i++;
      }
    }
    (o.refLines || []).forEach((r) => { g += `<path class="cap" d="${r.vals.map((v, i) => (i ? 'L' : 'M') + X(i) + ',' + Y(v)).join('')}"/>`;
      g += `<text x="${X(r.vals.length - 1) + 6}" y="${Y(r.vals[r.vals.length - 1]) - 6}">${esc(r.name)}</text>`; });
    const ends = [];
    series.forEach((s) => {
      let d = '', pen = false, last = -1;
      s.vals.forEach((v, i) => { if (isNum(v)) { d += (pen ? 'L' : 'M') + X(i).toFixed(1) + ',' + Y(v).toFixed(1); pen = true; last = i; } else pen = false; });
      g += `<path class="${s.cls || 'ln'}" d="${d}"/>`;
      if (o.isoDots) s.vals.forEach((v, i) => { if (isNum(v) && !isNum(s.vals[i - 1]) && !isNum(s.vals[i + 1])) g += `<circle class="dot" cx="${X(i)}" cy="${Y(v)}" r="3.5"/>`; });
      if (o.dots) s.vals.forEach((v, i) => { if (isNum(v)) g += `<circle class="dot" cx="${X(i)}" cy="${Y(v)}" r="4"/><text class="lab" x="${X(i)}" y="${Y(v) - 10}" text-anchor="middle">${v.toFixed(0)}${o.pct ? '%' : ''}</text>`; });
      if (last >= 0 && !o.dots) ends.push({ y: Y(s.vals[last]), x: X(last), t: `${s.name} ${s.vals[last].toFixed(o.dec || 0)}${o.pct ? '%' : ''}` });
    });
    ends.sort((a, b) => a.y - b.y);
    for (let k = 1; k < ends.length; k++) if (ends[k].y - ends[k - 1].y < 14) ends[k].y = ends[k - 1].y + 14;
    ends.forEach((e) => { g += `<text class="lab" x="${e.x + 6}" y="${e.y + 4}">${esc(e.t)}</text>`; });
    const el = $(id);
    el.innerHTML = `<svg viewBox="0 0 ${W} ${H}" aria-hidden="true">${g}</svg>`;
    el.setAttribute('aria-label', o.label);
  }

  // ── Horizontal bars (HTML) ────────────────────────────────────────────────
  function bars(id, title, rows, unit, wide) {
    const max = Math.max(...rows.map((r) => (isNum(r[1]) ? r[1] : 0)), 1);
    const top = unit === '%' ? 100 : max;
    $(id).innerHTML = rows.map(([lab, v]) =>
      `<div class="brow${wide ? ' ' + wide : ''}"><span class="bname">${esc(lab)}</span>` +
      `<span class="btrack">${isNum(v) ? `<i class="sf" style="width:${(v / top) * 100}%"></i>` : '<i class="hatchfill" style="width:8%"></i>'}</span>` +
      `<span class="bval">${fmt(v, unit)}</span></div>`).join('');
    $(id).setAttribute('role', 'img');
    $(id).setAttribute('aria-label', title + ': ' + rows.map(([l, v]) => `${l} ${fmt(v, unit)}`).join('; '));
  }

  // ── Masthead ──────────────────────────────────────────────────────────────
  const G = D.geo;
  $('sil').setAttribute('viewBox', `0 0 ${G.W} ${G.H}`);
  $('sil').innerHTML = Object.entries(G.paths).map(([f, p]) => `<path d="${p}" class="${f === '54003' ? 'hot' : ''}"/>`).join('');
  const K = Object.fromEntries(T.kpis.rows.map((r) => [r[0], r]));
  const kv = (k) => K[k][1];
  $('thesis').innerHTML = `In this synthetic example, <strong>${fmt(kv('Residents served since opening'))} people</strong> have lived in the village since it opened. ` +
    `<strong>${fmt(kv('Graduated'), '%')}</strong> of those who left had graduated, and <strong>${fmt(kv('Employed at day 90'), '%')}</strong> of residents still there at day 90 had a job.`;
  $('stamp-built').textContent = D.built;
  $('asof').textContent = monthName(D.meta.as_of);
  $('cdcasof').textContent = D.ctx.asOf;

  // ── Tiles ─────────────────────────────────────────────────────────────────
  $('tiles').innerHTML = T.kpis.rows.map(([m, v, u, basis]) =>
    `<div><dt>${esc(m)}<span class="basis">${esc(basis)}</span></dt><dd>${fmt(v, u)}${u === 'days' ? '<small>days</small>' : ''}</dd></div>`).join('');

  // ── Phase funnel ──────────────────────────────────────────────────────────
  (function () {
    const t = T.phases, top = t.rows[0][2];
    $('c-phase').innerHTML = t.rows.map(([p, name, ent, mv, left, here]) => {
      const seg = (v, cls, lab) => isNum(v) && v > 0 && isNum(ent) ? `<i class="${cls}" style="width:${(v / ent) * 100}%" title="${lab}: ${v}">${v / ent > 0.08 ? v : ''}</i>` : '';
      const hid = [mv, left, here].some((v) => v === S);
      return `<div class="frow"><div class="fhead"><b>Phase ${p}: ${esc(name)}</b><span class="mono">${fmt(ent)} entered</span></div>` +
        `<div class="btrack" style="width:${isNum(ent) ? (ent / top) * 100 : 10}%">${seg(mv, 'g1', 'Moved on')}${seg(left, 'g3', 'Left')}${seg(here, 'g2', 'Still in phase')}${hid ? '<i class="hatchfill" style="flex:1"></i>' : ''}</div></div>`;
    }).join('');
    $('c-phase').setAttribute('aria-label', 'Movement through phases. ' + t.rows.map(([p, n, e, mv, l, h]) =>
      `Phase ${p}, ${n}: ${fmt(e)} entered, ${fmt(mv)} moved on, ${fmt(l)} left, ${fmt(h)} still in phase`).join('. ') + '.');
    dtable('phases', t);
  })();

  // ── Hero: the first year, day by day (retention + employment) ──────────
  (function () {
    const rt = T.retention, et = T.employment;
    const dayOf = (lab) => (/intake/i.test(lab) ? 0 : +String(lab).replace(/\D/g, ''));
    const ret = rt.rows.map((r) => [+r[0], r[1]]).filter((r) => isNum(r[1]));
    const emp = et.rows.map((r) => [dayOf(r[0]), r[1]]).filter((r) => isNum(r[1]));
    const el = $('c-hero');
    let first = true;
    draw(function () {
      const W = widthOf(el), narrow = W < 640, H = narrow ? 300 : 400;
      const m = { l: narrow ? 34 : 44, r: narrow ? 14 : 150, t: 30, b: 34 };
      const dmax = Math.max(365, ...ret.map((r) => r[0]));
      const X = (d) => m.l + (d / dmax) * (W - m.l - m.r), Y = (v) => m.t + (1 - v / 100) * (H - m.t - m.b);
      const path = (pts) => pts.map(([d, v], i) => (i ? 'L' : 'M') + X(d).toFixed(1) + ',' + Y(v).toFixed(1)).join('');
      let g = '';
      [0, 25, 50, 75, 100].forEach((v) => { g += `<line class="grid" x1="${m.l}" x2="${W - m.r}" y1="${Y(v)}" y2="${Y(v)}"/><text x="${m.l - 8}" y="${Y(v) + 4}" text-anchor="end">${v}%</text>`; });
      const miles = narrow ? [30, 90, 180, 365] : [30, 90, 180, 270, 365];
      if (!narrow) g += `<text class="mile-lab" x="${X(0)}" y="${H - 8}" text-anchor="middle">Day 0</text>`;
      miles.forEach((d) => { g += `<line class="mile" x1="${X(d)}" x2="${X(d)}" y1="${m.t - 8}" y2="${H - m.b}"/><text class="mile-lab" x="${X(d)}" y="${H - 8}" text-anchor="${d === 365 ? 'end' : 'middle'}">Day ${d}</text>`; });
      g += `<path class="area${first ? ' fade' : ''}" d="${path(ret)}L${X(ret[ret.length - 1][0])},${Y(0)}L${X(0)},${Y(0)}Z"/>`;
      g += `<path class="ret${first ? ' draw' : ''}" d="${path(ret)}"/>`;
      g += `<path class="emp${first ? ' draw' : ''}" d="${path(emp)}"/>`;
      const fade = first ? ' fade' : '';
      ret.forEach(([d, v]) => { if (d > 0 && miles.includes(d)) g += `<circle class="retdot${fade}" cx="${X(d)}" cy="${Y(v)}" r="6"/><text class="val r${fade}" x="${X(d) - 6}" y="${Y(v) + 26}" text-anchor="${d === 365 ? 'end' : 'middle'}">${v.toFixed(0)}%</text>`; });
      emp.forEach(([d, v]) => { g += `<circle class="empdot${fade}" cx="${X(d)}" cy="${Y(v)}" r="6"/><text class="val e${fade}" x="${X(d) + (d === 0 ? 12 : 0)}" y="${Y(v) + (d === 0 ? 26 : -14)}" text-anchor="${d === 0 ? 'start' : 'middle'}">${v.toFixed(0)}%</text>`; });
      if (!narrow) {
        const lr = ret[ret.length - 1], le = emp[emp.length - 1];
        g += `<text class="name r${fade}" x="${X(lr[0]) + 14}" y="${Y(lr[1]) + 6}">Still on course</text>`;
        g += `<text class="name e${fade}" x="${X(le[0]) + 16}" y="${Y(le[1]) + 6}">Employed</text>`;
      }
      el.innerHTML = `<svg viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" aria-hidden="true">${g}</svg>`;
      el.closest('.hero').classList.toggle('narrow', narrow);
      if (first) el.querySelectorAll('.draw').forEach((p) => p.style.setProperty('--len', Math.ceil(p.getTotalLength())));
      first = false;
    });
    el.setAttribute('aria-label', 'Still on course, by day in residence: ' + rt.rows.map((r) => `day ${r[0]} ${fmt(r[1], '%')}`).join(', ') +
      '. Employed, among residents still in the village: ' + et.rows.map((r) => `${r[0]} ${fmt(r[1], '%')}`).join(', ') + '.');
    dtable('retention', rt);
    dtable('employment', et);
  })();

  // ── GPRA dumbbell ─────────────────────────────────────────────────────────
  (function () {
    const t = T.gpra;
    draw(function () {
    const W = widthOf($('c-gpra')), rowH = 62, H = t.rows.length * rowH + 30, x0 = 30, x1 = W - 40;
    const X = (v) => x0 + (v / 100) * (x1 - x0);
    let g = '';
    [0, 25, 50, 75, 100].forEach((v) => { g += `<line class="grid" x1="${X(v)}" x2="${X(v)}" y1="0" y2="${H - 20}"/><text x="${X(v)}" y="${H - 4}" text-anchor="middle">${v}%</text>`; });
    t.rows.forEach(([lab, a, b, better], i) => {
      const y = i * rowH + 34;
      g += `<text class="rowlab" x="${x0}" y="${y - 14}">${esc(lab)}</text>`;
      if (isNum(a) && isNum(b)) {
        const good = better === 'higher' ? b > a : b < a;
        g += `<line class="conn" x1="${X(a)}" x2="${X(b)}" y1="${y}" y2="${y}"/><circle class="d0" cx="${X(a)}" cy="${y}" r="6"/><circle class="d1" cx="${X(b)}" cy="${y}" r="7"/>`;
        const right = b > a;
        g += `<text x="${X(a) + (right ? -10 : 10)}" y="${y + 4}" text-anchor="${right ? 'end' : 'start'}">${a.toFixed(0)}%</text>`;
        g += `<text class="lab" x="${X(b) + (right ? 12 : -12)}" y="${y + 4}" text-anchor="${right ? 'start' : 'end'}">${b.toFixed(0)}%${good ? '' : ' (worse)'}</text>`;
      } else g += `<text x="${x0}" y="${y + 4}">Hidden</text>`;
    });
    $('c-gpra').innerHTML = `<svg viewBox="0 0 ${W} ${H}" aria-hidden="true">${g}</svg>`;
    });
    $('c-gpra').setAttribute('aria-label', 'At intake and six months later: ' + t.rows.map(([l, a, b]) => `${l}: ${fmt(a, '%')} at intake, ${fmt(b, '%')} six months later`).join('; '));
    $('gpra-note').textContent = t.note;
    dtable('gpra', t);
  })();

  // ── Discharges stacked by year ────────────────────────────────────────────
  (function () {
    const t = T.discharges, groups = t.columns.slice(1, -1), cls = ['g1', 'g2', 'g3', 'g4'];
    const max = Math.max(...t.rows.map((r) => (isNum(r[r.length - 1]) ? r[r.length - 1] : 0)));
    $('c-dis').innerHTML = t.rows.map((r) => {
      const tot = r[r.length - 1];
      if (!isNum(tot)) return `<div class="srow"><span class="bname">${r[0]}</span><span class="btrack"><i class="hatchfill" style="width:8%"></i></span><span class="bval">Hidden</span></div>`;
      let shown = 0, segs = '';
      groups.forEach((gname, k) => { const v = r[k + 1]; if (isNum(v) && v > 0) { shown += v; segs += `<i class="${cls[k]}" style="width:${(v / max) * 100}%" title="${esc(gname)}: ${v}"></i>`; } });
      if (tot - shown > 0) segs += `<i class="hatchfill" style="width:${((tot - shown) / max) * 100}%" title="Hidden cells combined: ${tot - shown}"></i>`;
      return `<div class="srow"><span class="bname">${r[0]}</span><span class="btrack">${segs}</span><span class="bval">${tot}</span></div>`;
    }).join('');
    $('k-dis').innerHTML = groups.map((gname, k) => `<span><i style="background:var(${['--sf', '--c2', '--c6', '--c3'][k]})"></i>${esc(gname)}</span>`).join('') + '<span><i class="hatchfill"></i>Hidden cells, combined</span>';
    $('c-dis').setAttribute('aria-label', 'Discharges by year and type. ' + t.rows.map((r) => `${r[0]}: total ${fmt(r[r.length - 1])}; ` +
      groups.map((gn, k) => `${gn} ${fmt(r[k + 1])}`).join(', ')).join('. '));
    dtable('discharges', t);
  })();

  // ── Drug screens ──────────────────────────────────────────────────────────
  (function () {
    const t = T.screens;
    const shown = t.rows.map((r) => r[2]).filter(isNum);
    draw(() => lineChart('c-ua', t.rows.map((r) => r[0]), [{ name: 'Negative', vals: t.rows.map((r) => r[2]) }],
      { ymin: 80, ymax: 100, pct: true, ticks: [80, 85, 90, 95, 100], supBand: true, dec: 0, isoDots: true,
        label: `Share of drug screens negative by quarter, ${Math.min(...shown).toFixed(0)}% to ${Math.max(...shown).toFixed(0)}% where shown; ${t.rows.filter((r) => r[2] === S).length} quarters hidden. Axis starts at 80 percent.` }));
    dtable('screens', t);
  })();

  // ── Maps ──────────────────────────────────────────────────────────────────
  function choropleth(id, legendId, values, breaks, labels, o) {
    const hid = 'hatchm';
    let g = HATCH(hid);
    Object.entries(G.paths).forEach(([f, p]) => {
      const v = values[f];
      const name = D.names[f];
      let cls = 'cty zero', fill = '', tip = `${name}: ${o.zeroText}`;
      if (v === S) { cls = 'cty na'; tip = `${name}: hidden`; }
      else if (isNum(v) && v > 0) { let b = 0; while (b < breaks.length && v >= breaks[b]) b++;
        fill = `style="fill:var(--${o.v || 's'}${o.ramp[b]})"`; cls = 'cty'; tip = `${name}: ${o.fmt(v)}`; }
      g += `<path class="${cls}" ${fill} d="${p}"><title>${esc(tip)}</title></path>`;
    });
    (o.highlight || []).forEach((f) => { g += `<path class="hl" d="${G.paths[f]}"/>`; });
    $(id).innerHTML = `<svg viewBox="0 0 ${G.W} ${G.H}" aria-hidden="true">${g.replace('id="hatchm"', `id="${id}-h"`).replace(/url\(#hatchm\)/g, `url(#${id}-h)`)}</svg>`;
    $(id).querySelectorAll('.na').forEach((n) => (n.style.fill = `url(#${id}-h)`));
    $(id).setAttribute('aria-label', o.label);
    $(legendId).innerHTML = labels.map((l, i) => `<span class="key" style="margin:0"><span><i style="background:var(--${o.v || 's'}${o.ramp[i]})"></i>${l}</span></span>`).join('') +
      `<span class="key" style="margin:0"><span><i class="hatchfill"></i>Hidden</span></span>` +
      `<span class="key" style="margin:0"><span><i style="background:var(--hatch-bg);outline:1px solid var(--rule)"></i>${o.zeroText}</span></span>`;
  }

  (function () {
    const t = T.origin, vals = Object.fromEntries(t.rows.filter((r) => r[0].startsWith('54')));
    const oos = t.rows.find((r) => !r[0].startsWith('54'));
    const top = t.rows.filter((r) => isNum(r[1]) && r[0].startsWith('54')).sort((a, b) => b[1] - a[1]);
    choropleth('c-origin', 'l-origin', vals, [20, 50, 100], ['11–19', '20–49', '50–99', '100+'],
      { ramp: [2, 3, 5, 6], zeroText: 'None', fmt: (v) => v + ' residents', highlight: ['54003'],
        label: 'Map of residents by West Virginia county of origin. ' + top.map((r) => `${D.names[r[0]]} ${r[1]}`).join(', ') +
          `. ${t.rows.filter((r) => r[1] === S).length} counties hidden. Outside West Virginia: ${fmt(oos && oos[1])}.` });
    $('origin-cap').textContent = `Residents served since opening. Another ${fmt(oos && oos[1])} came from outside West Virginia. Berkeley County outlined.`;
    dtable('origin', { title: t.title, columns: ['county', 'residents'], rows: t.rows.map((r) => [D.names[r[0]] || r[0], r[1]]) });
  })();

  bars('c-ref', 'Referral source', T.referral.rows, '', 'stack');
  dtable('referral', T.referral);
  bars('c-age', 'Age at admission', T.age.rows, '', 'stack');
  dtable('age', T.age);
  bars('c-moud', 'Share of discharges that were graduations', T.moud.rows.map((r) => [r[0], r[1]]), '%', 'wide');
  dtable('moud', T.moud);

  // ── Census ────────────────────────────────────────────────────────────────
  (function () {
    const t = T.census;
    draw(() => lineChart('c-cen', t.rows.map((r) => r[0]), [{ name: 'Residents', vals: t.rows.map((r) => r[1]) }],
      { supBand: true, step: 10, ticks: [0, 10, 20, 30, 40, 50], ymax: 50, extra: t.rows.map((r) => r[2]), refLines: [{ name: 'Beds', vals: t.rows.map((r) => r[2]) }],
        label: `Monthly census against bed capacity, ${monthName(t.rows[0][0])} to ${monthName(t.rows[t.rows.length - 1][0])}. Latest: ${fmt(t.rows[t.rows.length - 1][1])} residents in ${t.rows[t.rows.length - 1][2]} beds. Months with fewer than 11 residents are hidden.` }));
    dtable('census', t);
  })();

  // ── Public context: overdose map + trend ──────────────────────────────────
  (function () {
    const c = D.ctx;
    const ranked = Object.entries(c.map).filter(([, v]) => isNum(v)).sort((a, b) => b[1] - a[1]);
    choropleth('c-odmap', 'l-odmap', c.map, [20, 35, 50, 65], ['Under 20', '20–34', '35–49', '50–64', '65+'],
      { ramp: [1, 2, 3, 5, 6], v: 'r', zeroText: 'Zero', fmt: (v) => v.toFixed(0) + ' per 100,000', highlight: ['54003', '54037', '54065'],
        label: `Map of overdose deaths per 100,000 by county, 12 months ending ${c.mapMonth}. Highest: ` +
          ranked.slice(0, 5).map(([f, v]) => `${D.names[f]} ${v.toFixed(0)}`).join(', ') +
          `. Berkeley ${fmt(c.map['54003'])}, Jefferson ${fmt(c.map['54037'])}. ${Object.values(c.map).filter((v) => v === S).length} counties hidden by NCHS.` });
    $('odmap-cap').textContent = `Deaths per 100,000 residents, 12 months ending ${c.mapMonth}. Eastern Panhandle counties outlined.`;
    dtable('odmap', { title: 'Overdose deaths per 100,000 by county', columns: ['county', 'rate_per_100k'],
      rows: Object.entries(c.map).map(([f, v]) => [D.names[f], isNum(v) ? +v.toFixed(1) : v]).sort((a, b) => a[0].localeCompare(b[0])) });
    const cls = ['ln', 'ln4', 'ln5'];  // county blue, second county violet, state orange (brand series)
    draw(() => lineChart('c-odtrend', c.months, c.trend.map((s, i) => ({ name: s.name, cls: cls[i], vals: s.vals })),
      { step: 20, label: 'Overdose deaths per 100,000, 12-month-ending, ' + c.trend.map((s) => {
        const v = s.vals.filter(isNum); return `${s.name} from ${v[0].toFixed(0)} to ${v[v.length - 1].toFixed(0)}`; }).join('; ') }));
    $('odtrend-note').innerHTML = esc(c.trendNote);
    dtable('odtrend', { title: 'Overdose deaths per 100,000, 12-month-ending', columns: ['month'].concat(c.trend.map((s) => s.name)),
      rows: c.months.map((m, i) => [m].concat(c.trend.map((s) => (isNum(s.vals[i]) ? +s.vals[i].toFixed(1) : s.vals[i] === S ? S : '—')))) });
  })();

  let lastW = window.innerWidth, rt = 0;
  window.addEventListener('resize', () => {
    if (window.innerWidth === lastW) return;
    lastW = window.innerWidth; clearTimeout(rt);
    rt = setTimeout(() => draws.forEach((fn) => fn()), 120);
  });
})();

