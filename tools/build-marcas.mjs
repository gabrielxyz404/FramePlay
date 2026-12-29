// Marvel, National Geographic e DC completos: junta a data/disney-marvel*.json e data/disney-natgeo*.json tudo o que existe, esteja ou não no Disney+ de Portugal ou do Brasil
// (os Homem-Aranha da Sony, Venom, Blade, Hulk…; os documentários e séries do National Geographic que o Disney+ não tem).
// De onde vêm os títulos: as listas da Wikipédia e a Wikidata (filmes e séries com personagens da Marvel; canal ou estúdio National Geographic). O nome, a sinopse e a capa em português vêm do
// JustWatch, pelo código IMDb; o que lá não existe fica de fora. Cache em data/cache/marcas.json (numa pasta à parte: os outros programas leem todos os data/*.json): por dia só se pedem os novos e uma parte dos antigos.
// A DC (dentro da HBO Max) faz-se só daqui, em data/hbo-dc*.json; os universos e as personagens da página estão em GRUPOS_DC e saem em data/hbo-dc-grupos.json (só códigos).
// Corre depois de build-catalogs.mjs e antes de build-search-index.mjs. Se algo falhar, ficam os ficheiros de build-catalogs.mjs.   Uso: node tools/build-marcas.mjs [--ensaio]
import { readFile, writeFile, mkdir } from 'node:fs/promises';
import { pathToFileURL } from 'node:url';
import { gql, POPULAR_Q, sparql, toMeta, clean } from './build-catalogs.mjs';

const CACHE = 'data/cache/marcas.json', UA = 'FramePlay-catalogos/1.0 (https://github.com/gabrielxyz404/FramePlay)';
const sleep = ms => new Promise(r => setTimeout(r, ms));
const json = async (f, or) => { try { return JSON.parse(await readFile(f, 'utf8')); } catch { return or; } };

