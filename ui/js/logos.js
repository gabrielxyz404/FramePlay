// Logótipos dos serviços. Não estão no site nem no repositório: a conta entrega-os a quem tem sessão iniciada (cloudflare/logos) e ficam guardados neste aparelho.
// Sem sessão, ou sem rede na primeira vez, quem chama volta ao que já mostrava (a letra ou o nome).
// O CineTime tem logótipo próprio (ui/img/cinetime.svg), que não depende da conta.
(function (w) {
    'use strict';
    var FP = w.FP, cur = document.currentScript, el = FP.el, CACHE = 'fp.logos', DIA = 864e5;
    var CT_ASPECT = 5.08;   // largura/altura de ui/img/cinetime.svg
    var OWN = cur && cur.src ? { cinemateca: { url: new URL('../img/cinetime.svg', cur.src).href, a: CT_ASPECT } } : {};
    var map = null, files = {}, waiting = [], sess = null, falhou = 0, bc = {};

    function usa(c) { map = (c && c.mapa) || {}; files = (c && c.f) || {}; bc = {}; var q = waiting; waiting = []; q.forEach(function (f) { f(); }); }
    function pede(key, c) {
        FP.fetchJSON(FP.LOGOS_URL, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ authKey: key, alvo: 'web', v: c ? c.v : '' }), timeout: 12000 }).then(function (r) {
            r = r && r.result;
            if (sess !== key) return;   // saiu da conta entretanto
            if (!r || (!r.igual && !(r.mapa && r.f))) throw new Error('sem logótipos');
            var n = r.igual ? c : r; n.t = Date.now();
            FP.ls.setJSON(CACHE, n);
            if (!r.igual) usa(n);
        }).catch(function () { if (sess === key && !c) { falhou = Date.now(); usa(null); } });
    }
    // acompanha a sessão: entrar pede os logótipos, sair esquece-os; se o pedido falhou, volta a tentar passado um minuto
    function sync() {
        var key = FP.api.authKey();
        if (key === sess && !(falhou && Date.now() - falhou > 60000)) return;
        sess = key; falhou = 0; map = null; files = {}; bc = {};
        if (!key) { usa(null); return; }
        var c = FP.ls.getJSON(CACHE, null);
        if (!(c && c.mapa && c.f)) c = null;
        if (c) usa(c);
        // guardados antes de haver o logótipo da DC: confirma ao fim de uma hora em vez de um dia
        if (!c || !(Date.now() - c.t < (c.f['marcas/dc.png'] ? DIA : DIA / 24))) pede(key, c);
    }

    // { url, a } (a = largura/altura do desenho) ou null
    function find(id) {
        if (OWN[id]) return OWN[id];
        var m = map && map[id];
        return m && files[m.web] ? { url: files[m.web], a: m.a || 1 } : null;
    }
    // chama cb(logo|null) já, se o mapa chegou, ou assim que chegar (o tamanho do sítio é fixo: nada mexe quando o logótipo entra)
    function when(id, cb) {
        sync();
        if (map) cb(find(id)); else waiting.push(function () { cb(find(id)); });
    }
    // <img> do logótipo; se o ficheiro falhar, onMiss() (a imagem sai)
    function img(lg, onMiss) {
        var i = document.createElement('img');
        i.className = 'fp-lg'; i.alt = ''; i.decoding = 'async'; i.draggable = false;
        i.setAttribute('data-a', String(lg.a)); i.style.aspectRatio = String(lg.a);
        i.onerror = function () { i.remove(); if (onMiss) onMiss(); };
        i.src = lg.url;
        return i;
    }
    // põe o logótipo do serviço em host; sem ele, chama miss(host) (por omissão não faz nada)
    function put(host, id, miss) {
        when(id, function (lg) {
            if (!lg) { if (miss) miss(host); return; }
            host.appendChild(img(lg, function () { if (miss) miss(host); }));
            host.classList.add('has-logo');
        });
    }
    // Peso visual: os desenhos têm proporções e densidades de tinta muito diferentes (a fração da caixa que é tinta: ~0,19 num traço fino como o Disney+, ~0,50 num bloco como o HBO Max),
    // por isso uma altura única, ou uma largura única, deixa uns enormes e outros pequenos. fit() dá a cada logótipo a mesma área ótica, S = √(l·a) corrigida pela densidade (só em parte: DENS_K),
    // e depois limita a altura (hMax) e a largura (wMax). A densidade de cada ficheiro mede-se com tools/logos-medir.py; sem ela usa-se a de referência, e a proporção (a) vem sempre do mapa.
    var DENS = { netflix: .436, globoplay: .355, disney: .187, hbo: .502, paramount: .290, clarovideo: .264, prime: .247, appletv: .422, cinemateca: .35 }, DENS_REF = .34, DENS_K = .2;
    // o: { S: área ótica em px, hMax, wMax } -> { w, h } em px
    function fit(lg, id, o) {
        var a = lg.a > 0 ? lg.a : 1, d = DENS[id] > 0 ? DENS[id] : DENS_REF;
        var h = o.S * Math.pow(DENS_REF / d, DENS_K) / Math.sqrt(a), w = h * a;
        if (h > o.hMax) { h = o.hMax; w = h * a; }
        if (w > o.wMax) { w = o.wMax; h = w / a; }
        return { w: w, h: h };
    }
    // Logótipos das marcas (as do Disney+: disney, pixar, marvel, starwars, natgeo; e a dc, na HBO Max): marcas/<id>.png. Sem o ficheiro, cb(null) e quem chama fica com o texto. A proporção sai do próprio ficheiro.
    function brand(id, cb) {
        when('', function () {
            var url = files['marcas/' + id + '.png'], c = bc[id];
            if (!url) { cb(null); return; }
            if (c && c.done) { cb(c.lg); return; }
            if (c) { c.q.push(cb); return; }
            c = bc[id] = { done: false, lg: null, q: [cb] };
            var im = new Image();
            function fin() { c.done = true; c.lg = im.naturalWidth > 0 && im.naturalHeight > 0 ? { url: url, a: im.naturalWidth / im.naturalHeight } : null; var q = c.q; c.q = []; q.forEach(function (f) { f(c.lg); }); }
            im.onload = im.onerror = fin;
            im.src = url;
        });
    }
    FP.logos = { find: find, when: when, img: img, put: put, fit: fit, brand: brand };
})(window);
