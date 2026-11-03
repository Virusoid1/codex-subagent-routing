/* Offline chart. The arithmetic is also exported for dependency-free Node tests. */
(() => {
  'use strict';

  const METRICS = Object.freeze({
    responses: { field: 'responses', label: 'Recorded responses', unit: 'responses' },
    tokens: { field: 'tokens_excluding_cached_input', label: 'Tokens excluding cached input', unit: 'tokens' },
    'total-tokens': { field: 'total_tokens', label: 'Tokens including cached input', unit: 'tokens' },
  });
  const MODELS = ['gpt-6-astra', 'gpt-6-sol', 'gpt-6-luna'];
  const EFFORTS = ['none', 'minimal', 'low', 'medium', 'high', 'xhigh', 'max', 'ultra', 'unknown'];
  const COLORS = new Map([
    ['gpt-6-astra', '#b84732'], ['gpt-6-sol', '#237c78'],
    ['gpt-6-luna', '#b58a20'], ['unknown', '#747d81'],
  ]);
  const EXTRA_COLORS = ['#596aab', '#98617d', '#607d42', '#98692f', '#536c7d'];
  const number = new Intl.NumberFormat('en-US', { maximumFractionDigits: 0 });
  const compact = new Intl.NumberFormat('en-US', { notation: 'compact', maximumFractionDigits: 1 });
  const percent = value => new Intl.NumberFormat('en-US', { style: 'percent', maximumFractionDigits: 1 }).format(value);

  function modelCompare(a, b) {
    const rank = name => MODELS.includes(name) ? MODELS.indexOf(name) : MODELS.length;
    return rank(a) - rank(b) || a.localeCompare(b);
  }

  function effortCompare(a, b) {
    const rank = name => EFFORTS.includes(name) ? EFFORTS.indexOf(name) : EFFORTS.length;
    return rank(a) - rank(b) || a.localeCompare(b);
  }

  function modelColor(model) {
    if (COLORS.has(model)) return COLORS.get(model);
    let hash = 0;
    for (const char of model) hash = (hash * 31 + char.codePointAt(0)) >>> 0;
    return EXTRA_COLORS[hash % EXTRA_COLORS.length];
  }

  function segmentColor(model, effort = null) {
    const base = modelColor(model);
    if (effort === null) return base;
    const index = EFFORTS.indexOf(effort);
    const white = index < 0 ? 0.2 : (EFFORTS.length - 1 - index) * 0.06;
    const channels = [1, 3, 5].map(i => Math.round(parseInt(base.slice(i, i + 2), 16) * (1 - white) + 255 * white));
    return '#' + channels.map(v => v.toString(16).padStart(2, '0')).join('');
  }

  function inkOn(color) {
    const channels = [1, 3, 5].map(i => parseInt(color.slice(i, i + 2), 16) / 255)
      .map(v => v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4);
    const luminance = channels[0] * 0.2126 + channels[1] * 0.7152 + channels[2] * 0.0722;
    return luminance > 0.19 ? '#17201c' : '#ffffff';
  }

  function niceMaximum(value) {
    if (value === 0) return 1;
    const magnitude = 10 ** Math.floor(Math.log10(value));
    return [1, 2, 2.5, 5, 10].find(step => step * magnitude >= value) * magnitude;
  }

  function buildView(rows, metric, split) {
    if (!Object.hasOwn(METRICS, metric)) throw new Error('Unknown metric');
    const field = METRICS[metric].field;
    let unknownTotal = 0;
    const grouped = new Map([['root', new Map()], ['child', new Map()]]);
    for (const row of rows) {
      const value = row[field];
      if (!Number.isSafeInteger(value) || value < 0) throw new Error('Invalid chart value');
      if (!grouped.has(row.role)) { unknownTotal += value; continue; }
      const effort = split ? row.effort : null;
      const key = JSON.stringify([row.context_model, effort]);
      const bucket = grouped.get(row.role);
      if (!bucket.has(key)) bucket.set(key, { key, model: row.context_model, effort, value: 0 });
      bucket.get(key).value += value;
    }
    const bars = [...grouped].map(([role, bucket]) => {
      const segments = [...bucket.values()].filter(s => s.value > 0)
        .sort((a, b) => modelCompare(a.model, b.model) || effortCompare(a.effort || '', b.effort || ''));
      const total = segments.reduce((sum, s) => sum + s.value, 0);
      if (!Number.isSafeInteger(total)) throw new Error('Chart total exceeds safe integer precision');
      return { role, total, segments: segments.map(s => ({ ...s, share: s.value / total, color: segmentColor(s.model, s.effort) })) };
    });
    return { bars, unknownTotal, axisMax: niceMaximum(Math.max(...bars.map(b => b.total))) };
  }

  if (typeof module !== 'undefined' && module.exports) {
    module.exports = { buildView, segmentColor, niceMaximum };
  }
  if (typeof document === 'undefined') return;

  const get = id => document.getElementById(id);
  const svg = get('usage-chart');
  const metricControl = get('metric');
  const effortControl = get('show-effort');
  const setText = (id, text) => { get(id).textContent = text; };
  let data;
  try {
    data = JSON.parse(get('report-data').textContent);
  } catch (error) {
    // An unreadable payload is reported on the page: a blank chart must never
    // be mistaken for a report without gaps.
    svg.replaceChildren();
    get('breakdown').replaceChildren();
    get('breakdown-total').replaceChildren();
    get('coverage').classList.add('partial');
    setText('coverage', 'The embedded report data could not be read: ' + error.message);
    get('save-svg').disabled = true;
    return;
  }
  const roleName = role => role === 'root' ? 'Main agents' : 'Subagents';
  const included = role => data.filters.scope === 'all' || data.filters.scope === role;

  function element(tag, text, className) {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    if (className) node.className = className;
    return node;
  }

  function svgNode(tag, attrs, text, parent = svg) {
    const node = document.createElementNS('http://www.w3.org/2000/svg', tag);
    for (const [key, value] of Object.entries(attrs || {})) node.setAttribute(key, String(value));
    if (text !== undefined) node.textContent = text;
    parent.append(node);
    return node;
  }

  function svgText(x, y, text, attrs = {}) {
    return svgNode('text', { x, y, fill: '#242b28', 'font-size': 13, ...attrs }, text);
  }

  function swatch(color) {
    const node = element('span', undefined, 'swatch');
    node.style.backgroundColor = color;
    node.setAttribute('aria-hidden', 'true');
    return node;
  }

  function draw(view, metric, split) {
    const unit = METRICS[metric].unit;
    const width = Math.max(300, Math.round(svg.getBoundingClientRect().width));
    const baseline = 338, top = 44, plotHeight = baseline - top;
    const plotLeft = 64, plotRight = width - 18;
    const plotWidth = plotRight - plotLeft;
    const barWidth = Math.min(155, plotWidth * 0.25);
    const centers = [plotLeft + plotWidth * 0.25, plotLeft + plotWidth * 0.75];
    const combined = view.bars.reduce((sum, b) => sum + b.total, 0);
    svg.replaceChildren();
    svg.setAttribute('viewBox', `0 0 ${width} 430`);
    svg.setAttribute('font-family', 'Segoe UI, Arial, sans-serif');
    svgNode('title', { id: 'svg-title' }, `${METRICS[metric].label} by agent group`);
    svgNode('desc', { id: 'svg-description' }, `Shared zero-based scale. Main agents: ${number.format(view.bars[0].total)}. Subagents: ${number.format(view.bars[1].total)}. Segment percentages use each bar's own total.`);
    const tickCount = metric === 'responses' && view.axisMax < 4 ? view.axisMax : 4;
    for (let i = 0; i <= tickCount; i++) {
      const value = view.axisMax * i / tickCount;
      const y = baseline - plotHeight * i / tickCount;
      svgNode('line', { x1: plotLeft, x2: plotRight, y1: y, y2: y, stroke: i === 0 ? '#849289' : '#e0e4de', 'stroke-width': 1 });
      svgText(plotLeft - 10, y + 4, compact.format(value), { 'text-anchor': 'end', fill: '#59635e', 'font-size': 12 });
    }
    view.bars.forEach((bar, index) => {
      const center = centers[index], x = center - barWidth / 2;
      const barGroup = svgNode('g', { 'data-role': bar.role, 'data-total': bar.total });
      let consumed = 0;
      for (const segment of bar.segments) {
        const height = plotHeight * segment.value / view.axisMax;
        const y = baseline - plotHeight * (consumed + segment.value) / view.axisMax;
        consumed += segment.value;
        const label = segment.model + (split ? ` / ${segment.effort}` : '');
        const description = `${roleName(bar.role)}: ${label} — ${number.format(segment.value)} ${unit}; ${percent(segment.share)} of this group.`;
        const rect = svgNode('rect', {
          class: 'segment', x, y, width: barWidth, height,
          fill: segment.color, tabindex: 0, 'aria-label': description,
          'data-model': segment.model, 'data-effort': segment.effort || '',
          'data-value': segment.value, 'data-share': segment.share,
        }, undefined, barGroup);
        svgNode('title', {}, description, rect);
        const describe = () => setText('segment-info', description);
        rect.addEventListener('mouseenter', describe);
        rect.addEventListener('focus', describe);
        rect.addEventListener('click', describe);
        if (height >= 46 && barWidth >= 70) {
          const name = segment.model.replace(/^gpt-6-/, '');
          const shortName = name.length <= 14 ? name : name.slice(0, 11) + '…';
          svgText(center, y + height / 2 - 3, shortName + (split ? ` / ${segment.effort}` : ''), {
            'text-anchor': 'middle', fill: inkOn(segment.color), 'font-size': barWidth < 100 ? 11 : 13,
            'pointer-events': 'none',
          });
          svgText(center, y + height / 2 + 16, percent(segment.share), {
            'text-anchor': 'middle', fill: inkOn(segment.color), 'font-size': 14,
            'font-weight': 600, 'pointer-events': 'none',
          });
        }
      }
      const totalY = baseline - plotHeight * bar.total / view.axisMax;
      if (included(bar.role)) {
        svgText(center, Math.max(24, totalY - 12), number.format(bar.total), { 'text-anchor': 'middle', 'font-size': width < 440 ? 16 : 20, 'font-weight': 600, 'data-total-label': bar.role });
        if (bar.total === 0) svgText(center, baseline - 40, 'No recorded usage', { 'text-anchor': 'middle', fill: '#59635e', 'font-size': 12 });
      } else {
        svgText(center, baseline - 28, 'Not included', { 'text-anchor': 'middle', fill: '#59635e' });
      }
      svgText(center, baseline + 31, roleName(bar.role), { 'text-anchor': 'middle', 'font-weight': 600, 'font-size': 15 });
      const share = included(bar.role) ? (combined ? `${percent(bar.total / combined)} of shown usage` : 'No measured share') : `Excluded by ${data.filters.scope} scope`;
      svgText(center, baseline + 52, share, { 'text-anchor': 'middle', fill: '#59635e', 'font-size': 11 });
      const role = data.roles.find(r => r.role === bar.role);
      if (included(bar.role)) svgText(center, baseline + 71, `${number.format(role ? role.active_threads : 0)} active threads`, { 'text-anchor': 'middle', fill: '#59635e', 'font-size': 11 });
    });
  }

  function breakdown(view, split) {
    const segments = new Map();
    for (const bar of view.bars) for (const segment of bar.segments) segments.set(segment.key, segment);
    const ordered = [...segments.values()].sort((a, b) => modelCompare(a.model, b.model) || effortCompare(a.effort || '', b.effort || ''));
    const body = get('breakdown');
    body.replaceChildren();
    setText('model-column', split ? 'Model / reasoning effort' : 'Model');
    if (!ordered.length) {
      const row = element('tr');
      const cell = element('td', 'No recorded usage for the included agent groups.');
      cell.colSpan = 3;
      row.append(cell); body.append(row);
    }
    for (const segment of ordered) {
      const row = element('tr');
      const name = element('td');
      const label = element('span', undefined, 'model-name');
      label.append(swatch(segment.color), element('span', segment.model));
      name.append(label);
      if (split) name.append(element('span', segment.effort, 'effort'));
      row.append(name);
      for (const bar of view.bars) {
        const match = bar.segments.find(s => s.key === segment.key);
        const value = match ? match.value : 0;
        const cell = element('td', included(bar.role) ? number.format(value) : 'Not included');
        if (included(bar.role)) cell.append(element('small', bar.total ? `${percent(value / bar.total)} of group` : '—'));
        row.append(cell);
      }
      body.append(row);
    }
    const total = element('tr');
    total.append(element('td', 'Total'));
    for (const bar of view.bars) total.append(element('td', included(bar.role) ? number.format(bar.total) : 'Not included'));
    get('breakdown-total').replaceChildren(total);
    const legend = get('legend'); legend.replaceChildren();
    const models = [...new Set(ordered.map(s => s.model))].sort(modelCompare);
    for (const model of models) {
      const item = element('span', undefined, 'legend-item');
      item.append(swatch(modelColor(model)), element('span', model)); legend.append(item);
    }
    if (split && models.length) legend.append(element('span', 'Shades distinguish reasoning effort.'));
  }

  function renderChart() {
    try {
      const metric = metricControl.value, split = effortControl.checked;
      const view = buildView(data.rows, metric, split);
      draw(view, metric, split);
      breakdown(view, split);
      setText('chart-title', METRICS[metric].label);
      const [main, children] = view.bars.map(b => b.total);
      const ratio = included('root') && included('child') && main > 0
        ? `Subagents / main: ${(children / main).toLocaleString('en-US', { maximumFractionDigits: 2 })}×`
        : 'Ratio unavailable without measured main usage and both groups included.';
      setText('comparison', ratio);
      setText('segment-info', 'Hover or focus a segment for its exact value and share.');
      get('unclassified').hidden = view.unknownTotal === 0;
      setText('unclassified', `${number.format(view.unknownTotal)} ${METRICS[metric].unit} have an unresolved agent role and are excluded from both bars.`);
    } catch (error) {
      svg.replaceChildren(); get('breakdown').replaceChildren(); get('breakdown-total').replaceChildren();
      get('coverage').classList.add('partial');
      setText('coverage', 'The chart could not be rendered: ' + error.message);
      get('save-svg').disabled = true;
    }
  }

  metricControl.value = data.settings.metric;
  effortControl.checked = data.settings.showEffort;
  setText('date-range', data.window.start_inclusive.slice(0, 10) + ' to ' + data.window.end_exclusive.slice(0, 10) + ' (end exclusive)');
  setText('as-of', 'As of ' + data.window.as_of.replace('T', ' '));
  const partial = data.coverage.status === 'partial';
  get('coverage').classList.toggle('partial', partial);
  setText('coverage', partial ? 'Partial data. Some records could not be attributed or counted; see scope and evidence below.' : 'Local recorded usage. No detected gaps in the indexed logs scanned.');
  setText('scope-note', `Window: ${data.window.start_inclusive} to ${data.window.end_exclusive} (exclusive). Scope: ${data.filters.scope}. Models: ${data.filters.models.length ? data.filters.models.join(', ') : 'all'}. ${data.filters.subtree ? 'Restricted to a selected agent subtree.' : 'All indexed thread trees in the selected window.'} ${data.coverage.scan_all ? 'All indexed logs were scanned.' : 'Candidate logs were selected using index time hints.'}`);
  setText('compaction-note', 'Linked compaction responses included: ' + data.roles.map(r => `${r.role === 'unknown' ? 'Unclassified' : roleName(r.role)} ${number.format(r.compaction_responses)}`).join('; ') + '.');
  setText('diagnostics', 'Collection diagnostics: ' + (Object.keys(data.diagnostics).length ? Object.entries(data.diagnostics).map(([k, v]) => `${k}: ${number.format(v)}`).join('; ') : 'none') + '.');
  metricControl.addEventListener('change', renderChart);
  effortControl.addEventListener('change', renderChart);
  get('save-svg').addEventListener('click', () => {
    const source = new XMLSerializer().serializeToString(svg);
    const url = URL.createObjectURL(new Blob([source], { type: 'image/svg+xml;charset=utf-8' }));
    const link = element('a');
    link.href = url;
    link.download = `agent-usage-${metricControl.value}-${effortControl.checked ? 'efforts' : 'models'}.svg`;
    document.body.append(link); link.click(); link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  });
  renderChart();
  let previousWidth = Math.round(svg.getBoundingClientRect().width);
  new ResizeObserver(() => {
    const width = Math.round(svg.getBoundingClientRect().width);
    if (width !== previousWidth) { previousWidth = width; renderChart(); }
  }).observe(svg);
})();
