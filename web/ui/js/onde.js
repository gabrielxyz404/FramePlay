(function (w) {
    'use strict';
    // «Onde ver»: os serviços oficiais que têm o título no país da pessoa (dados do JustWatch, pelo TMDB). Só nomes e ligações; sem logótipos.
    var FP = w.FP, el = FP.el, K = 'fp.pais';
    var TX = {
        'Onde ver': ['Where to watch', 'Dónde ver', 'Où regarder', 'Wo ansehen'],
        'País': ['Country', 'País', 'Pays', 'Land'],
        'Com subscrição': ['With a subscription', 'Con suscripción', 'Avec un abonnement', 'Im Abo'],
        'Grátis': ['Free', 'Gratis', 'Gratuit', 'Kostenlos'],
        'Alugar ou comprar': ['Rent or buy', 'Alquilar o comprar', 'Louer ou acheter', 'Leihen oder kaufen'],
        'Não está em nenhum serviço neste país.': ['Not on any service in this country.', 'No está en ningún servicio en este país.', 'Sur aucun service dans ce pays.', 'In diesem Land bei keinem Dienst.'],
        'Os teus addons não têm fontes para este título.': ['Your addons have no sources for this title.', 'Tus addons no tienen fuentes para este título.', 'Vos addons n’ont aucune source pour ce titre.', 'Deine Addons haben keine Quellen für diesen Titel.'],
        'Para veres aqui na app, junta um addon.': ['To watch here in the app, add an addon.', 'Para verlo aquí en la app, añade un addon.', 'Pour regarder ici dans l’application, ajoutez un addon.', 'Um hier in der App zu schauen, füge ein Addon hinzu.'],
        'Disponibilidade: JustWatch': ['Availability: JustWatch', 'Disponibilidad: JustWatch', 'Disponibilité : JustWatch', 'Verfügbarkeit: JustWatch']
    };
    var t0 = FP.t; FP.t = function (k, v) { var e = TX[k], j = ['en', 'es', 'fr', 'de'].indexOf(FP.lang()); return e && j >= 0 ? t0(e[j], v) : t0(k, v); };
    var ZONAS = { Luxembourg: 'LU', Lisbon: 'PT', Madeira: 'PT', Azores: 'PT', Paris: 'FR', Berlin: 'DE', Busingen: 'DE', Brussels: 'BE', Madrid: 'ES', Canary: 'ES', London: 'GB', Dublin: 'IE', Amsterdam: 'NL', Zurich: 'CH', Vienna: 'AT', Rome: 'IT', Sao_Paulo: 'BR', Bahia: 'BR', Fortaleza: 'BR', Recife: 'BR', Manaus: 'BR', Belem: 'BR', New_York: 'US', Chicago: 'US', Denver: 'US', Los_Angeles: 'US', Mexico_City: 'MX', Buenos_Aires: 'AR', Toronto: 'CA', Copenhagen: 'DK', Stockholm: 'SE', Oslo: 'NO', Helsinki: 'FI', Warsaw: 'PL' };
    var DA_LINGUA = { pt: 'PT', en: 'US', es: 'ES', fr: 'FR', de: 'DE' };
    function pais() {
        var g = FP.ls.get(K); if (/^[A-Z]{2}$/.test(g || '')) return g;
        try { var z = ZONAS[Intl.DateTimeFormat().resolvedOptions().timeZone.split('/').pop()]; if (z) return z; } catch (e) {}
        var m = /-([A-Z]{2})\b/.exec(String(w.navigator.language || '')); return m ? m[1] : DA_LINGUA[FP.lang()] || 'US';
    }
    function nomePais(c) { try { return new Intl.DisplayNames([FP.lang()], { type: 'region' }).of(c) || c; } catch (e) { return c; } }
    function limpa(l, visto) {
        return (l || []).slice().sort(function (a, b) { return (a.display_priority || 0) - (b.display_priority || 0); }).map(function (x) {
            return { id: x.provider_id, name: String(x.provider_name || '').replace(/\s+(standard |basic )?with ads$/i, '').trim() };
        }).filter(function (x) { var k = x.name.toLowerCase(); if (!k || visto[k]) return false; visto[k] = 1; return true; });
    }
    function grupos(m, c) {
        var r = ((m && m.onde) || {})[c] || {}, v = {};
        return { link: r.link || '', sub: limpa(r.flatrate, v), gratis: limpa((r.free || []).concat(r.ads || []), v), pagar: limpa((r.rent || []).concat(r.buy || []), v) };
    }
    // P1874 e P9586: códigos do título no serviço, guardados no Wikidata. Sem código, abre a procura do serviço; nos outros, a página do TMDB, que leva ao título.
    function codigo(m, prop) {
        if (!/^Q\d+$/.test(m.wikidata || '')) return Promise.resolve('');
        return FP.fetchJSON('https://www.wikidata.org/w/api.php?action=wbgetclaims&entity=' + m.wikidata + '&property=' + prop + '&format=json&origin=*', { timeout: 3500, retries: 0, credentials: 'omit' }).then(function (d) {
            var v = (((((d.claims || {})[prop] || [])[0] || {}).mainsnak || {}).datavalue || {}).value; return /^[\w.\-]+$/.test(v || '') ? v : '';
        }).catch(function () { return ''; });
    }
    function morada(m, x, link) {
        var q = encodeURIComponent(m.name);
        if (x.id === 8 || /^netflix/i.test(x.name)) return codigo(m, 'P1874').then(function (c) { return c ? 'https://www.netflix.com/title/' + c : 'https://www.netflix.com/search?q=' + q; });
        if (/^apple tv/i.test(x.name) && m.type === 'movie') return codigo(m, 'P9586').then(function (c) { return c ? 'https://tv.apple.com/movie/' + c : link; });
        if (/^amazon prime video$/i.test(x.name)) return Promise.resolve('https://www.primevideo.com/search?phrase=' + q);
        return Promise.resolve(link || 'https://www.themoviedb.org/');
    }
    function abrir(m, trailer, semFontes) {
        var f = FP.folha({ titulo: FP.t('Onde ver') }), corpo = el('div', 'fp-onde'); f.raiz.setAttribute('data-fp', 'onde'); f.caixa.appendChild(corpo);
        function pinta() {
            var c = pais(), g = grupos(m, c), algum = false, cache = {};
            corpo.textContent = '';
            if (semFontes) corpo.appendChild(el('p', 'fp-falta-t', FP.t('Os teus addons não têm fontes para este título.')));
            var lab = el('label', 'fp-onde-pais'), s = el('select'); lab.appendChild(el('span', null, FP.t('País'))); s.setAttribute('data-fp', 'onde-pais');
            var todos = Object.keys(m.onde || {}); if (todos.indexOf(c) < 0) todos.push(c);
            todos.map(function (x) { return [x, nomePais(x)]; }).sort(function (a, b) { return a[1].localeCompare(b[1]); }).forEach(function (x) { var o = el('option', null, x[1]); o.value = x[0]; o.selected = x[0] === c; s.appendChild(o); });
            s.addEventListener('change', function () { FP.ls.set(K, s.value); pinta(); }); lab.appendChild(s); corpo.appendChild(lab);
            [['Com subscrição', g.sub], ['Grátis', g.gratis], ['Alugar ou comprar', g.pagar]].forEach(function (x) {
                if (!x[1].length) return; algum = true;
                corpo.appendChild(el('h3', 'fp-onde-h', FP.t(x[0])));
                x[1].slice(0, 8).forEach(function (p) {
                    var b = el('button', 'fp-onde-b'); b.type = 'button'; b.setAttribute('data-fp', 'onde-servico'); b.appendChild(el('span', null, p.name)); b.appendChild(FP.line('external', 18));
                    var ped = cache[p.id] = morada(m, p, g.link);
                    b.addEventListener('click', function () { b.disabled = true; ped.then(function (u) { b.disabled = false; FP.openExternal(u); }); });
                    corpo.appendChild(b);
                });
            });
            if (!algum) corpo.appendChild(el('p', 'fp-onde-nada', FP.t('Não está em nenhum serviço neste país.')));
            else corpo.appendChild(el('p', 'fp-onde-jw', FP.t('Disponibilidade: JustWatch')));
            var fim = el('div', 'fp-onde-fim');
            if (!semFontes) fim.appendChild(el('p', null, FP.t('Para veres aqui na app, junta um addon.')));
            var a = el('button', 'fp-falta-b', FP.t('Juntar um addon')); a.type = 'button'; a.setAttribute('data-fp', 'falta-addon'); a.addEventListener('click', function () { f.fechar(true); FP.router.go('#/addons'); }); fim.appendChild(a);
            if (trailer) { var t = el('button', 'fp-falta-b', FP.t('Ver o trailer')); t.type = 'button'; t.setAttribute('data-fp', 'falta-trailer'); t.addEventListener('click', function () { f.fechar(); trailer(); }); fim.appendChild(t); }
            corpo.appendChild(fim);
        }
        pinta();
    }
    FP.onde = { open: abrir, country: pais, services: function (m) { var g = grupos(m, pais()); return g.sub.concat(g.gratis); }, address: morada };
})(window);
