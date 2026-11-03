/* Pure chart arithmetic: no packages, browser, or model calls required. */
const { test } = require('node:test');
const assert = require('node:assert/strict');
const { buildView, segmentColor } = require('../assets/usage-chart.js');

const rows = [
  { role: 'root', context_model: 'gpt-6-astra', effort: 'high', responses: 10, tokens_excluding_cached_input: 100, total_tokens: 1000 },
  { role: 'root', context_model: 'gpt-6-astra', effort: 'ultra', responses: 20, tokens_excluding_cached_input: 200, total_tokens: 2000 },
  { role: 'child', context_model: 'gpt-6-sol', effort: 'high', responses: 40, tokens_excluding_cached_input: 500, total_tokens: 8000 },
  { role: 'child', context_model: 'gpt-6-sol', effort: 'medium', responses: 20, tokens_excluding_cached_input: 400, total_tokens: 5000 },
  { role: 'child', context_model: 'gpt-6-luna', effort: 'max', responses: 10, tokens_excluding_cached_input: 300, total_tokens: 1000 },
  { role: 'unknown', context_model: 'gpt-6-sol', effort: 'high', responses: 5, tokens_excluding_cached_input: 50, total_tokens: 500 },
];

test('two bars preserve real relative totals and merge effort', () => {
  const view = buildView(rows, 'responses', false);
  assert.deepEqual(view.bars.map(b => b.total), [30, 70]);
  assert.deepEqual(view.bars.map(b => b.segments.length), [1, 2]);
  assert.equal(view.bars[1].segments.find(s => s.model === 'gpt-6-sol').value, 60);
  assert.ok(Math.abs(view.bars[0].total / view.axisMax / (view.bars[1].total / view.axisMax) - 3 / 7) < 1e-12);
  assert.equal(view.bars[1].segments.find(s => s.model === 'gpt-6-luna').share, 10 / 70);
  assert.equal(view.unknownTotal, 5);
});

test('effort split changes segments, never totals or scale', () => {
  const split = buildView(rows, 'responses', true);
  const merged = buildView(rows, 'responses', false);
  assert.deepEqual(split.bars.map(b => b.total), merged.bars.map(b => b.total));
  assert.equal(split.axisMax, merged.axisMax);
  assert.deepEqual(split.bars.map(b => b.segments.length), [2, 3]);
  assert.notEqual(segmentColor('gpt-6-sol', 'high'), segmentColor('gpt-6-sol', 'medium'));
});

test('metric switching uses the selected token definition', () => {
  assert.deepEqual(buildView(rows, 'tokens', false).bars.map(b => b.total), [300, 1200]);
  assert.deepEqual(buildView(rows, 'total-tokens', false).bars.map(b => b.total), [3000, 14000]);
});

test('zero and tiny segments stay finite without inflating their heights', () => {
  const empty = buildView([], 'responses', false);
  assert.equal(empty.axisMax, 1);
  assert.deepEqual(empty.bars.map(b => b.total), [0, 0]);
  const view = buildView([
    { ...rows[0], responses: 1 }, { ...rows[2], responses: 1_000_000 },
  ], 'responses', false);
  assert.equal(view.bars[0].segments[0].value / view.axisMax, 0.000001);
});

test('unknown effort and arbitrary model names are distinct data', () => {
  const view = buildView([
    { ...rows[0], context_model: '__proto__', effort: 'unknown' },
    { ...rows[0], context_model: '__proto__', effort: 'high' },
  ], 'responses', true);
  assert.equal(view.bars[0].segments.length, 2);
});

test('an unreadable embedded payload is reported instead of a blank chart', () => {
  const classes = [];
  const elements = {
    'report-data': { textContent: '{not json' },
    'usage-chart': { replaceChildren() { this.cleared = true; } },
    'breakdown': { replaceChildren() { this.cleared = true; } },
    'breakdown-total': { replaceChildren() { this.cleared = true; } },
    'coverage': {
      textContent: '',
      classList: { add(name) { classes.push(name); } },
    },
    'save-svg': { disabled: false },
  };
  global.document = { getElementById: id => elements[id] };
  try {
    const path = require.resolve('../assets/usage-chart.js');
    delete require.cache[path];
    require(path);
  } finally {
    delete global.document;
  }
  assert.match(elements.coverage.textContent, /could not be read/);
  assert.ok(classes.includes('partial'));
  assert.equal(elements['save-svg'].disabled, true);
  assert.equal(elements['usage-chart'].cleared, true);
});
