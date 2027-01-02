// Capture des plans du film de demonstration, image par image.
//
// Le site ne fait aucune animation dans le temps : une molette ou un glisser
// change la camera d'un coup, puis un requestAnimationFrame redessine. On peut
// donc fabriquer un mouvement parfaitement regulier en envoyant un petit
// evenement par image, en attendant le dessin, et en prenant une capture. Le
// resultat est independant de la vitesse de la machine : c'est la meme video a
// chaque passage.
//
// Usage : servir site/ sur le port 8777, puis  node capture/shoot.js
//   (cd site && python3 -m http.server 8777)
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const OUT = process.env.OUT || path.join(__dirname, 'frames');
const URL = process.env.SITE || 'http://localhost:8777/index.html';

async function open(b, hash) {
  const p = await b.newPage({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 2 });
  await p.goto(URL + '?t=' + Math.random() + (hash || ''));
  await p.waitForFunction(() => document.querySelector('#loading')?.hidden === true, { timeout: 120000 });
  await p.keyboard.press('Escape');
  await p.waitForTimeout(900);
  return p;
}
const tick = p => p.evaluate(() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))));
const mk = d => fs.mkdirSync(path.join(OUT, d), { recursive: true });
async function shot(p, dir, i) {
  await tick(p);
  await p.screenshot({ path: path.join(OUT, dir, String(i).padStart(4, '0') + '.png') });
}
async function lens(p, id) {               // id vide = fond de carte (relief)
  await p.evaluate(() => { if (document.querySelector('#lensmenu').hidden) document.querySelector('#btn-lensmenu').click(); });
  await p.waitForTimeout(400);
  const ok = await p.evaluate(id => {
    const e = document.querySelector("[data-lens='" + id + "']");
    if (!e) return false; e.click(); return true;
  }, id);
  if (!ok) throw new Error('lentille introuvable : ' + id);
  await p.waitForTimeout(1200);
}

(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  const b = await chromium.launch({ args: ['--no-sandbox', '--force-color-profile=srgb', '--hide-scrollbars'] });
  let t0;

  // 1. intro — vue nationale, poussee tres lente (120 images = 4 s)
  t0 = Date.now(); mk('intro');
  { const p = await open(b); await p.mouse.move(960, 560);
    for (let i = 0; i < 120; i++) { await p.mouse.wheel(0, -2); await shot(p, 'intro', i); }
    await p.close(); }
  console.log('intro', ((Date.now() - t0) / 1000).toFixed(0) + 's');

  // 2. hex — plongee vers Neuville-de-Poitou jusqu'aux pictogrammes de terrain
  t0 = Date.now(); mk('hex');
  { const p = await open(b, '#473,564,1.10'); await p.mouse.move(960, 540);
    for (let i = 0; i < 120; i++) { await p.mouse.wheel(0, -7); await shot(p, 'hex', i); }
    await p.close(); }
  console.log('hex', ((Date.now() - t0) / 1000).toFixed(0) + 's');

  // 3. alps — travelling vers Chamonix
  t0 = Date.now(); mk('alps');
  { const p = await open(b, '#905,612,3.0');
    await p.mouse.move(960, 540); await p.mouse.down();
    for (let i = 0; i < 110; i++) { await p.mouse.move(960 - i * 2.6, 540 - i * 1.25); await shot(p, 'alps', i); }
    await p.mouse.up(); await p.close(); }
  console.log('alps', ((Date.now() - t0) / 1000).toFixed(0) + 's');

  // 4. lentilles — six vues nationales au meme cadrage
  t0 = Date.now();
  { const p = await open(b, '#640,600,1.05');
    for (const [nom, id] of [['relief', ''], ['densite', 'densite'], ['niveau_vie', 'niveau_vie'],
                             ['t2_2022', 't2_2022'], ['vignoble', 'vignoble'], ['emploi_dens', 'emploi_dens']]) {
      await lens(p, id); await tick(p);
      await p.screenshot({ path: path.join(OUT, 'lens-' + nom + '.png') });
    }
    await p.close(); }
  console.log('lentilles', ((Date.now() - t0) / 1000).toFixed(0) + 's');

  // 5. fiches — une ville, puis un departement
  t0 = Date.now();
  { const p = await open(b);
    await p.fill('#search-input', 'Chamonix-Mont-Blanc'); await p.waitForTimeout(500);
    await p.keyboard.press('Enter'); await p.waitForTimeout(1800); await tick(p);
    await p.screenshot({ path: path.join(OUT, 'ville.png') });
    await p.keyboard.press('Escape'); await p.waitForTimeout(400);
    await p.fill('#search-input', 'Jura'); await p.waitForTimeout(500);
    await p.keyboard.press('Enter'); await p.waitForTimeout(2000);
    await p.evaluate(() => { (document.querySelector('#panel .body') || document.querySelector('#panel')).scrollTop = 380; });
    await p.waitForTimeout(700); await tick(p);
    await p.screenshot({ path: path.join(OUT, 'dept.png') });
    await p.close(); }
  console.log('fiches', ((Date.now() - t0) / 1000).toFixed(0) + 's');

  // 6. economie — la carte des specialisations, puis l'almanach qui defile
  t0 = Date.now(); mk('eco');
  { const p = await open(b, '#640,600,1.05');
    await lens(p, 'eco_spec'); await tick(p);
    await p.screenshot({ path: path.join(OUT, 'eco_carte.png') });
    await p.evaluate(() => document.querySelector("[data-pedia='eco']").click());
    await p.waitForTimeout(1400);
    for (let i = 0; i < 120; i++) {
      await p.evaluate(y => { document.querySelector('#pedia-body').scrollTop = y; }, i * 11);
      await shot(p, 'eco', i);
    }
    await p.close(); }
  console.log('eco', ((Date.now() - t0) / 1000).toFixed(0) + 's');

  // 7. outre-mer — travelling vers les encarts
  t0 = Date.now(); mk('drom');
  { const p = await open(b, '#640,600,1.05');
    await p.mouse.move(700, 540); await p.mouse.down();
    for (let i = 0; i < 100; i++) { await p.mouse.move(700 + i * 3.2, 540 + i * 0.4); await shot(p, 'drom', i); }
    await p.mouse.up(); await p.close(); }
  console.log('drom', ((Date.now() - t0) / 1000).toFixed(0) + 's');

  await b.close();
  console.log('captures terminees dans ' + OUT);
})();
