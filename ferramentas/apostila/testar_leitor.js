// node testar_leitor.js leitor.html pasta_das_imagens
// abre cada meta, responde tudo e confere busca, placar, memoria e treino
const { chromium } = require('playwright');
const A = require('assert');
const [, , arq, pasta] = process.argv;

async function roda(b, w, h, n) {
  const c = await b.newContext({ viewport: { width: w, height: h } });
  const p = await c.newPage();
  const er = [];
  p.on('pageerror', e => er.push(e.message));
  await p.goto('file://' + arq);
  const ms = await p.$$eval('[data-m]', x => x.map(y => y.dataset.m));
  await p.screenshot({ path: pasta + '/u_' + n + '0.png' });
  for (const m of ms) {
    await p.click('[data-m="' + m + '"]');
    const r = await p.evaluate(() => {
      const Q = $$('main .q'), bad = [];
      Q.forEach((q, i) => {
        const ops = $$('.op', q), certa = ops[0].dataset.u.split('/')[5];
        ops.find(z => (z.dataset.u.split('/')[4] == certa) == (i % 4 != 0)).click();
        const g = $('.g', q);
        if ($$('.op.ok', q).length != 1 || $$('.op.no', q).length != (i % 4 == 0) || !g || g.hidden) bad.push(q.id);
      });
      const ids = $$('[id]').map(x => x.id);
      return {
        q: Q.length, bad, over: document.documentElement.scrollWidth - innerWidth,
        fc: $$('.rp').filter(x => x.innerHTML.trim()).length, fr: $$('.fr td[role]').length,
        dead: $$('main a[href^="#"]').filter(a => !document.getElementById(a.hash.slice(1))).length,
        dup: ids.length - new Set(ids).size
      };
    });
    A.deepEqual([r.bad, r.dead, r.dup, r.fr, r.fc], [[], 0, 0, 80, 40], JSON.stringify(r));
    A(r.over <= 0, 'pagina mais larga que a tela');
    await p.locator('.fo textarea').first().fill('teste ' + m);
    await p.click('#bp');
    const pl = (await p.innerText('#pnl')).split('\n').filter(Boolean)[1];
    await p.screenshot({ path: pasta + '/u_' + n + m + '.png' });
    await p.click('#hm');
    console.log(n, m, r.q, 'questoes ·', pl);
  }
  // busca em todas as metas
  await p.fill('#bt', 'prazo');
  await p.waitForTimeout(500);
  A(await p.locator('.ach button').count() > 5, 'busca vazia');
  await p.locator('.ach button').last().click();
  A(await p.locator('main').isVisible());
  await p.click('#hm');
  // caderno de erros, filtro, certeza, cartao e lista marcavel
  A(await p.locator('[data-e]').count() > 20, 'caderno de erros vazio');
  await p.locator('[data-e]').first().click();
  A(await p.evaluate(() => {
    const q = $('main .q'), k = q.id.slice(1), f = $('.flt');
    $('.cz [data-v=X]', q).click(); $('[data-v=x]', f).click();
    const um = $$('main .q').filter(x => x.id.slice(1, 4) == k.slice(0, 3) && !x.hidden).length;
    $('[data-v=t]', f).click(); $('.fcs>div').click(); $('.fcs>div .cz [data-v="1"]').click();
    const c = $('.ckb'); if (c) c.click();
    return um == 1 && S.d[k] == 'X' && S.k[0] === 1 && (!c || S.c[0] == 1);
  }), 'recursos novos falharam');
  await p.waitForTimeout(500);
  await p.click('#hm');
  const [dl] = await Promise.all([p.waitForEvent('download'), p.click('#gu')]);
  const cp = pasta + '/copia_' + n + '.json';
  await dl.saveAs(cp);
  const p2 = await (await b.newContext({ viewport: { width: w, height: h } })).newPage(); // outro aparelho
  p2.on('dialog', d => d.accept());
  await p2.goto('file://' + arq);
  await p2.setInputFiles('#fi', cp);
  await p2.waitForFunction(() => $('#ms').textContent == 'Progresso recuperado.');
  A.equal(await p2.innerText('.hero'), await p.innerText('.hero'), 'copia nao devolveu o progresso');
  await p2.close();
  // memoria
  await p.reload();
  const t = await p.innerText('.hero');
  A(/respondidas/.test(t), 'placar geral sumiu');
  await p.click('[data-m="' + ms[0] + '"]');
  A.equal(await p.locator('.fo textarea').first().inputValue(), 'teste ' + ms[0]);
  if (n == 'c') {
    await p.click('#mn');
    await p.locator('#idx a').nth(9).click();
    await p.waitForTimeout(700);
    A(!(await p.locator('#nav').isVisible()), 'menu nao fechou');
    A(await p.evaluate(() => scrollY > 500), 'indice nao levou ao trecho');
  }
  await p.click('#hm');
  if (await p.locator('#tr').count()) {
    await p.click('#tr');
    await p.frameLocator('#fr').locator('text=O que vamos treinar').waitFor({ timeout: 5000 });
    await p.screenshot({ path: pasta + '/u_' + n + 't.png' });
    await p.click('#hm');
    A.equal(await p.locator('#fr').count(), 0);
  }
  await p.click('#ba');
  await p.click('[data-c=esc]');
  await p.screenshot({ path: pasta + '/u_' + n + 'e.png' });
  A.deepEqual(er, []);
  console.log(n, 'ok ·', t.split('\n').pop());
}

(async () => {
  const b = await chromium.launch();
  await Promise.all([roda(b, 390, 844, 'c'), roda(b, 1280, 900, 'd')]);
  await b.close();
})().catch(e => { console.error('FALHOU', e.message); process.exit(1); });
