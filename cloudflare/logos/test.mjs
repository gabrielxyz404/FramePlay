import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { DatabaseSync } from 'node:sqlite';
import { readFileSync } from 'node:fs';
import worker from './worker.js';

const KEY = 'a'.repeat(64);
function mk() {
  const db = new DatabaseSync(':memory:');
  db.exec(readFileSync(new URL('../contas/schema.sql', import.meta.url), 'utf8') + readFileSync(new URL('./schema.sql', import.meta.url), 'utf8'));
  db.exec("INSERT INTO users VALUES ('u1', 'a@exemplo.pt', 'x', '2026-12-01')");
  db.prepare('INSERT INTO sessions (hash, user_id, created, last_used) VALUES (?, ?, ?, ?)').run(createHash('sha256').update(KEY).digest('hex'), 'u1', new Date().toISOString(), new Date().toISOString());
  const ins = db.prepare('INSERT INTO logos VALUES (?, ?, ?, ?)');
  ins.run('mapa.json', 'application/json', '{"x":{"web":"web/x.png","tv":"tv/x.png","a":2}}', 'v1');
  for (const p of ['web/x.png', 'tv/x.png', 'marcas/m.png', 'marcas/m-escuro.png']) ins.run(p, 'image/png', 'AAAA', 'v1');
  const stmt = (sql, a = []) => ({ bind: (...b) => stmt(sql, b), first: async () => db.prepare(sql).get(...a) ?? null, all: async () => ({ results: db.prepare(sql).all(...a) }) });
  return { raw: db, DB: { prepare: (s) => stmt(s) } };
}
async function call(env, body, headers = {}, method = 'POST') {
  const r = await worker.fetch(new Request('https://x.test/', { method, headers, body: method === 'POST' ? JSON.stringify(body) : undefined }), env);
  const t = await r.text();
  return { status: r.status, headers: r.headers, ...(t ? JSON.parse(t) : {}) };
}

test('sem sessão válida não sai nenhuma imagem', async () => {
  const env = mk();
  for (const b of [null, {}, { authKey: 'x' }, { authKey: 'b'.repeat(64) }, { authKey: [KEY] }, { authKey: KEY.toUpperCase() }]) {
    const r = await call(env, b); assert.equal(r.error.code, 1); assert.equal(r.result, undefined);
  }
  assert.equal((await call(env, null, {}, 'GET')).status, 405);
});
test('com sessão: a web e a TV recebem só os seus ficheiros', async () => {
  const env = mk();
  const w = await call(env, { authKey: KEY, alvo: 'web' });
  assert.deepEqual(Object.keys(w.result.f).sort(), ['marcas/m.png', 'web/x.png']);
  assert.equal(w.result.f['web/x.png'], 'data:image/png;base64,AAAA'); assert.equal(w.result.mapa.x.a, 2);
  assert.deepEqual(Object.keys((await call(env, { authKey: KEY, alvo: 'tv' })).result.f), ['tv/x.png']);
});
test('a mesma versão não volta a mandar as imagens', async () => {
  assert.deepEqual((await call(mk(), { authKey: KEY, v: 'v1' })).result, { v: 'v1', igual: true });
});
test('CORS só para o site', async () => {
  const env = mk();
  assert.equal((await call(env, { authKey: KEY }, { Origin: 'https://outro.test' })).status, 403);
  assert.equal((await call(env, null, { Origin: 'https://gabrielxyz404.github.io' }, 'OPTIONS')).status, 204);
  assert.equal((await call(env, { authKey: KEY }, { Origin: 'https://gabrielxyz404.github.io' })).headers.get('access-control-allow-origin'), 'https://gabrielxyz404.github.io');
});
test('segue as regras de sessão das contas: prazo do convidado e sessão sem uso', async () => {
  const env = mk();
  env.raw.exec("UPDATE users SET email = 'convite:u1'; INSERT INTO invites (id, hash, hint, created_by, created, expires, user_id, until) VALUES ('i', 'h', 'AB', 'u0', 0, 0, 'u1', 9e15)");
  assert.ok((await call(env, { authKey: KEY })).result);
  env.raw.exec('UPDATE invites SET until = 1'); assert.equal((await call(env, { authKey: KEY })).error.code, 1);
  env.raw.exec("UPDATE users SET email = 'a@exemplo.pt'"); assert.ok((await call(env, { authKey: KEY })).result);
  env.raw.exec("UPDATE sessions SET last_used = '2020-01-01'"); assert.equal((await call(env, { authKey: KEY })).error.code, 1);
});
