'use strict';

const rates = Object.freeze({
  adobe: { monthlyCents: 3799, maxSeats: 10, captions: 'yes', watermark: 'unknown' },
  descript: { monthlyCents: 2400, maxSeats: 3, captions: 'no', watermark: 'yes' },
  veed: { monthlyCents: null, maxSeats: 10, captions: 'yes', watermark: 'yes' },
});
const defaultInputs = Object.freeze({ seats: 3, captions: true, watermark: true });
const money = new Intl.NumberFormat('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });

function estimate(id, inputs) {
  const plan = rates[id];
  if (!plan) throw new RangeError('Unknown plan');
  const { seats, captions, watermark } = inputs;
  if (!Number.isInteger(seats) || seats < 1 || seats > 10) throw new RangeError('Invalid seat count');
  if (seats > plan.maxSeats) return { cost: '不估價：此方案最多 3 席', kind: 'no', status: '超過 Creator 方案席位上限；其他方案請查官網' };
  const cost = plan.monthlyCents === null ? '不估價' : 'US$' + money.format(plan.monthlyCents * 12 * seats / 100) + '／年';
  if (captions && plan.captions === 'no') return { cost, kind: 'no', status: '不符合：官方自動轉錄語言未列中文' };
  if (watermark && plan.watermark === 'unknown') return { cost, kind: 'unknown', status: '需核對一般匯出是否無浮水印' };
  if (!captions && !watermark) return { cost, kind: 'unknown', status: plan.monthlyCents === null ? '未選功能條件；價格待核對' : '未選功能條件' };
  return { cost, kind: 'meets', status: plan.monthlyCents === null ? '符合已選功能條件；價格待核對' : '符合已選功能條件' };
}

if (typeof module !== 'undefined') module.exports = { estimate, defaultInputs };
if (typeof document !== 'undefined') {
  const form = document.getElementById('calculator');
  const seats = document.getElementById('seats');
  const captions = document.getElementById('captions');
  const watermark = document.getElementById('watermark');
  const summary = document.getElementById('summary');
  const read = () => ({ seats: Number(seats.value), captions: captions.checked, watermark: watermark.checked });
  function render() {
    const input = read();
    for (const id of Object.keys(rates)) {
      const r = estimate(id, input);
      document.getElementById(id + '-cost').textContent = r.cost;
      const status = document.getElementById(id + '-status');
      status.dataset.kind = r.kind;
      status.textContent = r.status;
    }
    document.getElementById('results-title').textContent = input.seats + ' 席方案對照';
    const chosen = [input.captions ? '自動中文字幕' : '', input.watermark ? '無浮水印' : ''].filter(Boolean);
    summary.textContent = input.seats + ' 席，' + (chosen.length ? '需' + chosen.join('及') : '未選功能條件') + '。能估成本不等於符合需求。';
  }
  form.addEventListener('change', render);
  form.addEventListener('submit', (event) => event.preventDefault());
  render();
}
