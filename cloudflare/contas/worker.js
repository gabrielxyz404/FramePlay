// FramePlay contas: subconjunto compatível da API api.strem.io (POST /api/<método>, corpo {type, authKey, ...}, resposta {result} ou {error:{message,code}}).
// Os clientes só trocam o endereço base. Cloudflare Worker + D1 (binding DB). Segredo: ALLOWED_EMAILS (lista separada por vírgulas; registo fechado por omissão).
// Quem é convidado pelo dono (tabela admins) não tem e-mail nem palavra-passe: o código de convite é a chave da conta (codeLogin).
// Variável opcional: EXTRA_ORIGINS (origens extra para CORS, separadas por vírgulas). Nada daqui regista emails, palavras-passe, authKeys, códigos de convite nem addons.

const ORIGINS = ['https://gabrielxyz404.github.io'];
const ITER = 100000;                 // máximo que o WebCrypto do Workers aceita no PBKDF2
const FAIL_PAIR = 5, FAIL_EMAIL = 50, FAIL_IP = 20, WINDOW_MS = 15 * 60 * 1000;   // por e-mail nesta ligação, por e-mail em todas, por ligação
const IDLE_MS = 90 * 24 * 3600 * 1000, TOUCH_MS = 3600 * 1000;   // uma sessão sem uso durante 90 dias deixa de valer; o último uso regista-se no máximo de hora a hora
const MAX_BODY = 8 * 1024 * 1024, MAX_CHANGES = 5000, MAX_ADDONS = 300, CHUNK = 40;
const COLLECTIONS = new Set(['libraryItem']);
// convites: 12 letras/números sem os ambíguos (0 O 1 I) = 60 bits. O primeiro uso (até 30 dias) cria a conta; depois o mesmo código entra nela.
const INVITE_ABC = '23456789ABCDEFGHJKLMNPQRSTUVWXYZ', INVITE_LEN = 12, INVITE_HINT = 2, INVITE_TTL = 30 * 24 * 3600 * 1000, MAX_INVITES = 20, INVITE_NOTE = 40;
const GUEST_MS = 30 * 24 * 3600 * 1000;   // o convidado tem acesso um mês desde que entra; depois só com um código novo do dono, e outro mês
const FAIL_CODE_ALL = 300;   // códigos errados de todos os IPs juntos, na mesma janela: trava tentativas em massa

const enc = new TextEncoder();
const iso = () => new Date().toISOString();
const b64 = (u8) => btoa(String.fromCharCode(...u8));
const unb64 = (s) => Uint8Array.from(atob(s), (c) => c.charCodeAt(0));
const hex = (u8) => [...u8].map((x) => x.toString(16).padStart(2, '0')).join('');
const rand = (n) => crypto.getRandomValues(new Uint8Array(n));

class ApiError extends Error { constructor(message, code) { super(message); this.code = code; } }

async function sha256hex(s) { return hex(new Uint8Array(await crypto.subtle.digest('SHA-256', enc.encode(s)))); }
async function pbkdf2(password, salt, iter) {
  const k = await crypto.subtle.importKey('raw', enc.encode(password), 'PBKDF2', false, ['deriveBits']);
  return new Uint8Array(await crypto.subtle.deriveBits({ name: 'PBKDF2', hash: 'SHA-256', salt, iterations: iter }, k, 256));
}
function same(a, b) { if (a.length !== b.length) return false; let d = 0; for (let i = 0; i < a.length; i++) d |= a[i] ^ b[i]; return d === 0; }
async function hashPass(password) { const salt = rand(16); return `pbkdf2$${ITER}$${b64(salt)}$${b64(await pbkdf2(password, salt, ITER))}`; }
async function checkPass(password, stored) {
  const p = String(stored || '').split('$');
  if (p.length !== 4 || p[0] !== 'pbkdf2') { await pbkdf2(password, rand(16), ITER); return false; }
  return same(await pbkdf2(password, unb64(p[2]), parseInt(p[1], 10)), unb64(p[3]));
}

