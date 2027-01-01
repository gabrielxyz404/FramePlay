// FramePlay logótipos: entrega os logótipos dos serviços só a quem tem sessão iniciada. Os ficheiros estão na tabela `logos` da base das contas, nunca neste repositório.
// POST / {authKey, alvo:'web'|'tv', v?} -> {result:{v, mapa, f:{caminho: data URL}}}, ou {result:{v, igual:true}} se `v` já é a versão atual. Sem sessão válida: {error:{code:1}}.
// Worker à parte do das contas: se falhar, ou for apagado, o login não muda e as apps mostram os nomes. Só lê; não regista chaves.
const ORIGIN = 'https://gabrielxyz404.github.io';
const IDLE_MS = 90 * 24 * 3600 * 1000;   // as mesmas regras de sessão do Worker das contas
const FILES = {
  web: "path LIKE 'web/%' OR (path LIKE 'marcas/%' AND path NOT LIKE '%-escuro.png')",
  tv: "path LIKE 'tv/%'",
};

export default {
  async fetch(req, env) {
    const origin = req.headers.get('Origin');
    const h = { 'Content-Type': 'application/json', 'Cache-Control': 'no-store', Vary: 'Origin' };
    if (origin === ORIGIN) Object.assign(h, { 'Access-Control-Allow-Origin': ORIGIN, 'Access-Control-Allow-Methods': 'POST, OPTIONS', 'Access-Control-Allow-Headers': 'Content-Type', 'Access-Control-Max-Age': '86400' });
    const out = (body, status = 200) => new Response(JSON.stringify(body), { status, headers: h });
    if (origin && origin !== ORIGIN) return out({ error: { message: 'Origin not allowed', code: 403 } }, 403);   // as apps nativas não mandam Origin
    if (req.method === 'OPTIONS') return new Response(null, { status: 204, headers: h });
    if (req.method !== 'POST') return out({ error: { message: 'Method not allowed', code: 405 } }, 405);
    let body = null;
    try { body = JSON.parse((await req.text()).slice(0, 1000)); } catch (e) { /* corpo inválido: sem sessão */ }
    const key = body && body.authKey;
    const none = { error: { message: 'Session does not exist', code: 1 } };
    if (typeof key !== 'string' || !/^[0-9a-f]{64}$/.test(key)) return out(none);
    try {
      const hash = [...new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(key)))].map((x) => x.toString(16).padStart(2, '0')).join('');
      if (!(await env.DB.prepare(`SELECT 1 AS x FROM sessions s JOIN users u ON u.id = s.user_id LEFT JOIN invites i ON i.user_id = u.id
        WHERE s.hash = ? AND s.last_used >= ? AND (instr(u.email, '@') > 0 OR i.until > ?)`).bind(hash, new Date(Date.now() - IDLE_MS).toISOString(), Date.now()).first())) return out(none);
      const map = await env.DB.prepare("SELECT dados, versao FROM logos WHERE path = 'mapa.json'").first();
      if (!map) return out({ error: { message: 'No logos', code: 404 } });
      if (body.v === map.versao) return out({ result: { v: map.versao, igual: true } });
      const { results } = await env.DB.prepare(`SELECT path, tipo, dados FROM logos WHERE ${FILES[body.alvo === 'tv' ? 'tv' : 'web']}`).all();
      const f = {};
      for (const r of results) f[r.path] = `data:${r.tipo};base64,${r.dados}`;
      return out({ result: { v: map.versao, mapa: JSON.parse(map.dados), f } });
    } catch (e) { return out({ error: { message: 'Internal error', code: 500 } }, 500); }
  },
};
