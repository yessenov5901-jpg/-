// Usage: node render.mjs <outdir|-> <scale> <frames: "a-b" | "f1,f2,..."> [--mp4 out.mp4]
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path'; import { spawn } from 'node:child_process';
import { createRequire } from 'node:module';
const require = createRequire(import.meta.url); const { chromium } = require('playwright');
const root = path.dirname(new URL(import.meta.url).pathname);
const [outDir, scaleS, framesS, flag, mp4] = process.argv.slice(2);
const scale = parseFloat(scaleS || '0.5');
let frames = [];
if (framesS.includes('-')) { const [a, b] = framesS.split('-').map(Number); for (let f = a; f <= b; f++) frames.push(f); } else frames = framesS.split(',').map(Number);
const types = { '.js': 'text/javascript', '.html': 'text/html', '.mjs': 'text/javascript' };
const srv = http.createServer((q, r) => { const p = path.join(root, decodeURIComponent(q.url.split('?')[0])); fs.readFile(p, (e, d) => { if (e) { r.writeHead(404); r.end(); return; } r.writeHead(200, { 'content-type': types[path.extname(p)] || 'application/octet-stream' }); r.end(d); }); });
await new Promise((res) => srv.listen(0, res));
const port = srv.address().port;
const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const page = await browser.newPage({ viewport: { width: 400, height: 400 } });
page.on('console', (m) => console.log('[page]', m.text())); page.on('pageerror', (e) => console.log('[pageerror]', e.message));
await page.goto(`http://127.0.0.1:${port}/index.html?scale=${scale}`);
await page.waitForFunction(() => window.ready === true, null, { timeout: 60000 });
let ff = null;
if (flag === '--mp4') {
  ff = spawn('ffmpeg', ['-y', '-v', 'error', '-f', 'image2pipe', '-framerate', '30', '-c:v', 'png', '-i', '-', '-c:v', 'libx264', '-preset', 'slow', '-crf', '16', '-pix_fmt', 'yuv420p', mp4], { stdio: ['pipe', 'inherit', 'inherit'] });
} else fs.mkdirSync(outDir, { recursive: true });
const t0 = Date.now();
for (const f of frames) {
  const b64 = await page.evaluate((f) => { window.renderAt(f / 30); return document.getElementById('out').toDataURL('image/png').split(',')[1]; }, f);
  const buf = Buffer.from(b64, 'base64');
  if (ff) { if (!ff.stdin.write(buf)) await new Promise((r) => ff.stdin.once('drain', r)); }
  else fs.writeFileSync(path.join(outDir, `f${String(f).padStart(4, '0')}.png`), buf);
  if (f % 30 === 0) console.log(`frame ${f}  ${((Date.now() - t0) / 1000).toFixed(1)}s`);
}
if (ff) { ff.stdin.end(); await new Promise((r) => ff.on('close', r)); }
await browser.close(); srv.close();
console.log('done', frames.length, 'frames in', ((Date.now() - t0) / 1000).toFixed(1), 's');