export const MARCAS = {
    marvel: {
        categorias: ['Films based on Marvel Comics', 'Live-action films based on Marvel Comics', 'Animated films based on Marvel Comics', 'Television shows based on Marvel Comics', 'Animated television series based on Marvel Comics', 'Animated television shows based on Marvel Comics', 'Spider-Man films', 'X-Men films'],
        paginas: ['List of films based on Marvel Comics publications', 'List of television series based on Marvel Comics publications'],
        // personagem ou banda desenhada da Marvel em que o título se baseia, universo, franquia ou estúdio
        sparql: [`SELECT DISTINCT ?imdb WHERE { VALUES ?u { wd:Q931597 wd:Q642878 wd:Q173496 } ?item (wdt:P1434|wdt:P8345|wdt:P144|wdt:P272) ?u ; wdt:P345 ?imdb }`,
            `SELECT DISTINCT ?imdb WHERE { ?p wdt:P1080 wd:Q931597 . ?item wdt:P144 ?p ; wdt:P345 ?imdb }`,
            `SELECT DISTINCT ?imdb WHERE { ?p wdt:P123 wd:Q173496 . ?item wdt:P144 ?p ; wdt:P345 ?imdb }`]
    },
    natgeo: {
        paginas: ['List of programs broadcast by National Geographic', 'National Geographic Documentary Films', 'List of National Geographic original programming', 'National Geographic (American TV channel)', 'Nat Geo Wild'], soltas: /^Nat Geo Wild$/,
        categorias: ['National Geographic Society films', 'National Geographic Documentary Films films', 'National Geographic Films films', 'National Geographic Partners', 'National Geographic (American TV channel) original programming', 'National Geographic (TV channel) original programming', 'Nat Geo Wild original programming'],
        sparql: ['National Geographic', 'National Geographic Channel', 'National Geographic Partners', 'National Geographic Society', 'National Geographic Global Networks', 'Nat Geo Wild', 'National Geographic Wild',
            'National Geographic Documentary Films', 'National Geographic Films', 'National Geographic Studios', 'National Geographic Television', 'National Geographic Documentary Films', 'NatGeo'].map(l => `SELECT DISTINCT ?imdb WHERE { VALUES ?n { "${l}"@en "${l}"@mul } ?o rdfs:label|skos:altLabel ?n . ?item (wdt:P272|wdt:P449|wdt:P750|wdt:P8345|wdt:P179) ?o ; wdt:P345 ?imdb }`)
    },
    dc: {
        svc: 'hbo', sozinha: 80,   // não há lista de partida; com menos títulos do que isto algo falhou e fica o ficheiro de antes
        categorias: ['Films based on DC Comics', 'Live-action films based on DC Comics', 'Animated films based on DC Comics', 'Television shows based on DC Comics', 'Animated television shows based on DC Comics', 'Animated television series based on DC Comics', 'DC Universe Animated Original Movies', 'DC Animated Movie Universe', 'DC Universe (franchise) films', 'DC Extended Universe films', 'Tomorrowverse', 'Arrowverse television series', 'Films based on Vertigo Comics', 'Television shows based on Vertigo Comics'],
        paginas: ['List of films based on DC Comics publications', 'List of television series based on DC Comics publications', 'DC Universe Animated Original Movies'],
        sparql: [`SELECT DISTINCT ?imdb WHERE { VALUES ?n { "DC Comics"@en "DC Universe"@en "DC Extended Universe"@en "DC Studios"@en "DC Entertainment"@en "Arrowverse"@en "DC Animated Universe"@en "DC Universe Animated Original Movies"@en "DC Animated Movie Universe"@en } ?u rdfs:label ?n . ?item (wdt:P1434|wdt:P8345|wdt:P144|wdt:P272|wdt:P179) ?u ; wdt:P345 ?imdb }`,
            `SELECT DISTINCT ?imdb WHERE { VALUES ?n { "DC Universe"@en } ?u rdfs:label ?n . ?p wdt:P1080 ?u . ?item wdt:P144 ?p ; wdt:P345 ?imdb }`,
            `SELECT DISTINCT ?imdb WHERE { VALUES ?n { "DC Comics"@en "Vertigo"@en "Vertigo Comics"@en } ?u rdfs:label ?n . ?p wdt:P123 ?u . ?item wdt:P144 ?p ; wdt:P345 ?imdb }`]
    }
};

