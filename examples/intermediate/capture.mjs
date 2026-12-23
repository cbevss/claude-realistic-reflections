// Render the example headlessly and write PNGs plus probe results.
//   node capture.mjs [--out out] [--channel chrome|msedge] [--gpu]
import { createReadStream, existsSync, mkdirSync, statSync, writeFileSync } from 'node:fs';
import { createServer } from 'node:http';
import { extname, join, normalize, resolve, sep } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = fileURLToPath(new URL('.', import.meta.url));
const root = resolve(here, '..', '..');
const args = process.argv.slice(2);
if (args.includes('--help')) {
  console.log('usage: node capture.mjs [--out DIR] [--channel chrome|msedge] [--gpu]');
  process.exit(0);
}
const option = (name, fallback) => (args.includes(name) ? args[args.indexOf(name) + 1] : fallback);
const out = resolve(here, option('--out', 'out'));
mkdirSync(out, { recursive: true });

const { chromium } = await import('playwright-core');

const types = { '.html': 'text/html', '.mjs': 'text/javascript', '.js': 'text/javascript', '.json': 'application/json' };
const server = createServer((request, response) => {
  const path = normalize(join(root, decodeURIComponent(new URL(request.url, 'http://localhost').pathname)));
  if (!path.startsWith(root + sep) || !existsSync(path) || !statSync(path).isFile()) {
    response.writeHead(404).end();
    return;
  }
  response.writeHead(200, { 'content-type': types[extname(path)] ?? 'application/octet-stream' });
  createReadStream(path).pipe(response);
});
await new Promise((done) => server.listen(0, '127.0.0.1', done));

const browser = await chromium.launch({
  channel: option('--channel', 'chrome'),
  headless: true,
  args: args.includes('--gpu') ? [] : ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'],
});
let failed = false;
try {
  const page = await browser.newPage();
  const errors = [];
  page.on('pageerror', (e) => errors.push(String(e)));
  page.on('console', (m) => { if (m.type() === 'error' || m.type() === 'warning') errors.push(m.text()); });
  await page.goto(`http://127.0.0.1:${server.address().port}/examples/intermediate/index.html`);
  await page.waitForFunction(() => window.ready === true, null, { timeout: 180000 });
  const save = (name, url) => writeFileSync(join(out, name), Buffer.from(url.split(',')[1], 'base64'));
  const frame = (options) => page.evaluate((o) => window.renderFrame(o), options);

  save('hero.png', await frame({}));
  save('no-floor.png', await frame({ floorVisible: false }));
  for (const rotationDeg of [-60, -30, 30, 60]) save(`rotation_${rotationDeg}.png`, await frame({ rotationDeg }));
  const probes = await page.evaluate(() => window.runProbes());
  const info = await page.evaluate(() => window.info);
  const report = { three: info.revision, browser: browser.version(), probes, messages: errors };
  writeFileSync(join(out, 'report.json'), `${JSON.stringify(report, null, 2)}\n`);
  console.log(JSON.stringify(report, null, 2));
} catch (problem) {
  console.error(problem.message);
  failed = true;
} finally {
  await browser.close();
  server.close();
}
process.exit(failed ? 1 : 0);
