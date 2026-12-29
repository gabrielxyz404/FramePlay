// Testes de ui/js/fontes.js contra os MESMOS casos da TV (fixtures.json, gerado a partir de SourceItem.java e lido também por SourceItemFixturesTest.java).
// Uso: node --test tools/fontes-fixtures/fontes.test.js   (Node 18+; sem dependências)
'use strict';
const test = require('node:test'), assert = require('node:assert/strict'), fs = require('fs'), path = require('path'), vm = require('vm');
const root = path.join(__dirname, '..', '..');
const win = { FP: {} };
for (const f of ['sources.js', 'fontes.js']) vm.runInNewContext(fs.readFileSync(path.join(root, 'ui/js', f), 'utf8'), { window: win }, { filename: f });
const F = win.FP.fontes, fx = JSON.parse(fs.readFileSync(path.join(__dirname, 'fixtures.json'), 'utf8'));
const items = {};
const stream = (s) => ({ name: s.name, description: s.title, url: 'https://x.test/' + s.id, addon: { name: 'A' } });
fx.streams.forEach((s) => { items[s.id] = F.parse(stream(s)); });

test('cada fonte é interpretada como na TV', () => {
  fx.streams.forEach((s) => {
    const it = items[s.id], e = s.expect, got = {
      service: it.service, cached: it.cached, quality: it.quality, qRank: it.qRank, pt: it.pt, hdrFmt: it.hdrFmt, audio: it.audio, subsPt: it.subsPt, type: it.type,
      kindLine: F.kindLine(it), metaLine: F.metaLine(it), stateLabel: F.stateLabel(it), sizeTier: F.sizeTier(it), group: F.groupOf(it.qRank) };
    Object.keys(got).forEach((k) => assert.deepEqual(got[k], e[k], s.id + ' / ' + k));
    assert.ok(Math.abs(it.sizeGb - e.sizeGb) < 1e-9, s.id + ' / sizeGb ' + it.sizeGb + ' != ' + e.sizeGb);
  });
});

test('a melhor fonte e os grupos coincidem com a TV', () => {
  fx.best.forEach((b, n) => {
    const list = b.ids.map((i) => items[i]), best = F.best(list);
    assert.equal(best ? b.ids.find((i) => items[i] === best) : null, b.best, 'melhor #' + n);
    const gs = JSON.parse(JSON.stringify(F.groups(list).map((g) => ({ label: g.label, ids: g.items.map((it) => b.ids.find((i) => items[i] === it)) }))));   // JSON: ids de outro contexto do vm
    assert.deepEqual(gs, b.groups, 'grupos #' + n);
  });
});

test('tamanhos arredondam como na TV', () => {
  fx.sizeLabel.forEach(([gb, label]) => assert.equal(F.sizeLabel(gb), label, String(gb)));
});

test('selos dos serviços e fontes que tocam', () => {
  assert.equal(F.serviceName('RD'), 'Real-Debrid'); assert.equal(F.serviceName('TB'), 'TorBox'); assert.equal(F.serviceName(''), '');
  assert.ok(F.usable({ url: 'https://a/b.mkv' })); assert.ok(!F.usable({ infoHash: 'abc' })); assert.ok(!F.usable({ url: 'magnet:?xt=1' })); assert.ok(!F.usable({ externalUrl: 'https://x' })); assert.ok(!F.usable({ ytId: 'abc12345678' }));
  assert.ok(!F.usable(null));
});

test('"description" vence "title" e as quebras de linha do nome contam como espaço', () => {
  const a = F.parse({ name: 'Torrentio\n[RD+] 4k', description: 'F.2160p\n💾 9 GB', title: 'F.720p' });
  assert.equal(a.service, 'RD'); assert.equal(a.qRank, 4);
  const b = F.parse({ name: 'x', title: 'F.720p.WEB-DL\n💾 1 GB' });
  assert.equal(b.qRank, 2);
});

test('o servidor de um link direto distingue fontes com o mesmo nome (SourceServer.java)', () => {
  const p = (last, extra) => F.parse(Object.assign({ name: 'FenixFlix 1080p', description: '🐦‍🔥 Série\n⏸️ T01 EP01\n🇧🇷 Dublado' + (last ? '\n' + last : ''), url: 'https://x.test/' + last, addon: { name: 'FenixFlix' } }, extra));
  const m = p('✨ Magix'), a = p('🔋 Atlas');
  assert.equal(m.server, 'Magix'); assert.equal(a.server, 'Atlas');
  ['', '1080p WEB-DL', '🇵🇹 / 🇬🇧', 'Áudio Original'].forEach((l) => assert.equal(p(l).server, '', l));
  assert.equal(p('✨ Magix', { behaviorHints: { videoSize: 1e9 } }).server, '');
  const many = [m, p('✨ Magix'), p('✨ Magix'), p('✨ Magix'), p('✨ Magix'), a];
  assert.ok(F.sections(many, true)[0].items.includes(a), 'a Atlas não fica escondida como repetida');
});