// ---------- a DC por universos e por personagens ----------
// universos: «Nome original|ano», pela ordem em que se veem; personagens: pelo nome original (os títulos novos entram sozinhos)
// capas: a foto de cada universo ou personagem, «Nome original|ano|posição horizontal em %»; filas: a ordem na página; destaques: os que rodam no topo; porta: as fotos da entrada no Início da HBO Max
export const GRUPOS_DC = {
    filas: ['dcu', 'batman', 'dceu', 'superman', 'elseworlds', 'arrowverse', 'esquadrao', 'liga', 'titas', 'classicos', 'vertigo'],
    destaques: ['Superman|2025', 'The Batman|2022', 'Supergirl|2026', 'The Penguin|2024', 'Joker|2019', 'Lanterns|2026', 'The Dark Knight|2008'],
    porta: ['The Dark Knight|2008|20', 'Superman|2025|50', 'Joker|2019|50', 'Supergirl|2026|50'],
    capas: {
        dcu: 'Superman|2025|50', dceu: 'Justice League|2017|50', trevas: 'The Dark Knight|2008|50', elseworlds: 'Joker|2019|50', arrowverse: 'Arrow|2012|50', classicos: 'Superman|1978|50', vertigo: 'Watchmen|2009|50',
        batman: 'The Dark Knight|2008|17', superman: 'Man of Steel|2013|64', 'mulher-maravilha': 'Wonder Woman|2017|67', joker: 'Joker|2019|42', flash: 'The Flash|2023|50', supergirl: 'Supergirl|2026|68', aquaman: 'Aquaman|2018|50', lanterna: 'Green Lantern: Emerald Knights|2011|50', liga: 'Justice League|2017|48', titas: 'Teen Titans Go!|2013|42', esquadrao: 'The Suicide Squad|2021|50', shazam: 'Shazam! Fury of the Gods|2023|36'
    },
    universos: [
        ['dcu', 'Novo Universo DC', ['Creature Commandos|2024', 'Superman|2025', 'Peacemaker|2022', 'Supergirl|2026', 'Lanterns|2026', 'Clayface|2026']],
        ['dceu', 'Universo Estendido', ['Man of Steel|2013', 'Batman v Superman: Dawn of Justice|2016', 'Suicide Squad|2016', 'Wonder Woman|2017', 'Justice League|2017', "Zack Snyder's Justice League|2021", 'Aquaman|2018', 'Shazam!|2019', 'Birds of Prey|2020', 'Wonder Woman 1984|2020', 'The Suicide Squad|2021', 'Black Adam|2022', 'Shazam! Fury of the Gods|2023', 'The Flash|2023', 'Blue Beetle|2023', 'Aquaman and the Lost Kingdom|2023']],
        ['trevas', 'Trilogia O Cavaleiro das Trevas', ['Batman Begins|2005', 'The Dark Knight|2008', 'The Dark Knight Rises|2012']],
        ['elseworlds', 'Outros mundos', ['Joker|2019', 'The Batman|2022', 'Joker: Folie à Deux|2024', 'The Penguin|2024']],
        ['arrowverse', 'Arrowverse', ['Arrow|2012', 'The Flash|2014', 'Constantine|2014', 'Supergirl|2015', "Legends of Tomorrow|2016", "DC's Legends of Tomorrow|2016", 'Black Lightning|2018', 'Batwoman|2019', 'Superman & Lois|2021']],
        ['classicos', 'Clássicos', ['Batman|1966', 'Superman|1978', 'Superman II|1980', 'Swamp Thing|1982', 'Superman III|1983', 'Supergirl|1984', 'Superman IV: The Quest for Peace|1987', 'Batman|1989', 'Batman Returns|1992', 'Batman Forever|1995', 'Batman & Robin|1997', 'Catwoman|2004', 'Superman Returns|2006']],
        ['vertigo', 'Vertigo e outras histórias', ['Constantine|2005', 'V for Vendetta|2006', 'V for Vendetta|2005', 'Watchmen|2009', 'Watchmen|2019', 'The Sandman|2022', 'Lucifer|2016', 'Preacher|2016', 'Sweet Tooth|2021', 'iZombie|2015', 'Road to Perdition|2002', 'A History of Violence|2005', 'The Losers|2010', 'Dead Boy Detectives|2024', 'Y: The Last Man|2021']]
    ],
    personagens: [
        ['batman', 'Batman', /batman|dark knight|gotham|batwheels|bat-fam|batwoman|batgirl/i], ['superman', 'Superman', /superman|man of steel|smallville|krypton\b/i], ['mulher-maravilha', 'Mulher-Maravilha', /wonder woman/i],
        ['joker', 'Joker e Harley Quinn', /joker|harley quinn|killing joke/i], ['flash', 'Flash', /\bflash(point)?\b/i], ['supergirl', 'Supergirl', /supergirl/i], ['aquaman', 'Aquaman', /aquaman|atlantis/i],
        ['lanterna', 'Lanterna Verde', /green lantern|^lanterns$/i], ['liga', 'Liga da Justiça', /justice league|super friends/i], ['titas', 'Titãs', /teen titans|^titans$|young justice/i], ['esquadrao', 'Esquadrão Suicida', /suicide squad|peacemaker|creature commandos/i], ['shazam', 'Shazam', /shazam|black adam/i]
    ]
};
const chave = s => String(s || '').toLowerCase().replace(/&/g, 'and').replace(/[^a-z0-9à-ÿ]+/g, '');
export function gruposDC(lista) {
    const nomes = m => [m._en, m.en, m._orig, m.name].filter(Boolean), ano = m => Number(String(m._year || m.releaseInfo || '').slice(0, 4));
    const acha = x => { const [n, y] = x.split('|'), k = chave(n); return lista.filter(m => Math.abs(ano(m) - y) <= 1 && nomes(m).some(a => chave(a) === k || (k.length > 9 && chave(a).startsWith(k)))).sort((a, b) => Math.abs(ano(a) - y) - Math.abs(ano(b) - y) || (b._vt || 0) - (a._vt || 0))[0]; };
    const g = (id, title, l) => { const c = GRUPOS_DC.capas[id], m = c && acha(c); return { id, title, ids: [...new Set(l.filter(Boolean).map(x => x.id))], ...(m ? { capa: m.id, x: Number(c.split('|')[2]) } : {}) }; };
    return {
        filas: GRUPOS_DC.filas, destaques: GRUPOS_DC.destaques.map(acha).filter(Boolean).map(m => m.id), porta: GRUPOS_DC.porta.map(x => [acha(x), Number(x.split('|')[2])]).filter(x => x[0]).map(x => [x[0].id, x[1]]),
        universos: GRUPOS_DC.universos.map(([id, t, l]) => g(id, t, l.map(acha))).filter(x => x.ids.length),
        personagens: GRUPOS_DC.personagens.map(([id, t, re]) => g(id, t, lista.filter(m => nomes(m).slice(0, 2).some(a => re.test(a))))).filter(x => x.ids.length)
    };
}

