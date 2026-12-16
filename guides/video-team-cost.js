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
  if (seats > plan.maxSeats) return { cost: '不估价：此方案最多 3 个席位', kind: 'no', status: '超过 Creator 方案席位上限；其他方案请查官网' };
  const cost = plan.monthlyCents === null ? '不估价' : 'US$' + money.format(plan.monthlyCents * 12 * seats / 100) + '／年';
  if (captions && plan.captions === 'no') return { cost, kind: 'no', status: '不符合：官方自动转录语言未列出中文' };
  if (watermark && plan.watermark === 'unknown') return { cost, kind: 'unknown', status: '需核实常规导出是否无水印' };
  if (!captions && !watermark) return { cost, kind: 'unknown', status: plan.monthlyCents === null ? '未选择功能要求；价格待核实' : '未选择功能要求' };
  return { cost, kind: 'meets', status: plan.monthlyCents === null ? '符合所选功能要求；价格待核实' : '符合所选功能要求' };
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
    document.getElementById('results-title').textContent = input.seats + ' 个席位的方案对比';
    const chosen = [input.captions ? '自动中文字幕' : '', input.watermark ? '无水印' : ''].filter(Boolean);
    summary.textContent = input.seats + ' 个席位，' + (chosen.length ? '需' + chosen.join('和') : '未选择功能要求') + '。能算出成本，不代表满足需求。';
  }
  form.addEventListener('change', render);
  form.addEventListener('submit', (event) => event.preventDefault());
  render();
}
