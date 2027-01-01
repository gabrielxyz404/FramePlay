// node --no-warnings --test tools/relatorios/test.mjs   (D1 falso com node:sqlite)
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { DatabaseSync } from 'node:sqlite';
import worker, { netOf } from './worker-d1.js';
function mk() {
  const db = new DatabaseSync(':memory:');
  db.exec('CREATE TABLE relatorios (id INTEGER PRIMARY KEY AUTOINCREMENT, em INTEGER NOT NULL, titulo TEXT, tags TEXT, corpo TEXT NOT NULL, lido INTEGER NOT NULL DEFAULT 0); CREATE TABLE relatorios_rede (rede TEXT NOT NULL, em INTEGER NOT NULL)');
  const stmt = (sql, a = []) => ({ bind: (...b) => stmt(sql, b), run: async () => ({ meta: { changes: Number(db.prepare(sql).run(...a).changes) } }) });
  return { raw: db, DB: { prepare: (s) => stmt(s) } };
}
const manda = async (env, ip, body = 'ARRANQUE 1234 ms') => (await worker.fetch(new Request('https://x.test/', { method: 'POST', headers: { 'CF-Connecting-IP': ip, Title: 'FramePlay' }, body }), env)).status;
test('guarda o relatório limpo, sem a ligação em claro', async () => {
  const env = mk(); assert.equal(await manda(env, '1.2.3.4', 'erro em https://x.test/chave de a@b.pt'), 204);
  assert.equal(env.raw.prepare('SELECT corpo FROM relatorios').get().corpo, 'erro em [endereço] de [email]');
  assert.match(env.raw.prepare('SELECT rede FROM relatorios_rede').get().rede, /^[0-9a-f]{16}$/);
  assert.equal(await manda(env, '1.2.3.4', ' '), 400);
});
test('uma ligação cheia não trava as outras, e volta a poder ao fim de uma hora', async () => {
  const env = mk(); const r = await Promise.all(Array.from({ length: 230 }, () => manda(env, '1.2.3.4')));
  assert.equal(r.filter((x) => x === 204).length, 200); assert.equal(await manda(env, '5.6.7.8'), 204);
  env.raw.exec('UPDATE relatorios_rede SET em = em - 3700000'); assert.equal(await manda(env, '1.2.3.4'), 204);
});
test('IPv6 conta por casa', () => { assert.equal(netOf('2001:db8:1:2::1'), netOf('2001:DB8:1:2:ffff::9')); assert.notEqual(netOf('2001:db8:1:2::1'), netOf('2001:db8:1:3::1')); });
