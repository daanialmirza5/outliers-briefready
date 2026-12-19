// Render a round's submission page to PDF and fail if any page overflows.
//   cd e2e && node render-pdf.mjs [round]   (3 by default)
import { existsSync } from 'node:fs';
import { fileURLToPath, pathToFileURL } from 'node:url';
import puppeteer from 'puppeteer-core';

const here = fileURLToPath(new URL('../docs/submission/pdf/', import.meta.url));
const round = process.argv[2] || '3';
const src = pathToFileURL(here + `round${round}.html`).href;
const out = here + `../Outliers_BriefReady_Round${round}.pdf`;
const executablePath = [process.env.BROWSER_PATH, 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe', 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe', '/usr/bin/google-chrome'].filter(Boolean).find((p) => existsSync(p));

const b = await puppeteer.launch({ executablePath, headless: 'new' });
const p = await b.newPage();
await p.goto(src, { waitUntil: 'networkidle0' });
await p.evaluate(() => document.fonts.ready);
const problems = await p.evaluate(() => {
  const out = [];
  document.querySelectorAll('.page').forEach((page, i) => {
    const pr = page.getBoundingClientRect();
    const foot = page.querySelector('.foot').getBoundingClientRect();
    if (foot.bottom > pr.bottom - 8) out.push(`page ${i + 1}: content pushes the footer off the page by ${Math.round(foot.bottom - pr.bottom + 8)}px`);
    page.querySelectorAll('*').forEach((el) => {
      const r = el.getBoundingClientRect();
      if (r.width && r.right > pr.right - 20) out.push(`page ${i + 1}: <${el.tagName.toLowerCase()} class="${el.className}"> sticks out ${Math.round(r.right - pr.right + 20)}px`);
    });
    page.querySelectorAll('img').forEach((img) => { if (!img.complete || !img.naturalWidth) out.push(`page ${i + 1}: image failed ${img.getAttribute('src')}`); });
  });
  return out;
});
await p.pdf({ path: out, preferCSSPageSize: true, printBackground: true });
await b.close();
console.log(problems.length ? 'PROBLEMS:\n' + problems.join('\n') : 'no overflow');
console.log('wrote', out);
process.exitCode = problems.length ? 1 : 0;
