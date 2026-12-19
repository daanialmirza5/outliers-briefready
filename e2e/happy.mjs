// End-to-end happy path against a running BriefReady (the live site by default).
//
//   cd e2e && npm install && node happy.mjs [url]
//
// Uses puppeteer-core with an installed Chromium browser (Edge or Chrome).
// Set BROWSER_PATH if yours is somewhere else. Screenshots go to e2e/screenshots/.
import { existsSync, mkdirSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import lz from 'lz-string';
import puppeteer from 'puppeteer-core';

const URL = (process.argv[2] || 'https://outliers-briefready.vercel.app').replace(/\/$/, '');
const OUT = fileURLToPath(new globalThis.URL('./screenshots/', import.meta.url));
mkdirSync(OUT, { recursive: true });
const BROWSERS = [
  process.env.BROWSER_PATH,
  'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe',
  'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
  '/usr/bin/google-chrome',
  '/usr/bin/chromium',
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
].filter(Boolean);
const executablePath = BROWSERS.find((p) => existsSync(p));
if (!executablePath) throw new Error('No Chromium browser found; set BROWSER_PATH.');
const REQ = 'Hi, I need a modern website for my cafe. Should look premium but simple. We want online ordering maybe, and it should be ready quickly. Budget is flexible but not too high.';

const b = await puppeteer.launch({ executablePath, headless: 'new' });const ctx = await b.createBrowserContext(); // fresh: no storage, no login
await ctx.overridePermissions(URL, ['clipboard-read', 'clipboard-write', 'clipboard-sanitized-write']);
const p = await ctx.newPage();
await p.setViewport({ width: 1440, height: 900 });
const errors = [];
const calls = []; // API responses, printed when a step fails
let last = null;
p.on('pageerror', (e) => errors.push('pageerror: ' + e.message));
p.on('console', (m) => m.type() === 'error' && errors.push('console: ' + m.text()));
const step = async (name, fn) => { const t = Date.now(); await fn(); console.log(`ok  ${name} (${Date.now() - t} ms)`); };
const text = () => p.evaluate(() => document.body.innerText);

try {
  await step('open without login', async () => {
    await p.goto(URL, { waitUntil: 'networkidle0' });
    await p.waitForSelector('#request');
    await p.screenshot({ path: OUT + '1-compose.png' });
  });
  await step('paste request and analyze', async () => {
    await p.click('#request');
    await p.evaluate((v) => navigator.clipboard.writeText(v), REQ);
    await p.keyboard.down('Control'); await p.keyboard.press('KeyV'); await p.keyboard.up('Control');
    const val = await p.$eval('#request', (e) => e.value);
    if (val !== REQ) throw new Error('paste failed: ' + val.slice(0, 40));
    await p.keyboard.down('Control'); await p.keyboard.press('Enter'); await p.keyboard.up('Control');
    await p.waitForFunction(() => [...document.querySelectorAll('button')].some((x) => x.textContent.includes('Copy brief')), { timeout: 30000 });
    await new Promise((r) => setTimeout(r, 600));
    await p.screenshot({ path: OUT + '2-review.png' });
  });
  await step('review shows three groups, quotes and original request', async () => {
    const t = await text();
    for (const s of ['Confirmed', 'Unclear', 'Missing', 'Original request']) if (!t.includes(s)) throw new Error('missing text: ' + s);
    const marks = await p.$$eval('mark.hl', (m) => m.length);
    if (marks < 2) throw new Error('expected highlighted quotes, got ' + marks);
    const brief = await p.$eval('.ProseMirror', (e) => e.innerText);
    if (!brief.includes(REQ.slice(0, 30))) throw new Error('brief does not quote the request');
    console.log(`    marks=${marks}`);
  });
  await step('answer a missing decision ("I know this")', async () => {
    const btn = await p.waitForSelector('xpath/.//button[contains(., "I know this")]');
    await btn.click();
    await p.keyboard.type('More orders from offices nearby'); // the first missing card is the business goal
    await (await p.waitForSelector('xpath/.//button[normalize-space()="Save"]')).click();
    await p.waitForFunction(() => document.querySelector('.ProseMirror')?.innerText.includes('(added by you)'), { timeout: 20000 });
    await p.mouse.move(5, 5);
    await new Promise((r) => setTimeout(r, 120));
    await p.screenshot({ path: OUT + '3a-mid-animation.png' });
    await new Promise((r) => setTimeout(r, 500));
    await p.screenshot({ path: OUT + '3-answered.png' });
  });
  await step('edit the brief directly', async () => {
    await p.click('.ProseMirror h1, .ProseMirror h2');
    await p.keyboard.press('End');
    await p.keyboard.type(' (draft v1)');
    const brief = await p.$eval('.ProseMirror', (e) => e.innerText);
    if (!brief.includes('(draft v1)')) throw new Error('edit not applied');
  });
  await step('copy brief as Markdown', async () => {
    await (await p.waitForSelector('xpath/.//button[contains(., "Copy brief")]')).click();
    await new Promise((r) => setTimeout(r, 400));
    const clip = await p.evaluate(() => navigator.clipboard.readText());
    for (const s of ['(draft v1)', '## Original request', '> ', '(added by you)']) if (!clip.includes(s)) throw new Error('clipboard missing: ' + s);
    console.log(`    clipboard ${clip.length} chars, first line: ${clip.split('\n')[0]}`);
  });
  await step('draft persists after reload', async () => {
    await p.reload({ waitUntil: 'networkidle0' });
    await p.waitForFunction(() => [...document.querySelectorAll('button')].some((x) => x.textContent.includes('Copy brief')), { timeout: 15000 });
    const brief = await p.$eval('.ProseMirror', (e) => e.innerText);
    if (!brief.includes('(draft v1)')) throw new Error('edited brief lost on reload');
  });
  await step('client replies: fold the answer into the brief', async () => {
    const before = await p.$eval('[aria-live="polite"]', (e) => e.innerText);
    await (await p.waitForSelector('xpath/.//button[contains(., "Client replied")]')).click();
    await p.waitForSelector('#client-reply');
    await p.screenshot({ path: OUT + '5a-reply-dialog.png' });
    await p.type('#client-reply', '1. Home, Menu, About and Contact\n2. We will send the photos, you write the text\n3. Yes, online ordering is a must at launch\n4. Around 35k\n5. By 20 January\n6. Not sure yet');
    await (await p.waitForSelector('xpath/.//button[normalize-space()="Update the brief"]')).click();
    await p.waitForFunction(() => document.body.innerText.includes('What reply 1 changed'), { timeout: 30000 });
    await new Promise((r) => setTimeout(r, 600));
    const t = await text();
    for (const s of ["Client's reply 1", 'What reply 1 changed']) if (!t.includes(s)) throw new Error('missing text: ' + s);
    const replyMarks = await p.$$eval('.border-l-2 mark.hl', (m) => m.length);
    if (replyMarks < 1) throw new Error('no highlights in the reply');
    const after = await p.$eval('[aria-live="polite"]', (e) => e.innerText);
    console.log(`    before: ${before} | after: ${after} | reply marks=${replyMarks}`);
    await p.screenshot({ path: OUT + '5-reply.png' });
  });
  await step('share a read-only link', async () => {
    await (await p.waitForSelector('[aria-label="More export options"]')).click();
    await (await p.waitForSelector('xpath/.//*[@role="menuitem"][contains(., "Copy read-only link")]')).click();
    await new Promise((r) => setTimeout(r, 400));
    const link = await p.evaluate(() => navigator.clipboard.readText());
    if (!link.includes('/share#b=')) throw new Error('no share link on clipboard: ' + link.slice(0, 60));
    const v = await ctx.newPage();
    v.on('pageerror', (e) => errors.push('share pageerror: ' + e.message));
    await v.setViewport({ width: 1280, height: 900 });
    await v.goto(link, { waitUntil: 'networkidle0' });
    await v.waitForSelector('.ProseMirror');
    const t = await v.$eval('.ProseMirror', (e) => e.innerText);
    for (const s of ['(draft v1)', 'Original request']) if (!t.includes(s)) throw new Error('share view missing: ' + s);
    const editable = await v.$eval('.ProseMirror', (e) => e.getAttribute('contenteditable'));
    if (editable !== 'false') throw new Error('share view is editable');
    console.log(`    link ${link.length} chars`);
    await v.screenshot({ path: OUT + '6-share.png' });
    // a tampered link must not run script
    const evil = lz.compressToEncodedURIComponent(JSON.stringify({ v: 1, title: 'x', at: 0, html: '<p>hi</p><img src=x onerror="window.__pwned=1"><script>window.__pwned=1</script>' }));
    await v.goto(URL + '/share#b=' + evil, { waitUntil: 'networkidle0' });
    await new Promise((r) => setTimeout(r, 500));
    if (await v.evaluate(() => window.__pwned)) throw new Error('XSS: script ran from share link');
    await v.close();
  });
  await step('decision map shows the pack and blocked milestones', async () => {
    await (await p.waitForSelector('xpath/.//button[@role="tab" and normalize-space(.)="Map"]')).click();
    await p.waitForFunction(() => document.body.innerText.includes('What you can start'), { timeout: 20000 });
    const nodes = await p.$$eval('button[aria-pressed][aria-label*=": "]', (b) => b.length);
    if (nodes < 10) throw new Error('expected the website pack on the map, got ' + nodes + ' decisions');
    await p.screenshot({ path: OUT + '7-map.png' });
    console.log(`    ${nodes} decisions on the map`);
  });
  await step('client answer link: the client taps answers, the reply settles them', async () => {
    await (await p.waitForSelector('xpath/.//button[@role="tab" and starts-with(normalize-space(.), "Questions")]')).click();
    await (await p.waitForSelector('xpath/.//button[contains(., "Answer link")]')).click();
    await new Promise((r) => setTimeout(r, 400));
    const link = await p.evaluate(() => navigator.clipboard.readText());
    if (!link.includes('/answer#a=')) throw new Error('no answer link on clipboard: ' + link.slice(0, 60));
    const c = await ctx.newPage();
    c.on('pageerror', (e) => errors.push('answer pageerror: ' + e.message));
    await c.setViewport({ width: 390, height: 844, isMobile: true, hasTouch: true });
    await c.evaluateOnNewDocument(() => { window.open = (u) => { window.__opened = u; return null; }; });
    await c.goto(link, { waitUntil: 'networkidle0' });
    await c.waitForSelector('ol > li');
    const n = await c.$$eval('ol > li', (l) => l.length);
    for (let i = 1; i <= n; i++) {
      const first = await c.$(`ol > li:nth-child(${i}) [role="group"] button`);
      await first.evaluate((el) => el.scrollIntoView({ block: 'center' }));
      await first.tap();
    }
    await c.screenshot({ path: OUT + '8-answer-form.png' });
    await (await c.waitForSelector('xpath/.//button[contains(., "Send on WhatsApp")]')).tap();
    const msg = decodeURIComponent((await c.evaluate(() => window.__opened)).split('text=')[1]);
    if (msg.split('\n').length !== n || !msg.startsWith('1. ')) throw new Error('answer message not numbered: ' + msg.slice(0, 80));
    await c.close();
    const before = await p.$eval('[aria-live="polite"]', (e) => e.innerText);
    await (await p.waitForSelector('xpath/.//button[contains(., "Client replied")]')).click();
    await p.waitForSelector('#client-reply');
    await p.type('#client-reply', msg);
    await (await p.waitForSelector('xpath/.//button[normalize-space()="Update the brief"]')).click();
    await p.waitForFunction(() => document.body.innerText.includes('What reply 2 changed'), { timeout: 30000 });
    const after = await p.$eval('[aria-live="polite"]', (e) => e.innerText);
    console.log(`    ${n} questions answered by tapping | before: ${before} | after: ${after}`);
  });
  await step('import a WhatsApp chat export and keep only the client', async () => {
    const fresh = await b.createBrowserContext();
    const q = await fresh.newPage();
    q.on('pageerror', (e) => errors.push('import pageerror: ' + e.message));
    await q.goto(URL, { waitUntil: 'networkidle0' });
    await (await q.$('input[type=file]')).uploadFile(fileURLToPath(new globalThis.URL('./fixtures/whatsapp-chat.txt', import.meta.url)));
    await (await q.waitForSelector('xpath/.//div[@aria-labelledby="chat-who"]//button[starts-with(normalize-space(.), "Priya Bakes")]')).click();
    const v = await q.$eval('#request', (e) => e.value);
    if (/\d{1,2}:\d{2}|Me:|Media omitted|deleted|I usually charge/.test(v) || !v.includes('Budget around 25k')) throw new Error('chat not reduced to the client: ' + v.slice(0, 80));
    console.log(`    kept ${v.split('\n').length} client messages`);
    await fresh.close();
  });
  await step('contradictions in the request become the first question', async () => {
    const fresh = await b.createBrowserContext();
    const q = await fresh.newPage();
    q.on('pageerror', (e) => errors.push('conflict pageerror: ' + e.message));
    await q.setViewport({ width: 1440, height: 900 });
    await q.goto(URL, { waitUntil: 'networkidle0' });
    await q.type('#request', 'Website for my bakery. Budget is 40k. Our budget is 1 lakh max. We need it live by 20 January.');
    await q.keyboard.down('Control'); await q.keyboard.press('Enter'); await q.keyboard.up('Control');
    await q.waitForFunction(() => document.body.innerText.includes('Check before quoting'), { timeout: 30000 });
    const t = await q.evaluate(() => document.body.innerText);
    if (!/Contradiction\s*·\s*Budget range/.test(t)) throw new Error('budget contradiction not shown');
    const brief = await q.$eval('.ProseMirror', (e) => e.innerText);
    if (!/Budget range: To be confirmed/.test(brief)) throw new Error('a contradicted budget reached the brief');
    await q.screenshot({ path: OUT + '9-conflict.png' });
    await fresh.close();
  });
  await step('installable app: a chat shared from WhatsApp opens in the box', async () => {
    const fresh = await b.createBrowserContext();
    const q = await fresh.newPage();
    q.on('pageerror', (e) => errors.push('share pageerror: ' + e.message));
    await q.goto(URL, { waitUntil: 'networkidle0' });
    await q.evaluate(() => navigator.serviceWorker.ready);
    await q.reload({ waitUntil: 'networkidle0' });
    const { installabilityErrors } = await (await q.createCDPSession()).send('Page.getInstallabilityErrors');
    const blocking = installabilityErrors.filter((e) => e.errorId !== 'in-incognito'); // a fresh test context counts as incognito
    if (blocking.length) throw new Error('not installable: ' + JSON.stringify(blocking));
    // what Android does after "Export chat → BriefReady": a multipart POST to the share target
    await q.evaluate(() => {
      const f = Object.assign(document.createElement('form'), { method: 'post', action: '/receive', enctype: 'multipart/form-data', id: 'sf' });
      f.append(Object.assign(document.createElement('input'), { name: 'text', value: 'WhatsApp Chat with Priya Bakes' }));
      f.append(Object.assign(document.createElement('input'), { type: 'file', name: 'file', id: 'sff' }));
      document.body.append(f);
    });
    await (await q.$('#sff')).uploadFile(fileURLToPath(new globalThis.URL('./fixtures/whatsapp-chat.txt', import.meta.url)));
    await Promise.all([q.waitForNavigation({ waitUntil: 'load', timeout: 60000 }), q.$eval('#sf', (f) => f.submit())]);
    await q.waitForSelector('[aria-labelledby="chat-who"]', { timeout: 15000 });
    if (!(await q.$eval('#request', (e) => e.value)).includes('Budget around 25k')) throw new Error('shared chat not in the box');
    if (await q.evaluate(() => caches.has('briefready-share'))) throw new Error('shared file left in the cache');
    await fresh.close();
  });
  // ---------------------------------------------------------------- Round 3
  const freshPage = async (tag) => {
    const ctx = await b.createBrowserContext();
    await ctx.overridePermissions(URL, ['clipboard-read', 'clipboard-write', 'clipboard-sanitized-write']);
    const q = await ctx.newPage();
    q.on('pageerror', (e) => errors.push(`${tag} pageerror: ` + e.message));
    q.on('response', (r) => { if (r.url().includes('/api/')) calls.push(`${new Date().toISOString().slice(11, 19)} ${tag} ${r.url().split('/api/')[1]} ${r.status()}`); });
    last = q;
    await q.setViewport({ width: 1440, height: 900 });
    await q.goto(URL, { waitUntil: 'networkidle0' });
    return { ctx, q };
  };
  const analyzeIn = async (q, text) => {
    await q.click('#request');
    await q.evaluate((v) => navigator.clipboard.writeText(v), text);
    await q.keyboard.down('Control'); await q.keyboard.press('KeyV'); await q.keyboard.up('Control');
    await q.keyboard.down('Control'); await q.keyboard.press('Enter'); await q.keyboard.up('Control');
    await q.waitForFunction(() => [...document.querySelectorAll('button')].some((x) => x.textContent.includes('Copy brief')), { timeout: 30000 });
  };
  await step('Hindi request: English values, quotes in the client\'s own script', async () => {
    const { ctx, q } = await freshPage('hindi');
    await analyzeIn(q, 'मुझे अपनी कपड़ों की दुकान के लिए वेबसाइट चाहिए। बजट ₹१८,००० है, तीन हफ्ते में चाहिए। होम, गैलरी और संपर्क पेज।');
    const t = await q.evaluate(() => document.body.innerText);
    for (const want of ['₹18,000', '₹१८,०००', 'Within 3 weeks', 'तीन हफ्ते में', 'Website'])
      if (!t.includes(want)) throw new Error('missing ' + want);
    await q.screenshot({ path: OUT + '10-hindi.png' });
    await ctx.close();
  });
  await step('domain pack: a logo request asks branding questions, not website ones', async () => {
    const { ctx, q } = await freshPage('pack');
    await analyzeIn(q, 'Need a logo for my tea stall called Chai Adda. Budget 5k.');
    const brief = await q.$eval('.ProseMirror', (e) => e.innerText);
    for (const want of ['Ownership & source files', 'Logo versions', 'Colours']) if (!brief.includes(want)) throw new Error('brief lacks ' + want);
    if (/Pages \/ sitemap|Domain & hosting/.test(brief)) throw new Error('website decisions asked for a logo');
    if (!brief.includes('Name & tagline: Chai Adda')) throw new Error('brand name not confirmed');
    await ctx.close();
  });
  await step('my usual questions: saved once, asked on every brief of that type', async () => {
    const { ctx, q } = await freshPage('usual');
    await analyzeIn(q, REQ);
    await (await q.waitForSelector('xpath/.//button[@role="tab" and starts-with(normalize-space(.), "Questions")]')).click();
    await (await q.waitForSelector('xpath/.//button[contains(., "My usual questions")]')).click();
    await q.waitForSelector('xpath/.//*[contains(text(), "Short name")]');
    const input = async (labelText, value) => {
      const el = await q.waitForSelector(`xpath/.//label[contains(., "${labelText}")]//*[self::input or self::textarea]`);
      await el.type(value);
    };
    await input('Short name', 'GST invoice');
    await input('The question', 'Do you need a GST invoice for this work?');
    await input('Words that mean', 'GST, invoice');
    await (await q.waitForSelector('xpath/.//button[contains(., "Save question")]')).click();
    await q.waitForFunction(() => document.body.innerText.includes('Saved (1)'), { timeout: 10000 });
    await q.keyboard.press('Escape');
    await q.waitForFunction(() => !document.querySelector('[role="dialog"]'), { timeout: 5000 });
    // the open review now asks it (read from the saved draft: question rows are editable fields, not page text)
    await q.waitForFunction(() => /"text":\{"friendly":"Do you need a GST invoice for this work\?"/.test(localStorage.getItem('briefready:v1') || ''), { timeout: 20000 });
    await (await q.waitForSelector('xpath/.//button[@role="tab" and normalize-space(.)="Map"]')).click();
    await q.waitForFunction(() => document.body.innerText.includes('GST invoice (yours)'), { timeout: 15000 }).catch(async (e) => {
      await q.screenshot({ path: OUT + 'usual-fail.png' });
      const t = await q.evaluate(() => document.body.innerText);
      throw new Error('map lacks the usual question; page shows: ' + t.slice(0, 300).replace(/\s+/g, ' '));
    });
    await q.screenshot({ path: OUT + '11-usual.png' });
    // a new brief of the same type asks it too, after a reload (saved in this browser)
    await q.reload({ waitUntil: 'networkidle0' });
    await (await q.waitForSelector('xpath/.//button[contains(., "New request")]')).click().catch(() => {});
    const keep = await q.evaluate(() => JSON.parse(localStorage.getItem('briefready:v1') || '{}').state?.usual?.length ?? 0);
    if (keep !== 1) throw new Error('usual question not saved in the browser');
    await ctx.close();
  });
  await step('scope guard: agree the brief, a "small thing" is flagged as new work, accept it as v2', async () => {
    const { ctx, q } = await freshPage('scope');
    await analyzeIn(q, 'Website for my cafe: home, menu, gallery and contact pages. Table booking. Budget Rs 25,000, live by 15 January.');
    await (await q.waitForSelector('xpath/.//button[@role="tab" and normalize-space(.)="Scope"]')).click();
    await (await q.waitForSelector('xpath/.//button[contains(., "Mark brief as agreed")]')).click();
    await q.waitForSelector('#scope-msg');
    await q.type('#scope-msg', 'Hi! One small thing, can you also add a blog where I can post recipes?');
    await (await q.waitForSelector('xpath/.//button[contains(., "Check against the agreed brief")]')).click();
    await q.waitForFunction(() => document.body.innerText.includes('New work') && document.body.innerText.includes('[extra cost]'), { timeout: 20000 });
    const t = await q.evaluate(() => document.body.innerText);
    if (!/Key features: Blog/.test(t)) throw new Error('blog not flagged as new work');
    if (!t.includes('“blog”')) throw new Error('flag does not quote the client');
    await q.screenshot({ path: OUT + '12-scope.png' });
    await (await q.waitForSelector('xpath/.//button[contains(., "Client agreed: add to brief")]')).click();
    await q.waitForFunction(() => document.body.innerText.includes('Agreed v2'), { timeout: 20000 });
    await ctx.close();
  });
  await step('pasted HTML: the visible text is reviewed, tags and scripts are not', async () => {
    const { ctx, q } = await freshPage('html');
    await analyzeIn(q, '<div><p>Website for my <b>bakery</b>.</p><p>Budget is Rs&nbsp;25,000 &amp; live by <span style="color:red">15 January</span>.</p></div><script>var x = "budget 10 lakh"</script>');
    const brief = await q.$eval('.ProseMirror', (e) => e.innerText);
    for (const want of ['Budget range: Rs 25,000', 'Launch date: By 15 January', 'Business & audience: Bakery']) if (!brief.includes(want)) throw new Error('brief lacks ' + want);
    if (/<p>|nbsp|10 lakh/.test(brief)) throw new Error('markup reached the brief');
    await ctx.close();
  });
  await step('mobile layout renders', async () => {
    await p.setViewport({ width: 390, height: 844, isMobile: true });
    await new Promise((r) => setTimeout(r, 500));
    await p.screenshot({ path: OUT + '4-mobile.png' });
  });
} catch (e) {
  console.log('FAIL', e.message);
  console.log('    last API calls: ' + calls.slice(-12).join(' | '));
  if (last) console.log('    page: ' + (await last.evaluate(() => document.body.innerText).catch((x) => x.message)).replace(/\s+/g, ' ').slice(0, 700));
  await p.screenshot({ path: OUT + 'fail.png' });
  process.exitCode = 1;
}
console.log(errors.length ? 'browser errors:\n' + errors.join('\n') : 'no browser errors');
await b.close();
