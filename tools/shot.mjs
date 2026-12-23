// node tools/shot.mjs out.png "query" [w] [h] [dpr]
import { createRequire } from 'module'; const { chromium } = createRequire('/home/user/pw/')('playwright');
const [, , out, q = '', w = 390, h = 844, d = 1] = process.argv;
const b = await chromium.launch({ executablePath: '/tmp/chromium', args: ['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--no-proxy-server'] });
const p = await b.newPage({ viewport: { width: +w, height: +h }, deviceScaleFactor: +d }); const log = []; p.on('console', m => { if (!/GPU stall|Automatic fallback/.test(m.text())) log.push(m.text().slice(0, 900)); }); p.on('pageerror', e => log.push('ERR ' + e.message + '\n' + (e.stack || '').slice(0, 600)));
const t = Date.now(); await p.goto('http://127.0.0.1:5173/' + (q.startsWith('/') ? q.slice(1) : 'dev.html?' + q)); try { await p.waitForFunction('window.READY', null, { timeout: 85000 }); } catch (e) { log.push('timeout'); }
await p.screenshot({ path: out }); console.log((Date.now() - t) / 1000 + 's', JSON.stringify(await p.evaluate('window.INFO||0')), [...new Set(log)].slice(0, 6).join('\n')); await b.close();