// ---------- as listas ----------
async function wiki(params) {
    for (let i = 1; ; i++) try {
        const r = await fetch('https://en.wikipedia.org/w/api.php?' + new URLSearchParams({ format: 'json', formatversion: '2', ...params }), { headers: { 'user-agent': UA } });
        if (!r.ok) throw new Error('Wikipedia HTTP ' + r.status);
        return await r.json();
    } catch (e) { if (i >= 4) throw e; await sleep(4000 * i); }
}
// os títulos de obras estão em itálico: ''[[Blade (1998 film)|Blade]]''. Só as tabelas e listas (linhas começadas por | ! ou *), não o texto corrido
export function obras(wikitext, soltas) {
    const out = new Set();
    for (const line of wikitext.split('\n')) {
        if (!/^\s*[|!*]/.test(line)) continue;
        for (const m of line.matchAll(soltas ? /\[\[([^\]|#:]+)(?:#[^\]|]*)?(?:\|[^\]]*)?\]\]/g : /''+\s*(?:"|\{\{[^{}|]*\|)?\s*\[\[([^\]|#]+)(?:#[^\]|]*)?(?:\|[^\]]*)?\]\]/g)) out.add(m[1].replace(/_/g, ' ').trim());
    }
    return [...out];
}
async function daWikipedia({ paginas, soltas, categorias = [] }, mais = []) {
    const qids = new Map(), usadas = [];
    const junta = async l => {
        for (let i = 0; i < l.length; i += 50) {
            const q = await wiki({ action: 'query', titles: l.slice(i, i + 50).join('|'), prop: 'pageprops', ppprop: 'wikibase_item', redirects: '1' });
            for (const x of (q.query && q.query.pages) || []) if (x.pageprops && x.pageprops.wikibase_item) qids.set(x.pageprops.wikibase_item, x.title); else if (mais.includes(x.title)) console.log(`  Wikipédia: não há «${x.title}»`);
            await sleep(250);
        }
    };
    for (const p of paginas) {
        const d = await wiki({ action: 'parse', page: p, prop: 'wikitext', redirects: '1' });
        if (d.error) { console.log(`  Wikipédia: não há «${p}»`); continue; }
        const l = obras(d.parse.wikitext, soltas && soltas.test(p)); usadas.push(`${d.parse.title}: ${l.length}`);
        await junta(l);
    }
    for (const c of categorias) {
        const d = await wiki({ action: 'query', list: 'categorymembers', cmtitle: 'Category:' + c, cmnamespace: '0', cmlimit: '500' }), l = ((d.query && d.query.categorymembers) || []).map(x => x.title);
        if (l.length) usadas.push(`[${c}]: ${l.length}`);
        await junta(l);
    }
    await junta(mais);
    console.log('  Wikipédia: ' + usadas.join('; '));
    return qids;
}
// só filmes e séries (nada de episódios, jogos, revistas ou pessoas), com o nome inglês e o ano para os procurar
// (muitos nomes estão só na língua «mul», comum a todas; em último caso, o título da Wikipédia)
async function fichas(ids, por, qids = new Map()) {
    const out = new Map();
    for (let i = 0; i < ids.length; i += 150) {
        const vals = ids.slice(i, i + 150).map(x => por === 'imdb' ? `"${x}"` : 'wd:' + x).join(' ');
        const rows = await sparql(`SELECT ?item ?imdb ?en ?mul ?pt (MIN(YEAR(?d)) AS ?y) WHERE { VALUES ${por === 'imdb' ? '?imdb' : '?item'} { ${vals} } ?item wdt:P345 ?imdb ; wdt:P31/wdt:P279* ?t . VALUES ?t { wd:Q11424 wd:Q5398426 wd:Q15416 }
 OPTIONAL { ?item rdfs:label ?en FILTER(LANG(?en) = "en") } OPTIONAL { ?item rdfs:label ?mul FILTER(LANG(?mul) = "mul") } OPTIONAL { ?item rdfs:label ?pt FILTER(LANG(?pt) = "pt") } OPTIONAL { ?item wdt:P577|wdt:P580 ?d } FILTER NOT EXISTS { ?item wdt:P31 wd:Q21191270 } FILTER NOT EXISTS { ?item wdt:P31 wd:Q3464665 } } GROUP BY ?item ?imdb ?en ?mul ?pt`);
        for (const b of rows) {
            const n = (b.en || b.mul || { value: qids.get(b.item.value.split('/').pop()) }).value;
            if (/^tt\d+$/.test(b.imdb.value) && n) out.set(b.imdb.value, { nome: n.replace(/\s*\([^)]*\)$/, ''), pt: b.pt ? b.pt.value.replace(/\s*\([^)]*\)$/, '') : '', ano: b.y ? Number(b.y.value) : 0 });
        }
        await sleep(400);
    }
    return out;
}

// ---------- o JustWatch, pelo nome, e só serve se o código IMDb for o mesmo ----------
async function noJustWatch(id, f) {
    for (const [country, language] of [['US', 'en'], ['PT', 'pt']]) {
        const d = await gql(POPULAR_Q, { country, language, first: 12, after: null, sortBy: 'POPULAR', filter: { objectTypes: ['MOVIE', 'SHOW'], searchQuery: f.nome, excludeIrrelevantTitles: false } }, 3);
        for (const e of d.popularTitles.edges) { const m = toMeta(e.node); if (m && m.id === id) return m; }
    }
    return null;
}
// o que o JustWatch não tem («Wicked Tuna», «MegaStructures»): a ficha do Cinemeta, com capa; o nome em português se a Wikidata o souber
async function noCinemeta(id, f) {
    for (const type of ['series', 'movie']) {
        const r = await fetch(`https://v3-cinemeta.strem.io/meta/${type}/${id}.json`, { headers: { 'user-agent': UA } });
        if (!r.ok) continue;
        const m = (await r.json().catch(() => ({}))).meta;
        if (!m || !m.name || !m.poster) continue;
        const capa = await fetch(m.poster, { method: 'HEAD' }).catch(() => null), ano = Number(String(m.releaseInfo || m.year || f.ano || '').slice(0, 4)) || 0;
        if (!capa || !capa.ok || !ano) continue;
        return { id, type, name: f.pt || m.name, poster: m.poster, background: m.background, releaseInfo: String(ano), _year: ano, _en: m.name, _vt: 0, _g: [], _cm: 1 };
    }
    return null;
}

export function juntar(base, novos) {
    const k = m => String(m.en || m._en || m.name).toLowerCase().replace(/[^a-z0-9]+/g, '') + (m.releaseInfo || ''), ja = new Set(base.flatMap(m => [m.id, k(m)]));
    const l = novos.filter(m => !ja.has(m.id) && !ja.has(k(m))).sort((a, b) => (b._vt || 0) - (a._vt || 0)), out = [];
    // um dos de sempre, um dos novos (os mais votados primeiro), para os novos não ficarem todos no fim
    for (let i = 0; i < Math.max(base.length, l.length); i++) { if (base[i]) out.push(base[i]); if (l[i]) out.push(l[i]); }
    return out;
}

async function main() {
    const ensaio = process.argv.includes('--ensaio'), hoje = new Date().toISOString().slice(0, 10), cache = await json(CACHE, { v: 1, t: {} }), extra = await json('tools/marcas-extra.json', {}), fora = extra.fora || {};
    const desc = {}, br = {};
    // o que já está nos catálogos da app (nome e capa em português): daqui saem os que faltam na página da marca, sem os pedir a ninguém
    const casa = new Map();
    for (const f of ['disney-movie', 'disney-series', 'disney-movie-extra', 'disney-series-extra', 'disney-marvel-cronologia', ...['netflix', 'prime', 'hbo', 'appletv', 'paramount', 'cine'].flatMap(s => [`${s}-movie`, `${s}-series`])])
        for (const m of (await json(`data/${f}.json`, { metas: [] })).metas) if (!casa.has(m.id)) casa.set(m.id, m);
    for (const [marca, M] of Object.entries(MARCAS)) {
        const ids = new Map();
        const qids = await daWikipedia(M, extra.mais && extra.mais[marca]);
        for (const [k, v] of await fichas([...qids.keys()], 'item', qids)) ids.set(k, { ...v, w: 1 });
        const nw = ids.size, sq = new Set();
        for (const q of M.sparql) { for (const b of await sparql(q)) if (!ids.has(b.imdb.value)) sq.add(b.imdb.value); await sleep(400); }
        for (const [k, v] of await fichas([...sq], 'imdb')) ids.set(k, v);
        console.log(`${marca}: ${nw} da Wikipédia + ${ids.size - nw} da Wikidata`);
        const svc = M.svc || 'disney', daqui = new Set((extra.ids && extra.ids[marca]) || []), base0 = M.sozinha ? [] : (await json(`data/${svc}-${marca}.json`, { metas: [] })).metas, ja0 = new Set(base0.map(m => m.id));
        const base = base0.concat([...casa.values()].filter(m => daqui.has(m.id) && !ja0.has(m.id))), tem = new Set(base.map(m => m.id)), novos = [], sem = [];
        const pede = [...ids].filter(([id, f]) => !tem.has(id) && !(fora[marca] || []).some(x => x.toLowerCase() === f.nome.toLowerCase()));
        // os que não se encontraram tentam-se de novo ao fim de 14 dias; os encontrados renovam-se ao fim de 45 (votos, capa). Um de cada vez: gql() espaça os pedidos para o JustWatch não os recusar
        const velhos = pede.filter(([id]) => { const c = cache.t[id], dias = c ? (Date.parse(hoje) - Date.parse(c.d)) / 864e5 : 1e9; return !c || dias >= (c.m ? 45 : 14) + Number(id.slice(-1)); });
        for (const p of velhos) try { cache.t[p[0]] = { d: hoje, m: await noJustWatch(...p) || await noCinemeta(...p) }; } catch (e) { console.warn('  JustWatch', p[0], e.message.slice(0, 80)); }
        for (const [id, f] of pede) {
            const nosso = casa.get(id), c = cache.t[id];
            if (!c) continue;
            const nomes = [f.nome, c.m && c.m._en, c.m && c.m.name].map(x => String(x || '').toLowerCase());
            if ((fora[marca] || []).some(x => nomes.includes(x.toLowerCase())) || nomes.some(x => /^untitled |xxx|parody|\bporn/.test(x)) || (c.m && c.m._cm && c.m._year >= Number(hoje.slice(0, 4)) - (c.m.type === 'movie' ? 1 : 0))) continue;   // projetos anunciados ou cancelados
            if (nosso && (!c.m || c.m._cm)) novos.push({ ...nosso, _vt: 0 });
            else if (c.m && (c.m._cm || !/metahub/.test(c.m.poster))) { novos.push(c.m); if (ensaio) c.m._w = f.w; } else sem.push(`${f.nome} (${f.ano})`);
        }
        const tudo = juntar(base, novos.filter(m => (!m._year && !M.sozinha) || m._year <= Number(hoje.slice(0, 4)) + 1));
        for (const m of novos) { if (m._desc) desc[m.id] = m._desc.trim(); if (m._br) br[m.id] = m._br.trim(); }
        console.log(`${marca}: ${base0.length} (+${base.length - base0.length} da casa) -> ${tudo.length}; sem capa ou fora do JustWatch: ${sem.length}`);
        if (ensaio) {
            const b = x => x.replace(/%/g, '%25').replace(/\n/g, '%0A'), nota = (t, l) => { for (let i = 0, p = '', k = 0; i <= l.length; i++) { if (i === l.length || (p + l[i]).length > 3600) { if (p) console.log(`::notice::${t} ${++k} ${b(p)}`); p = ''; } if (l[i]) p += l[i] + ' | '; } };
            const ord = novos.slice().sort((a, b) => b._vt - a._vt), f = m => `${m._en || m._orig || m.name}${m._w ? '' : '*'}${m._cm ? '^' : ''} (${m._year}${m.type === 'series' ? ' s' : ''} ${m._vt > 999 ? Math.round(m._vt / 1000) + 'k' : m._vt || 0})`;
            nota(marca + '-novos', ord.map(f)); nota(marca + '-sem', sem.slice(0, 160));
            continue;
        }
        const limpar = l => clean(l.map(m => ({ ...m })), true).map(({ _w, _cm, ...m }) => m);
        const grava = (n, l) => writeFile(`data/${n}.json`, JSON.stringify({ metas: limpar(l) }));
        if (M.sozinha && tudo.length < M.sozinha) { console.warn(`::warning::${marca}: só ${tudo.length} títulos, fica o ficheiro de antes`); continue; }
        if (marca === 'dc') await writeFile('data/hbo-dc-grupos.json', JSON.stringify(gruposDC(tudo)));
        await grava(`${svc}-${marca}`, tudo.slice(0, 700));
        for (const t of ['movie', 'series']) await grava(`${svc}-${marca}-${t}`, tudo.filter(m => m.type === t).slice(0, 500));
    }
    if (ensaio) return;
    await mkdir('data/cache', { recursive: true });
    await writeFile(CACHE, JSON.stringify(cache));
    // as sinopses e os nomes do Brasil dos novos, nos mesmos ficheiros de build-catalogs.mjs
    const porK = {};
    for (const id in desc) (porK[id.slice(-2)] = porK[id.slice(-2)] || {})[id] = desc[id];
    for (const k in porK) { const f = `data/desc/${k}.json`, d = await json(f, {}); for (const id in porK[k]) if (!d[id]) d[id] = porK[k][id]; await writeFile(f, JSON.stringify(d)); }
    const nb = await json('data/nomes-br.json', {});
    for (const id in br) if (!nb[id]) nb[id] = br[id];
    await writeFile('data/nomes-br.json', JSON.stringify(Object.fromEntries(Object.entries(nb).sort((a, b) => a[0] < b[0] ? -1 : 1))));
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) main().catch(e => { console.error(e); process.exit(1); });
