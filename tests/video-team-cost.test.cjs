const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const { estimate, defaultInputs } = require('../guides/video-team-cost');

test('defaults use three verified paid seats, not personal plans', () => {
  assert.equal(estimate('adobe', defaultInputs).cost, 'US$1,367.64／年');
  assert.equal(estimate('descript', defaultInputs).cost, 'US$864.00／年');
  assert.equal(estimate('veed', defaultInputs).cost, '不估價');
});
test('changed seats respect Creator seat cap without guessed prices', () => {
  assert.equal(estimate('adobe', {...defaultInputs, seats:4}).cost, 'US$1,823.52／年');
  assert.equal(estimate('descript', {...defaultInputs, seats:4}).kind, 'no');
  assert.match(estimate('descript', {...defaultInputs, seats:4}).cost, /不估價/);
});
test('captions and watermark are separate and unknown is not a pass', () => {
  assert.equal(estimate('descript', defaultInputs).kind, 'no');
  assert.equal(estimate('descript', {...defaultInputs, captions:false}).kind, 'meets');
  assert.equal(estimate('adobe', defaultInputs).kind, 'unknown');
  assert.equal(estimate('adobe', {...defaultInputs, watermark:false}).kind, 'meets');
  assert.equal(estimate('veed', {...defaultInputs, captions:false}).kind, 'meets');
});
test('bounds are enforced', () => {
  for (const seats of [0,11,2.4,NaN]) assert.throws(() => estimate('adobe', {...defaultInputs, seats}), RangeError);
});
test('live HTML has static defaults, accessible inputs, canonical and one category entry', () => {
  const page = fs.readFileSync('guides/video-team-cost.html','utf8');
  const category = fs.readFileSync('category/video.html','utf8');
  assert.match(page, /<link rel="canonical" href="https:\/\/tool\.link\.cn\/guides\/video-team-cost\.html">/);
  assert.match(page, /<label class="control" for="seats">/);
  assert.match(page, /value="3" selected/);
  assert.match(page, /US\$1,367\.64/);
  assert.match(page, /US\$864\.00/);
  assert.equal((category.match(/href="\.\.\/guides\/video-team-cost\.html"/g)||[]).length,1);
  assert.doesNotMatch(page, /gtag|affiliate|utm_|\bcheckout\b/i);
});
