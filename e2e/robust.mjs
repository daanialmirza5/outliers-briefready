// What a judge might do on their own: empty and odd input, double clicks, refreshes, back, broken links, server errors.
//   cd e2e && node robust.mjs [url]
import { existsSync, mkdirSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import puppeteer from 'puppeteer-core';

const URL = (process.argv[2] || 'https://outliers-briefready.vercel.app').replace(/\/$/, '');
const OUT = fileURLToPath(new globalThis.URL('./screenshots/', import.meta.url));
mkdirSync(OUT, { recursive: true });
const executablePath = [process.env.BROWSER_PATH, 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe', 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe', '/usr/bin/google-chrome'].filter(Boolean).find((p) => existsSync(p));
const b = await puppeteer.launch({ executablePath, headless: 'new' });
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
let failed = 0;
async function check(name, fn) {
  const ctx = await b.createBrowserContext();
  const q = await ctx.newPage();
  const errs = [];
  q.on('pageerror', (e) => errs.push(e.message));
  await q.setViewport({ width: 1440, height: 900 });
  await q.goto(URL, { waitUntil: 'networkidle0' });
  try {
    const note = await fn(q);
    if (errs.length) throw new Error('page error: ' + errs[0]);
    console.log('ok   ' + name + (note ? ` (${note})` : ''));
  } catch (e) {
    failed++;
    console.log('FAIL ' + name + ': ' + e.message.slice(0, 300));
    await q.screenshot({ path: OUT + 'robust-fail-' + failed + '.png' });
  }
  await ctx.close();
}
const type = async (q, t) => { await q.$eval('#request', (e) => e.focus()); await q.keyboard.sendCharacter(t); };
const submit = async (q) => { await q.keyboard.down('Control'); await q.keyboard.press('Enter'); await q.keyboard.up('Control'); };
const reviewed = (q) => q.waitForFunction(() => [...document.querySelectorAll('button')].some((x) => x.textContent.includes('Copy brief')), { timeout: 45000 });
const body = (q) => q.evaluate(() => document.body.innerText);
const click = async (q, t) => (await q.waitForSelector(`xpath/.//button[contains(., "${t}")]`)).click();
const tab = async (q, t) => (await q.waitForSelector(`xpath/.//button[@role="tab" and starts-with(normalize-space(.), "${t}")]`)).click();

await check('empty and blank input does not start a review', async (q) => {
  await q.$eval('#request', (e) => e.focus()); await submit(q); await wait(800);
  await type(q, '     '); await submit(q); await wait(800);
  if (!(await q.$('#request'))) throw new Error('left the compose screen');
});
for (const [name, t] of [['a single word', 'hi'], ['only emoji', '👍👍🙏'], ['only numbers', '12345 67890'], ['a random string', 'asdf qwer zxcv'], ['another language', 'Necesito una web para mi cafetería, presupuesto 500 euros']])
  await check('odd input: ' + name, async (q) => {
    await type(q, t); await submit(q); await Promise.race([reviewed(q), wait(12000)]); await wait(500);
    const s = await body(q);
    if (/undefined|\[object|NaN|Internal Server/.test(s)) throw new Error('broken text on screen');
    if (name === 'a single word' && !/no project details yet/.test(s)) throw new Error('no hint that this is not a project');
    return (s.match(/\d+ confirmed[^\n]*/) || ['stayed on compose: ' + (s.match(/[^\n]*(at least|too short|write|paste)[^\n]*/i) || [''])[0]])[0];
  });
await check('a very long message is handled', async (q) => {
  await type(q, ('We need a website for our bakery with a menu page and a contact page. ').repeat(140)); await submit(q); await wait(6000);
  const s = await body(q);
  if (/undefined|\[object|Internal Server/.test(s)) throw new Error('broken text');
  return (s.match(/[^\n]*(too long|characters|limit|8,?000)[^\n]*/i) || s.match(/\d+ confirmed[^\n]*/) || ['?'])[0];
});
await check('submitting twice quickly gives one review', async (q) => {
  await type(q, 'Website for my cafe. Budget Rs 25,000.'); await submit(q); await submit(q); await submit(q); await reviewed(q); await wait(1500);
  const n = await q.evaluate(() => JSON.parse(localStorage.getItem('briefready:v1') || '{}').state?.drafts?.length);
  if (n > 1) throw new Error(n + ' drafts from one request');
  return `drafts ${n}`;
});
await check('refresh during the review does not hang', async (q) => {
  await type(q, 'Website for my cafe. Budget Rs 25,000.'); await submit(q); await wait(300); await q.reload({ waitUntil: 'networkidle0' });
  if (!(await q.$('#request')) && !/Copy brief/.test(await body(q))) throw new Error('blank after refresh');
});
await check('scope: agree, refresh, same message twice, accept once', async (q) => {
  await type(q, 'Website for my cafe: home, menu and contact pages. Budget Rs 25,000, live by 15 January.'); await submit(q); await reviewed(q);
  await tab(q, 'Scope'); await click(q, 'Mark brief as agreed'); await q.waitForSelector('#scope-msg');
  await q.reload({ waitUntil: 'networkidle0' }); await reviewed(q); await tab(q, 'Scope');
  if (!/Agreed v1/.test(await body(q))) throw new Error('agreed version lost on refresh');
  const send = async () => { await q.waitForSelector('#scope-msg'); await q.$eval('#scope-msg', (e) => { e.focus(); e.select(); }); await q.keyboard.sendCharacter('Can you also add a blog?'); await click(q, 'Check against the agreed brief'); await wait(2500); };
  await send(); if (!/1 new/.test(await body(q))) throw new Error('blog not flagged');
  await click(q, 'Client agreed: add to brief'); await q.waitForFunction(() => document.body.innerText.includes('Agreed v2'), { timeout: 15000 }); await wait(700);
  await send(); const s = await body(q);
  if (/\b1 new/.test(s)) throw new Error('the accepted blog is flagged as new again');
  return (s.match(/\d+ new[^\n]*/) || [''])[0];
});
await check('usual question saved twice, deleted, and gone after refresh', async (q) => {
  await type(q, 'Website for my cafe. Budget Rs 25,000.'); await submit(q); await reviewed(q); await tab(q, 'Questions'); await click(q, 'My usual questions');
  const fill = async (l, v) => (await q.waitForSelector(`xpath/.//label[contains(., "${l}")]//*[self::input or self::textarea]`)).type(v);
  for (let i = 0; i < 2; i++) { await fill('Short name', 'GST invoice'); await fill('The question', 'Do you need a GST invoice?'); await click(q, 'Save question'); await wait(1200); }
  const saved = Number((await body(q)).match(/Saved \((\d+)\)/)?.[1]);
  for (let i = 0; i < saved; i++) { await (await q.$('[role="dialog"] li button, [role="dialog"] button[aria-label*="elete"], [role="dialog"] button[aria-label*="emove"]')).click(); await wait(1000); }
  await q.reload({ waitUntil: 'networkidle0' });
  const left = await q.evaluate(() => JSON.parse(localStorage.getItem('briefready:v1') || '{}').state?.usual?.length);
  if (left) throw new Error(left + ' left after deleting');
  if (saved !== 1) throw new Error('the same question was saved ' + saved + ' times');
});
await check('broken share and answer links explain themselves', async (q) => {
  const out = [];
  for (const u of ['/share', '/share#b=garbage', '/answer', '/answer#a=%%%']) { await q.goto('about:blank'); await q.goto(URL + u, { waitUntil: 'networkidle0' }); await wait(500); const t = (await body(q)).replace(/\s+/g, ' ').trim(); if (t.length < 30) throw new Error(u + ' is blank'); out.push(u + ' → ' + t.slice(0, 110)); }
  console.log('     ' + out.join('\n     '));
});
await check('unknown page links back to the app', async (q) => { await q.goto(URL + '/nope', { waitUntil: 'networkidle0' }); if (!(await q.$('a[href="/"]'))) throw new Error('no way back'); return (await body(q)).replace(/\s+/g, ' ').slice(0, 120); });
await check('server error is shown and the text is kept', async (q) => {
  await q.setRequestInterception(true); q.on('request', (r) => (r.url().includes('/api/analyze') ? r.abort() : r.continue()));
  await type(q, 'Website for my cafe. Budget Rs 25,000.'); await submit(q); await wait(4000);
  const v = await q.$eval('#request', (e) => e.value).catch(() => null);
  if (!v?.includes('my cafe')) throw new Error('the message was lost');
  const t = await body(q); const m = t.match(/[^\n]*(couldn|try again|offline|reach|connection)[^\n]*/i);
  if (!m) throw new Error('no message shown'); return m[0].trim();
});
await check('a request lost on the network is sent again', async (q) => {
  let n = 0; await q.setRequestInterception(true); q.on('request', (r) => { if (r.url().includes('/api/analyze') && ++n === 1) return; r.continue(); });
  const t0 = Date.now(); await type(q, 'Website for my cafe. Budget Rs 25,000.'); await submit(q); await reviewed(q);
  if (n !== 2) throw new Error(n + ' requests'); return `review shown after ${Math.round((Date.now() - t0) / 1000)} s`;
});
await check('wrong file type is refused politely', async (q) => {
  await (await q.$('input[type=file]')).uploadFile(executablePath.endsWith('.exe') ? fileURLToPath(new globalThis.URL('./package.json', import.meta.url)) : '/etc/hosts'); await wait(2000);
  const t = await body(q); return (t.match(/[^\n]*(can't|cannot|couldn|support|only|file type|\.docx)[^\n]*/i) || ['no message'])[0].trim().slice(0, 140);
});
await check('browser back from a review keeps the app usable', async (q) => {
  await type(q, 'Website for my cafe. Budget Rs 25,000.'); await submit(q); await reviewed(q); await q.goBack({ waitUntil: 'networkidle0' }).catch(() => {}); await q.goto(URL, { waitUntil: 'networkidle0' });
  if (!/Copy brief|Review/.test(await body(q))) throw new Error('not usable');
});
await b.close();
console.log(failed ? `${failed} failed` : 'all checks passed');
process.exitCode = failed ? 1 : 0;