function corsHeaders(origin) {
  return { 'Access-Control-Allow-Origin': origin, 'Access-Control-Allow-Methods': 'POST, OPTIONS', 'Access-Control-Allow-Headers': 'Content-Type', 'Access-Control-Max-Age': '86400', Vary: 'Origin' };
}
function allowedOrigin(env, origin) {
  if (!origin) return true;   // apps nativas (Java/Swift) não mandam Origin
  return ORIGINS.concat(String(env.EXTRA_ORIGINS || '').split(',').map((s) => s.trim()).filter(Boolean)).includes(origin);
}
function reply(body, origin, status = 200) {
  const h = { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' };
  if (origin) Object.assign(h, corsHeaders(origin));
  return new Response(JSON.stringify(body), { status, headers: h });
}

// ---------- utilizadores e sessões ----------
const normEmail = (e) => String(e || '').trim().toLowerCase();
const userOut = (u) => ({ _id: u.id, email: u.email, fbId: null, avatar: null, gender: null, anonymous: false, dateRegistered: u.created, lastModified: u.created, premium_expire: null });

// dono = quem está na tabela admins. Sem a tabela (schema ainda por aplicar) ninguém é dono e o resto continua a funcionar
async function isAdmin(env, userId) {
  try { return !!(await env.DB.prepare('SELECT 1 AS x FROM admins WHERE user_id = ?').bind(userId).first()); } catch (e) { return false; }
}
// o campo admin só aparece para o dono (as outras contas recebem o mesmo de sempre).
// Contas por código: a coluna email guarda um valor interno sem «@» (nunca é um e-mail nem serve para login); para fora vai vazio, com o nome que o dono lhe deu.
async function userFull(env, u) {
  if (isGuest(u)) {
    const i = await env.DB.prepare('SELECT note, ver, until FROM invites WHERE user_id = ?').bind(u.id).first();
    return { ...userOut({ ...u, email: '' }), name: i ? i.note : '', guest: true, codeVer: i ? i.ver : 0, until: isoMs(i && i.until) };
  }
  return (await isAdmin(env, u.id)) ? { ...userOut(u), admin: true } : userOut(u);
}

const idleSince = () => new Date(Date.now() - IDLE_MS).toISOString();
// que aparelho é, pelo que ele diz de si no User-Agent ('' = não se sabe). Os pedidos nativos do Android são os da TV (e uns poucos do telemóvel, que a página depois corrige)
function deviceOf(ua) {
  if (/GabiFlixWin/.test(ua)) return 'windows';
  if (/GabiFlixApp\/mac/.test(ua)) return 'mac';
  if (/GabiFlixApp\//.test(ua)) return /Mobile/.test(ua) ? 'phone' : 'tablet';
  return /^Dalvik\//.test(ua) ? 'tv' : /^Mozilla\//.test(ua) ? 'web' : '';
}
async function newSession(env, userId, ua, pass) {
  const key = hex(rand(32)), t = iso();
  const res = await env.DB.batch([
    env.DB.prepare('DELETE FROM sessions WHERE user_id = ? AND last_used < ?').bind(userId, idleSince()),
    env.DB.prepare('INSERT INTO sessions (hash, user_id, created, last_used, device) SELECT ?, id, ?, ?, ? FROM users WHERE id = ? AND pass = ?').bind(await sha256hex(key), t, t, deviceOf(ua), userId, pass),
  ]);
  if (!res[1].meta.changes) throw new ApiError('Invalid user or password', 2);   // a palavra-passe mudou a meio da entrada
  return key;
}
const isGuest = (u) => !u.email.includes('@');
const accessEnded = () => new ApiError('Access ended', 18);
async function authed(env, body, ended = false) {
  const k = body.authKey;
  if (typeof k !== 'string' || !/^[0-9a-f]{64}$/.test(k)) throw new ApiError('Session does not exist', 1);
  const h = await sha256hex(k);
  const u = await env.DB.prepare('SELECT u.id, u.email, u.created, s.last_used, s.device FROM sessions s JOIN users u ON u.id = s.user_id WHERE s.hash = ? AND s.last_used >= ?').bind(h, idleSince()).first();
  if (!u) throw new ApiError('Session does not exist', 1);
  const dev = deviceOf(body.ua), known = dev && dev !== u.device && (dev !== 'tv' || !u.device) ? dev : u.device;
  if (known !== u.device || Date.now() - Date.parse(u.last_used) > TOUCH_MS) await env.DB.prepare('UPDATE sessions SET last_used = ?, device = ? WHERE hash = ?').bind(iso(), known, h).run();
  u.session = h;
  // convidados: só dentro do mês. A sessão fica (logout ainda funciona), mas não dá acesso a nada
  if (isGuest(u)) {
    u.invite = await env.DB.prepare('SELECT note, created_by, until FROM invites WHERE user_id = ?').bind(u.id).first();
    if (!ended && !(u.invite && u.invite.until > Date.now())) throw accessEnded();
  }
  return u;
}

// Cada tentativa conta antes de se ver se está certa, numa só instrução (as que chegam ao mesmo tempo também contam). Se acertar, giveBack tira-a.
async function attempt(env, keys) {
  const t = Date.now();
  await env.DB.prepare('DELETE FROM login_attempts WHERE ts < ?').bind(t - WINDOW_MS).run();
  const { results } = await env.DB.prepare(`INSERT INTO login_attempts (k, ts) SELECT json_extract(value, '$[0]'), ? FROM json_each(?)
    WHERE NOT EXISTS (SELECT 1 FROM json_each(?) m WHERE (SELECT COUNT(*) FROM login_attempts a WHERE a.k = json_extract(m.value, '$[0]') AND a.ts > ?) >= json_extract(m.value, '$[1]')) RETURNING n`)
    .bind(t, JSON.stringify(keys), JSON.stringify(keys), t - WINDOW_MS).all();
  if (!results.length) throw new ApiError('Too many attempts, try again later', 429);
  return results.map((r) => r.n);
}
const giveBack = (env, ids) => env.DB.prepare('DELETE FROM login_attempts WHERE n IN (SELECT value FROM json_each(?))').bind(JSON.stringify(ids)).run();

// ---------- métodos ----------
async function login(env, body, ip) {
  const email = normEmail(body.email), pass = typeof body.password === 'string' ? body.password : '';
  if (!email || !pass) throw new ApiError('Invalid user or password', 2);
  const net = await netOf(ip), pair = 'p:' + net + ' ' + email, mine = await attempt(env, [[pair, FAIL_PAIR], ['e:' + email, FAIL_EMAIL], ['i:' + net, FAIL_IP]]);
  const u = await env.DB.prepare('SELECT id, email, pass, created FROM users WHERE email = ?').bind(email).first();
  const ok = await checkPass(pass, u && u.pass);
  if (!u || !ok) throw new ApiError('Invalid user or password', 2);
  await giveBack(env, mine);
  await env.DB.prepare('DELETE FROM login_attempts WHERE k = ?').bind(pair).run();
  return { authKey: await newSession(env, u.id, body.ua, u.pass), user: await userFull(env, u) };
}

async function register(env, body, ip) {
  const email = normEmail(body.email), pass = typeof body.password === 'string' ? body.password : '';
  const allowed = String(env.ALLOWED_EMAILS || '').split(',').map(normEmail).filter(Boolean);
  const mine = await attempt(env, [['i:' + await netOf(ip), FAIL_IP]]);
  if (pass.length < 8 || pass.length > 200) throw new ApiError('Password must have 8 to 200 characters', 4);
  // a mesma resposta para um e-mail fora da lista e para um que já tem conta
  if (!email || !allowed.includes(email) || await env.DB.prepare('SELECT 1 AS x FROM users WHERE email = ?').bind(email).first()) throw new ApiError('Registration is closed', 3);
  const id = hex(rand(12)), t = iso(), stored = await hashPass(pass);
  await env.DB.prepare('INSERT INTO users (id, email, pass, created) VALUES (?, ?, ?, ?)').bind(id, email, stored, t).run();
  await giveBack(env, mine);
  return { authKey: await newSession(env, id, body.ua, stored), user: userOut({ id, email, created: t }) };
}

// ---------- convites (contas por código) ----------
const cleanCode = (v) => String(typeof v === 'string' ? v : '').toUpperCase().replace(/[\s\p{Pd}]+/gu, '');   // espaços, hífenes (e travessões) e maiúsculas não contam
// por usar e ainda válido: não cancelado nem bloqueado, dentro do prazo e criado por alguém que ainda é dono
const INVITE_NEW = 'user_id IS NULL AND cancelled IS NULL AND blocked IS NULL AND expires > ? AND created_by IN (SELECT a.user_id FROM admins a JOIN users o ON o.id = a.user_id)';
const newCode = () => [...rand(INVITE_LEN)].map((x) => INVITE_ABC[x & 31]).join('');
const showCode = (code) => code.match(/.{4}/g).join('-');

// a 1.ª vez cria a conta e começa o mês; depois entra nela, noutros aparelhos, até o mês acabar (erro 18). Um código novo do dono começa outro mês quando for usado. A mesma resposta para errado, cancelado, expirado e bloqueado.
async function codeLogin(env, body, ip) {
  const mine = await attempt(env, [['i:' + await netOf(ip), FAIL_IP], ['g:code', FAIL_CODE_ALL]]);
  const bad = () => new ApiError('Invalid invite code', 13);
  const code = cleanCode(body.code);
  if (code.length !== INVITE_LEN) throw bad();
  const hash = await sha256hex(code), now = Date.now();
  const inv = await env.DB.prepare(`SELECT until FROM invites WHERE hash = ? AND cancelled IS NULL AND blocked IS NULL AND (user_id IS NOT NULL OR (${INVITE_NEW}))`).bind(hash, now).first();
  if (!inv) throw bad();
  await giveBack(env, mine);
  if (inv.until && inv.until <= now) throw accessEnded();
  const id = hex(rand(12)), t = new Date(now).toISOString(), key = hex(rand(32)), keyHash = await sha256hex(key);
  // uma só transação. Dois primeiros usos ao mesmo tempo: o segundo já encontra a conta ligada, não cria outra e entra na mesma.
  // A sessão só nasce se o código continuar a servir nesse instante (um bloqueio a meio não deixa entrar).
  await env.DB.batch([
    env.DB.prepare(`INSERT INTO users (id, email, pass, created) SELECT ?, ?, '!', ? WHERE EXISTS (SELECT 1 FROM invites WHERE hash = ? AND ${INVITE_NEW})`).bind(id, 'convite:' + id, t, hash, now),
    env.DB.prepare('UPDATE invites SET user_id = ?, used = ? WHERE hash = ? AND user_id IS NULL AND EXISTS (SELECT 1 FROM users WHERE id = ?)').bind(id, now, hash, id),
    env.DB.prepare('UPDATE invites SET until = ? WHERE hash = ? AND user_id IS NOT NULL AND until IS NULL AND blocked IS NULL').bind(now + GUEST_MS, hash),
    env.DB.prepare('INSERT INTO sessions (hash, user_id, created, last_used, device) SELECT ?, user_id, ?, ?, ? FROM invites WHERE hash = ? AND user_id IS NOT NULL AND cancelled IS NULL AND blocked IS NULL AND until > ?').bind(keyHash, t, t, deviceOf(body.ua), hash, now),
  ]);
  const u = await env.DB.prepare('SELECT u.id, u.email, u.created FROM sessions s JOIN users u ON u.id = s.user_id WHERE s.hash = ?').bind(keyHash).first();
  if (!u) throw bad();
  return { authKey: key, user: await userFull(env, u) };
}

async function owner(env, body) {
  const u = await authed(env, body);
  if (!(await isAdmin(env, u.id))) throw new ApiError('Not allowed', 403);
  return u;
}
const isoMs = (ms) => (ms ? new Date(ms).toISOString() : null);
function inviteOut(r, now) {
  const state = r.blocked ? 'blocked' : r.user_id ? (!r.until ? 'renewed' : r.until <= now ? 'ended' : 'inuse') : r.cancelled ? 'cancelled' : r.expires <= now ? 'expired' : 'active';
  return { id: r.id, hint: r.hint, note: r.note, state, created: isoMs(r.created), expires: isoMs(r.expires), used: isoMs(r.used), cancelled: isoMs(r.cancelled), blocked: isoMs(r.blocked), until: isoMs(r.until) };
}
async function inviteCreate(env, u, body) {
  const now = Date.now(), id = hex(rand(6)), note = short(body.note, INVITE_NOTE), code = newCode();
  // o INSERT confirma o limite na própria instrução (dois pedidos em paralelo não passam dos 20 por usar)
  const r = await env.DB.prepare(`INSERT INTO invites (id, hash, hint, note, created_by, created, expires)
    SELECT ?, ?, ?, ?, ?, ?, ? WHERE (SELECT COUNT(*) FROM invites WHERE user_id IS NULL AND cancelled IS NULL AND expires > ?) < ${MAX_INVITES}`)
    .bind(id, await sha256hex(code), code.slice(0, INVITE_HINT), note, u.id, now, now + INVITE_TTL, now).run();
  if (!r.meta.changes) throw new ApiError('Invite limit reached', 15);
  // o código em claro só sai nesta resposta; a base guarda o hash
  return { id, code: showCode(code), note, expires: isoMs(now + INVITE_TTL) };
}
async function inviteList(env) {
  const now = Date.now();
  // as contas primeiro: nunca podem ficar de fora da lista (é por ela que se bloqueia)
  const rows = (await env.DB.prepare('SELECT id, hint, note, created, expires, used, cancelled, blocked, until, user_id FROM invites ORDER BY user_id IS NULL, created DESC, rowid DESC LIMIT 500').all()).results;
  return { invites: rows.map((r) => inviteOut(r, now)), max: MAX_INVITES };
}
const notFound = () => new ApiError('Invite not found', 16);
const inviteId = (body) => String(body.id || '');
async function inviteCancel(env, body) {
  const r = await env.DB.prepare('UPDATE invites SET cancelled = ? WHERE id = ? AND user_id IS NULL AND cancelled IS NULL').bind(Date.now(), inviteId(body)).run();
  if (!r.meta.changes) throw notFound();
  return { success: true };
}
async function inviteRename(env, body) {
  const note = short(body.note, INVITE_NOTE);
  const r = await env.DB.prepare('UPDATE invites SET note = ? WHERE id = ?').bind(note, inviteId(body)).run();
  if (!r.meta.changes) throw notFound();
  return { success: true, note };
}
// tira o acesso à conta de um convite: sessões e o que estava a tocar (os dados ficam)
const dropSessions = (env, id) => ['sessions', 'playing'].map((t) => env.DB.prepare(`DELETE FROM ${t} WHERE user_id IN (SELECT user_id FROM invites WHERE id = ?)`).bind(id));
// outro código para a MESMA conta (perdeu o código, voltar a dar acesso a uma bloqueada, ou renovar): o antigo deixa de servir.
// A meio do mês o prazo não muda; com o mês acabado, começa outro quando a pessoa entrar com este código (until = NULL até lá).
async function inviteRenew(env, body) {
  const id = inviteId(body), code = newCode();
  const up = env.DB.prepare('UPDATE invites SET hash = ?, hint = ?, blocked = NULL, ver = ver + 1, until = CASE WHEN until > ? THEN until END WHERE id = ? AND user_id IS NOT NULL').bind(await sha256hex(code), code.slice(0, INVITE_HINT), Date.now(), id);
  const res = await env.DB.batch(body.endSessions === true ? [up, ...dropSessions(env, id)] : [up]);
  if (!res[0].meta.changes) throw notFound();
  return { id, code: showCode(code) };
}
async function inviteBlock(env, body) {
  const id = inviteId(body);
  const res = await env.DB.batch([env.DB.prepare('UPDATE invites SET blocked = ? WHERE id = ? AND user_id IS NOT NULL AND blocked IS NULL').bind(Date.now(), id), ...dropSessions(env, id)]);
  if (!res[0].meta.changes) throw notFound();
  return { success: true };
}

async function logout(env, body) {
  await authed(env, body, true);
  await env.DB.prepare('DELETE FROM sessions WHERE hash = ?').bind(await sha256hex(body.authKey)).run();
  return { success: true };
}

// ---------- palavra-passe e sessões da própria conta ----------
async function passwordChange(env, u, body, ip) {
  noGuest(u);
  const old = typeof body.password === 'string' ? body.password : '', next = typeof body.newPassword === 'string' ? body.newPassword : '';
  if (next.length < 8 || next.length > 200) throw new ApiError('Password must have 8 to 200 characters', 4);
  const mine = await attempt(env, [['c:' + u.id, FAIL_PAIR], ['i:' + await netOf(ip), FAIL_IP]]);
  const cur = await env.DB.prepare('SELECT pass FROM users WHERE id = ?').bind(u.id).first();
  if (!(await checkPass(old, cur && cur.pass))) throw new ApiError('Invalid user or password', 2);
  await giveBack(env, mine);
  // a palavra-passe nova fecha todas as outras sessões; só muda se entretanto ninguém a mudou
  const pass = await hashPass(next);
  const res = await env.DB.batch([
    env.DB.prepare('UPDATE users SET pass = ? WHERE id = ? AND pass = ?').bind(pass, u.id, cur.pass),
    env.DB.prepare('DELETE FROM sessions WHERE user_id = ? AND hash <> ? AND EXISTS (SELECT 1 FROM users WHERE id = ? AND pass = ?)').bind(u.id, u.session, u.id, pass),
  ]);
  if (!res[0].meta.changes) throw new ApiError('Invalid user or password', 2);
  return { success: true, ended: res[1].meta.changes };
}
const sessionId = (hash) => hash.slice(0, 16);   // para a pessoa apontar uma sessão: uma parte do resumo, que não serve para entrar
async function sessionsList(env, u) {
  const rows = (await env.DB.prepare('SELECT hash, created, last_used, device FROM sessions WHERE user_id = ? AND last_used >= ? ORDER BY last_used DESC').bind(u.id, idleSince()).all()).results;
  return { sessions: rows.map((r) => ({ id: sessionId(r.hash), device: r.device, created: r.created, lastUsed: r.last_used, current: r.hash === u.session })) };
}
// id: fecha essa sessão; sem id: fecha todas menos a de quem pede (para sair da própria há o logout)
async function sessionsEnd(env, u, body) {
  const one = body.id !== undefined;
  const r = await env.DB.prepare('DELETE FROM sessions WHERE user_id = ? AND hash <> ?' + (one ? ' AND substr(hash, 1, 16) = ?' : '')).bind(u.id, u.session, ...(one ? [String(body.id)] : [])).run();
  return { success: true, ended: r.meta.changes };
}

async function addonCollectionGet(env, u) {
  const of = (id) => env.DB.prepare('SELECT json, modified FROM addons WHERE user_id = ?').bind(id).first();
  // o convidado usa os addons de quem o convidou, sempre os atuais; se mudar a lista, fica com a sua (a do dono nunca muda)
  const r = (await of(u.id)) || (u.invite ? await of(u.invite.created_by) : null);
  return r ? { addons: JSON.parse(r.json), lastModified: r.modified } : { addons: [], lastModified: u.created };
}
async function addonCollectionSet(env, u, body) {
  if (!Array.isArray(body.addons) || body.addons.length > MAX_ADDONS) throw new ApiError('Invalid addons', 6);
  const json = JSON.stringify(body.addons);
  if (json.length > 2 * 1024 * 1024) throw new ApiError('Addons too large', 6);
  await env.DB.prepare('INSERT INTO addons (user_id, json, modified) VALUES (?, ?, ?) ON CONFLICT(user_id) DO UPDATE SET json = excluded.json, modified = excluded.modified').bind(u.id, json, iso()).run();
  return { success: true };
}

function coll(body) { if (!COLLECTIONS.has(body.collection)) throw new ApiError('Unknown collection', 7); }

// ---------- perfis ----------
const MAX_PROFILES = 5;
const APP_LANGS = new Set(['auto', 'pt', 'en', 'es', 'fr', 'de']), MEDIA_LANGS = new Set(['', 'pt', 'en', 'de', 'es', 'fr', 'it']);
const profOut = (r) => ({ id: r.id, name: r.name, avatar: r.avatar, appLang: r.app_lang, audioLang: r.audio_lang, subLang: r.sub_lang, created: r.created });
const PCOLS = 'id, name, avatar, app_lang, audio_lang, sub_lang, created';
async function profileList(env, u) { return (await env.DB.prepare(`SELECT ${PCOLS} FROM profiles WHERE user_id = ? ORDER BY pos, created`).bind(u.id).all()).results; }
function cleanName(v) {
  const n = typeof v === 'string' ? v.replace(/\s+/g, ' ').trim() : '';
  if (!n || [...n].length > 20) throw new ApiError('Invalid profile name', 9);
  return n;
}
function cleanAvatar(v) { if (typeof v !== 'string' || !/^a([1-9]|1[0-2])$/.test(v)) throw new ApiError('Invalid avatar', 9); return v; }
function cleanLang(v, set) { if (typeof v !== 'string' || !set.has(v)) throw new ApiError('Invalid language', 9); return v; }
// o convidado tem um só perfil, feito aqui com o nome do convite: não cria, não apaga nem escolhe
async function profilesGet(env, u) {
  let l = await profileList(env, u);
  if (!l.length && isGuest(u)) {
    const name = [...u.invite.note].slice(0, 20).join('').trim() || 'Convidado';
    await env.DB.prepare("INSERT INTO profiles (user_id, id, name, avatar, created) SELECT ?, ?, ?, 'a1', ? WHERE NOT EXISTS (SELECT 1 FROM profiles WHERE user_id = ?)").bind(u.id, hex(rand(6)), name, iso(), u.id).run();
    l = await profileList(env, u);
  }
  return { profiles: l.map(profOut), max: isGuest(u) ? 1 : MAX_PROFILES };
}
const noGuest = (u) => { if (isGuest(u)) throw new ApiError('Not allowed', 403); };
async function profileCreate(env, u, body) {
  noGuest(u);
  const name = cleanName(body.name), avatar = cleanAvatar(body.avatar);
  const app = body.appLang === undefined ? 'auto' : cleanLang(body.appLang, APP_LANGS);
  const aud = body.audioLang === undefined ? '' : cleanLang(body.audioLang, MEDIA_LANGS);
  const sub = body.subLang === undefined ? 'pt' : cleanLang(body.subLang, MEDIA_LANGS);
  const have = await profileList(env, u);
  if (have.length >= MAX_PROFILES) throw new ApiError('Profile limit reached', 10);
  const id = hex(rand(6)), t = iso();
  // o INSERT confirma o limite na própria instrução (dois pedidos em paralelo não passam dos 5)
  await env.DB.prepare(`INSERT INTO profiles (user_id, id, name, avatar, app_lang, audio_lang, sub_lang, pos, created)
    SELECT ?, ?, ?, ?, ?, ?, ?, (SELECT COALESCE(MAX(pos) + 1, 0) FROM profiles WHERE user_id = ?), ? WHERE (SELECT COUNT(*) FROM profiles WHERE user_id = ?) < ${MAX_PROFILES}`).bind(u.id, id, name, avatar, app, aud, sub, u.id, t, u.id).run();
  const now = await env.DB.prepare(`SELECT ${PCOLS} FROM profiles WHERE user_id = ? AND id = ?`).bind(u.id, id).first();
  if (!now) throw new ApiError('Profile limit reached', 10);
  return profOut(now);
}
async function profileUpdate(env, u, body) {
  const cur = await env.DB.prepare(`SELECT ${PCOLS} FROM profiles WHERE user_id = ? AND id = ?`).bind(u.id, String(body.id || '')).first();
  if (!cur) throw new ApiError('Profile not found', 11);
  const n = {
    name: body.name === undefined ? cur.name : cleanName(body.name),
    avatar: body.avatar === undefined ? cur.avatar : cleanAvatar(body.avatar),
    app_lang: body.appLang === undefined ? cur.app_lang : cleanLang(body.appLang, APP_LANGS),
    audio_lang: body.audioLang === undefined ? cur.audio_lang : cleanLang(body.audioLang, MEDIA_LANGS),
    sub_lang: body.subLang === undefined ? cur.sub_lang : cleanLang(body.subLang, MEDIA_LANGS),
  };
  await env.DB.prepare('UPDATE profiles SET name = ?, avatar = ?, app_lang = ?, audio_lang = ?, sub_lang = ? WHERE user_id = ? AND id = ?').bind(n.name, n.avatar, n.app_lang, n.audio_lang, n.sub_lang, u.id, cur.id).run();
  return profOut({ ...cur, ...n });
}
async function profileDelete(env, u, body) {
  noGuest(u);
  const id = String(body.id || '');
  if (!(await env.DB.prepare('SELECT 1 AS x FROM profiles WHERE user_id = ? AND id = ?').bind(u.id, id).first())) throw new ApiError('Profile not found', 11);
  await env.DB.batch([env.DB.prepare('DELETE FROM plibrary WHERE user_id = ? AND profile_id = ?').bind(u.id, id), env.DB.prepare('DELETE FROM profiles WHERE user_id = ? AND id = ?').bind(u.id, id)]);
  return { success: true };
}

// A biblioteca é por perfil quando o pedido traz profileId (tem de ser um perfil desta conta). Sem profileId (apps antigas) fica a tabela library de sempre.
async function scope(env, u, body) {
  if (body.profileId === undefined || body.profileId === null) return { t: 'library', w: 'user_id = ?', a: [u.id], cols: '', vals: [] };
  const id = typeof body.profileId === 'string' ? body.profileId : '';
  if (!id || !(await env.DB.prepare('SELECT 1 AS x FROM profiles WHERE user_id = ? AND id = ?').bind(u.id, id).first())) throw new ApiError('Profile not found', 11);
  return { t: 'plibrary', w: 'user_id = ? AND profile_id = ?', a: [u.id, id], cols: 'profile_id, ', vals: [id] };
}

async function datastoreGet(env, u, body) {
  coll(body);
  const sc = await scope(env, u, body);
  let rows;
  if (body.all) rows = (await env.DB.prepare(`SELECT data FROM ${sc.t} WHERE ${sc.w}`).bind(...sc.a).all()).results;
  else {
    const ids = Array.isArray(body.ids) ? body.ids.filter((x) => typeof x === 'string').slice(0, 500) : [];
    rows = [];
    for (let i = 0; i < ids.length; i += CHUNK) {
      const part = ids.slice(i, i + CHUNK);
      rows.push(...(await env.DB.prepare(`SELECT data FROM ${sc.t} WHERE ${sc.w} AND id IN (${part.map(() => '?').join(',')})`).bind(...sc.a, ...part).all()).results);
    }
  }
  return rows.map((r) => JSON.parse(r.data));
}
async function datastorePut(env, u, body) {
  coll(body);
  const ch = body.changes;
  if (!Array.isArray(ch) || ch.length > MAX_CHANGES) throw new ApiError('Invalid changes', 8);
  const sc = await scope(env, u, body), key = sc.t === 'plibrary' ? 'user_id, profile_id, id' : 'user_id, id';
  const sql = `INSERT INTO ${sc.t} (user_id, ${sc.cols}id, type, name, poster, mtime, removed, data) VALUES (?, ${sc.vals.map(() => '?, ').join('')}?, ?, ?, ?, ?, ?, ?)
    ON CONFLICT(${key}) DO UPDATE SET type = excluded.type, name = excluded.name, poster = excluded.poster, mtime = excluded.mtime, removed = excluded.removed, data = excluded.data
    WHERE excluded.mtime >= ${sc.t}.mtime`;   // a alteração mais recente ganha
  const t = iso(), st = [];
  for (const it of ch) {
    if (!it || typeof it !== 'object' || typeof it._id !== 'string' || !it._id || it._id.length > 200) throw new ApiError('Invalid item', 8);
    const mtime = typeof it._mtime === 'string' && it._mtime ? it._mtime : t;
    const obj = Object.assign({}, it, { _mtime: mtime });
    st.push(env.DB.prepare(sql).bind(u.id, ...sc.vals, it._id, String(it.type || ''), String(it.name || ''), String(it.poster || ''), mtime, it.removed ? 1 : 0, JSON.stringify(obj)));
  }
  for (let i = 0; i < st.length; i += CHUNK) await env.DB.batch(st.slice(i, i + CHUNK));
  return { success: true };
}
async function datastoreMeta(env, u, body) {
  coll(body);
  const sc = await scope(env, u, body);
  return (await env.DB.prepare(`SELECT id, mtime FROM ${sc.t} WHERE ${sc.w}`).bind(...sc.a).all()).results.map((r) => [r.id, r.mtime]);
}

// ---------- em uso (o Real-Debrid aceita 1 reprodução por conta, o TorBox 5): só informa, nunca para nada ----------
const PLAY_TTL = 180 * 1000, MAX_PLAYS = 20;
const PROVIDERS = new Set(['rd', 'tb']), DEVICES = new Set(['tv', 'phone', 'mac', 'web']);
const short = (v, n) => [...String(typeof v === 'string' ? v : '').replace(/\s+/g, ' ').trim()].slice(0, n).join('');
function cleanDevice(v) { if (typeof v !== 'string' || !/^[A-Za-z0-9_-]{8,40}$/.test(v)) throw new ApiError('Invalid device', 12); return v; }
// a internet de onde vem o pedido (IPv4 inteiro; IPv6 só a parte da casa, /64), guardada só como hash
async function netOf(ip) {
  const v6 = String(ip).includes(':');
  if (!v6) return (await sha256hex('net:' + ip)).slice(0, 16);
  const [a, b] = String(ip).toLowerCase().split('::'), l = a ? a.split(':') : [], r = b ? b.split(':') : [];
  const full = b === undefined ? l : [...l, ...Array(Math.max(0, 8 - l.length - r.length)).fill('0'), ...r];
  return (await sha256hex('net:' + full.slice(0, 4).map((x) => parseInt(x || '0', 16)).join(':'))).slice(0, 16);
}
async function playingStart(env, u, body, ip) {
  if (!PROVIDERS.has(body.provider) || !DEVICES.has(body.device)) throw new ApiError('Invalid playback', 12);
  const dev = cleanDevice(body.deviceId), id = hex(rand(12)), now = Date.now();
  await env.DB.batch([
    // um aparelho toca uma coisa de cada vez: a reprodução anterior dele sai, e as que expiraram também
    env.DB.prepare('DELETE FROM playing WHERE user_id = ? AND (device_id = ? OR beat < ?)').bind(u.id, dev, now - PLAY_TTL),
    env.DB.prepare('INSERT INTO playing (user_id, play_id, provider, profile_id, profile_name, device, device_id, title, beat, net) SELECT ?, ?, ?, ?, ?, ?, ?, ?, ?, ? WHERE (SELECT COUNT(*) FROM playing WHERE user_id = ?) < ' + MAX_PLAYS)
      .bind(u.id, id, body.provider, short(body.profileId, 24), short(body.profileName, 20), body.device, dev, short(body.title, 200), now, await netOf(ip), u.id),
  ]);
  return { playId: id, ttl: PLAY_TTL / 1000 };
}
// ok=false: a reprodução já expirou (aparelho suspenso) e o cliente volta a fazer playingStart
async function playingBeat(env, u, body) {
  const id = String(body.playId || ''), now = Date.now();
  if (!(await env.DB.prepare('SELECT 1 AS x FROM playing WHERE user_id = ? AND play_id = ? AND beat >= ?').bind(u.id, id, now - PLAY_TTL).first())) return { ok: false };
  await env.DB.prepare('UPDATE playing SET beat = ? WHERE user_id = ? AND play_id = ?').bind(now, u.id, id).run();
  return { ok: true };
}
async function playingStop(env, u, body) {
  await env.DB.prepare('DELETE FROM playing WHERE user_id = ? AND play_id = ?').bind(u.id, String(body.playId || '')).run();
  return { success: true };
}
// o que está a tocar na conta, menos no aparelho que pergunta. O dono e os seus convidados usam os mesmos Real-Debrid e TorBox, por isso contam juntos; de uma conta para a outra
// só se diz que o serviço está em uso (nunca quem nem o quê). O limite do Real-Debrid é por ligação à internet: o que toca na mesma internet de quem pergunta não conta.
async function playingList(env, u, body, ip) {
  const dev = typeof body.deviceId === 'string' ? body.deviceId : '';
  const root = u.invite ? u.invite.created_by : u.id, ids = new Set([u.id, root]), net = await netOf(ip);
  try { (await env.DB.prepare('SELECT user_id FROM invites WHERE created_by = ? AND user_id IS NOT NULL').bind(root).all()).results.forEach((x) => ids.add(x.user_id)); } catch (e) { /* sem a tabela de convites não há convidados */ }
  const rows = (await env.DB.prepare('SELECT user_id, provider, profile_id, profile_name, device, title, net FROM playing WHERE user_id IN (SELECT value FROM json_each(?)) AND device_id <> ? AND beat >= ? ORDER BY beat DESC').bind(JSON.stringify([...ids]), dev, Date.now() - PLAY_TTL).all()).results
    .filter((r) => r.provider !== 'rd' || r.net !== net);
  return { playing: rows.map((r) => (r.user_id !== u.id ? { provider: r.provider, profileId: '', profileName: '', device: r.device, title: '' } : { provider: r.provider, profileId: r.profile_id, profileName: r.profile_name, device: r.device, title: r.title })) };
}

// ---------- legendas traduzidas (o telemóvel, o Mac ou o PC traduz; os outros aparelhos da conta, como a TV, vão buscá-la) ----------
const MAX_SRT = 400000, MAX_SUBS = 500;
function subKey(body) {
  if (typeof body.title !== 'string' || !/^[A-Za-z0-9_-]{1,40}(:\d{1,4}){0,2}$/.test(body.title)) throw new ApiError('Invalid title', 17);
  if (!body.lang) throw new ApiError('Invalid language', 9);
  return [body.title, cleanLang(body.lang, MEDIA_LANGS)];
}
async function subtitlePut(env, u, body) {
  const [title, lang] = subKey(body), srt = body.srt, now = Date.now();
  if (typeof srt !== 'string' || srt.length > MAX_SRT || !/\d\d:\d\d:\d\d,\d{3} --> \d\d:\d\d:\d\d,\d{3}/.test(srt)) throw new ApiError('Invalid subtitle', 17);
  await env.DB.batch([
    env.DB.prepare('INSERT INTO subtitles (user_id, title, lang, file, srt, updated) VALUES (?, ?, ?, ?, ?, ?) ON CONFLICT(user_id, title, lang) DO UPDATE SET file = excluded.file, srt = excluded.srt, updated = excluded.updated')
      .bind(u.id, title, lang, short(body.file, 200), srt, now),
    // as mais antigas saem quando a conta passa do limite
    env.DB.prepare(`DELETE FROM subtitles WHERE user_id = ? AND rowid NOT IN (SELECT rowid FROM subtitles WHERE user_id = ? ORDER BY updated DESC LIMIT ${MAX_SUBS})`).bind(u.id, u.id),
  ]);
  return { success: true };
}
// srt null = esta conta ainda não tem tradução deste título
async function subtitleGet(env, u, body) {
  const r = await env.DB.prepare('SELECT srt, file FROM subtitles WHERE user_id = ? AND title = ? AND lang = ?').bind(u.id, ...subKey(body)).first();
  return r ? { srt: r.srt, file: r.file } : { srt: null };
}

const METHODS = {
  subtitlePut: async (env, b) => subtitlePut(env, await authed(env, b), b),
  subtitleGet: async (env, b) => subtitleGet(env, await authed(env, b), b),
  login: (env, b, ip) => login(env, b, ip),
  register: (env, b, ip) => register(env, b, ip),
  codeLogin: (env, b, ip) => codeLogin(env, b, ip),
  logout: (env, b) => logout(env, b),
  passwordChange: async (env, b, ip) => passwordChange(env, await authed(env, b), b, ip),
  sessionsList: async (env, b) => sessionsList(env, await authed(env, b)),
  sessionsEnd: async (env, b) => sessionsEnd(env, await authed(env, b), b),
  getUser: async (env, b) => userFull(env, await authed(env, b)),
  inviteCreate: async (env, b) => inviteCreate(env, await owner(env, b), b),
  inviteList: async (env, b) => { await owner(env, b); return inviteList(env); },
  inviteCancel: async (env, b) => { await owner(env, b); return inviteCancel(env, b); },
  inviteRename: async (env, b) => { await owner(env, b); return inviteRename(env, b); },
  inviteRenew: async (env, b) => { await owner(env, b); return inviteRenew(env, b); },
  inviteBlock: async (env, b) => { await owner(env, b); return inviteBlock(env, b); },
  addonCollectionGet: async (env, b) => addonCollectionGet(env, await authed(env, b)),
  addonCollectionSet: async (env, b) => addonCollectionSet(env, await authed(env, b), b),
  datastoreGet: async (env, b) => datastoreGet(env, await authed(env, b), b),
  datastorePut: async (env, b) => datastorePut(env, await authed(env, b), b),
  datastoreMeta: async (env, b) => datastoreMeta(env, await authed(env, b), b),
  profilesGet: async (env, b) => profilesGet(env, await authed(env, b)),
  profileCreate: async (env, b) => profileCreate(env, await authed(env, b), b),
  profileUpdate: async (env, b) => profileUpdate(env, await authed(env, b), b),
  profileDelete: async (env, b) => profileDelete(env, await authed(env, b), b),
  playingStart: async (env, b, ip) => playingStart(env, await authed(env, b), b, ip),
  playingBeat: async (env, b) => playingBeat(env, await authed(env, b), b),
  playingStop: async (env, b) => playingStop(env, await authed(env, b), b),
  playingList: async (env, b, ip) => playingList(env, await authed(env, b), b, ip),
};

export default {
  async fetch(req, env) {
    const origin = req.headers.get('Origin') || '';
    if (!allowedOrigin(env, origin)) return new Response('{"error":{"message":"Origin not allowed","code":403}}', { status: 403, headers: { 'Content-Type': 'application/json' } });
    const o = origin || null;
    if (req.method === 'OPTIONS') return new Response(null, { status: 204, headers: o ? corsHeaders(o) : {} });
    const m = /^\/api\/([A-Za-z]+)$/.exec(new URL(req.url).pathname);
    if (req.method !== 'POST' || !m) return reply({ error: { message: 'Not found', code: 404 } }, o, 404);
    const fn = Object.prototype.hasOwnProperty.call(METHODS, m[1]) ? METHODS[m[1]] : null;
    if (!fn) return reply({ error: { message: 'Method not supported', code: 404 } }, o);
    try {
      const raw = await req.text();
      if (raw.length > MAX_BODY) throw new ApiError('Request too large', 413);
      let body; try { body = JSON.parse(raw); } catch (e) { throw new ApiError('Invalid JSON', 400); }
      if (!body || typeof body !== 'object' || Array.isArray(body)) throw new ApiError('Invalid request', 400);
      const ip = req.headers.get('CF-Connecting-IP') || 'local';
      body.ua = req.headers.get('User-Agent') || '';
      return reply({ result: await fn(env, body, ip) }, o);
    } catch (e) {
      if (e instanceof ApiError) return reply({ error: { message: e.message, code: e.code } }, o);
      return reply({ error: { message: 'Internal error', code: 500 } }, o, 500);   // sem detalhes nem registo de dados
    }
  },
};
