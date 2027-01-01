/* What a frame of the Wagon costs, each stage, on a phone and on the TV:
   node tools/west/cost.mjs [stages, e.g. 0,3]
   Counts draws and triangles in the busy middle of a stage. Fails if one is
   over budget: these are what keep a phone cool (HANDOFF.md, "How the West
   is made"). */
import {createRequire} from 'module'; import {createServer} from 'http'; import {readFile} from 'fs/promises'; import {extname, join, dirname} from 'path'; import {fileURLToPath} from 'url';
const {chromium} = createRequire(import.meta.url)('playwright');
const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..', '..'), T = {'.html': 'text/html', '.js': 'text/javascript'}, MAX = {draws: 140, tris: 160000};
const srv = createServer(async (q, r) => { try { const p = decodeURIComponent(new URL(q.url, 'http://x').pathname), b = await readFile(join(ROOT, p)); r.writeHead(200, {'content-type': T[extname(p)] || 'application/octet-stream'}); r.end(b); } catch(e){ r.writeHead(404); r.end(); } });
await new Promise(r => srv.listen(0, r));
const br = await chromium.launch({args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader']});
let bad = 0;
await Promise.all(['phone', 'tv'].map(async view => {
  for(const k of (process.argv[2] || '0,1,2,3,4,5').split(',')){
    const p = await br.newPage({viewport: view === 'tv' ? {width: 640, height: 360} : {width: 195, height: 390}});
    await p.goto(`http://localhost:${srv.address().port}/tools/wagongallery.html?stage=${k}&t=12&view=${view}`);
    await p.waitForFunction(() => window.ready && window.TRAIL.land, null, {timeout: 60000}); await p.waitForTimeout(1500);
    // a phone looks all round: take the dearest way to face
    const r = await p.evaluate(async view => { const T = window.TRAIL, R = T.renderer, o = {draws: 0, tris: 0}, V = await import('/web/lib/three.module.min.js'); R.info.autoReset = false;
      for(let a = 0; a < (view === 'tv' ? 1 : 8); a++){ if(view !== 'tv') T.setView(new V.Quaternion().setFromEuler(new V.Euler(0, a * Math.PI / 4, 0)), T.cam.position.x, T.cam.position.z); R.info.reset(); T.render(); o.draws = Math.max(o.draws, R.info.render.calls); o.tris = Math.max(o.tris, R.info.render.triangles); } return o; }, view);
    const ok = r.draws <= MAX.draws && r.tris <= MAX.tris; bad += !ok;
    console.log((ok ? 'ok   ' : 'OVER ') + view.padEnd(6) + ['flats', 'canyon', 'gulch', 'mine', 'gorge', 'pass'][k].padEnd(7), r.draws, 'draws', r.tris, 'triangles'); await p.close();
  }
}));
await br.close(); srv.close(); process.exit(bad ? 1 : 0);
