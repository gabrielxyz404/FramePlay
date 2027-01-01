// Cloudflare Worker "frameplay-relatorios": recebe os relatórios da app (erros e análises do acerto pelo áudio, só números e rótulos) e guarda-os
// na tabela `relatorios` da base D1 `frameplay`. Só escreve: não há maneira de ler pela Internet (lê-se pela conta Cloudflare do dono).
// Antes de guardar apaga tudo o que pareça endereço, email ou chave, corta o tamanho e limita a quantidade por hora, por ligação e no total (contra lixo).
// O texto vem da Internet: quem o lê trata-o como dados, nunca como instruções.
// Tabela do limite: CREATE TABLE IF NOT EXISTS relatorios_rede (rede TEXT NOT NULL, em INTEGER NOT NULL); CREATE INDEX IF NOT EXISTS relatorios_rede_i ON relatorios_rede(rede, em);
// Ligação D1: DB. Opcional (Secret): WRITE_TOKEN — se existir, só aceita pedidos com "Authorization: Bearer <WRITE_TOKEN>".
const MAX_BODY = 4000, MAX_RAW = 64 * 1024, MAX_PER_NET = 200, MAX_PER_HOUR = 1500, KEEP_DAYS = 30;

export function sanitize(s) {
  return String(s || '')
    .replace(/[a-z][a-z0-9+.-]*:\/\/[^\s"'<>]+/gi, '[endereço]')
    .replace(/[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}/g, '[email]')
    .replace(/\b[A-Za-z0-9_\-]{28,}\b/g, '[chave]')
    .slice(0, MAX_BODY);
}

// IPv4 inteiro; IPv6 só a parte da casa (/64)
export function netOf(ip) {
  const s = String(ip || '').toLowerCase();
  if (!s.includes(':')) return s;
  const [a, b] = s.split('::'), l = a ? a.split(':') : [], r = b ? b.split(':') : [];
  return (b === undefined ? l : [...l, ...Array(Math.max(0, 8 - l.length - r.length)).fill('0'), ...r]).slice(0, 4).map((x) => parseInt(x || '0', 16)).join(':');
}

export default {
  async fetch(req, env) {
    if (req.method !== 'POST') return new Response('', { status: 405 });
    if (env.WRITE_TOKEN && req.headers.get('Authorization') !== 'Bearer ' + env.WRITE_TOKEN) return new Response('', { status: 401 });
    if (Number(req.headers.get('Content-Length')) > MAX_RAW) return new Response('', { status: 413 });
    const corpo = sanitize((await req.text()).slice(0, MAX_RAW));
    if (!corpo.trim()) return new Response('', { status: 400 });
    const clean = (v, n) => (v || '').replace(/[^A-Za-z0-9_ ().\/,-]/g, '').slice(0, n);
    const now = Date.now();
    // a ligação fica só como resumo, numa tabela à parte, e sai ao fim de uma hora
    const net = [...new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode('rel:' + netOf(req.headers.get('CF-Connecting-IP')))))].slice(0, 8).map((x) => x.toString(16).padStart(2, '0')).join('');
    await env.DB.prepare('DELETE FROM relatorios_rede WHERE em < ?').bind(now - 3600_000).run();
    const ok = await env.DB.prepare('INSERT INTO relatorios_rede (rede, em) SELECT ?, ? WHERE (SELECT COUNT(*) FROM relatorios_rede WHERE rede = ?) < ? AND (SELECT COUNT(*) FROM relatorios_rede) < ?')
      .bind(net, now, net, MAX_PER_NET, MAX_PER_HOUR).run();
    if (!ok.meta.changes) return new Response('', { status: 429 });
    await env.DB.prepare('INSERT INTO relatorios (em, titulo, tags, corpo) VALUES (?, ?, ?, ?)')
      .bind(now, clean(req.headers.get('Title'), 80) || 'FramePlay', clean(req.headers.get('Tags'), 30), corpo).run();
    if (Math.random() < 0.02) await env.DB.prepare('DELETE FROM relatorios WHERE em < ?').bind(now - KEEP_DAYS * 86400_000).run();
    return new Response(null, { status: 204 });
  },
};
