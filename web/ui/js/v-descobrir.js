(function (w) {
    'use strict';
    var FP = w.FP, el = FP.el, memoria = {};   // o que já se carregou: voltar de uma ficha deixa a página como estava
    function vista(partes) {
        var tipo = partes[0] === 'series' ? 'series' : partes[0] === 'movie' ? 'movie' : FP.ls.get('fp.desc.tipo') || 'movie';
        var lista = partes[1] || 'populares', genero = partes[2] || '', vivo = true, volta = 0;
        var page = el('main', 'fp-desc'); page.setAttribute('data-fp', 'descobrir');
        if (!FP.casa.on && !FP.pub.catalogs().length) {
            var box = el('div', 'fp-pub-empty'); box.appendChild(el('h2', 'fp-pub-empty-t', FP.t('Sem catálogos')));
            box.appendChild(el('p', 'fp-pub-empty-s', FP.t('Os teus addons não têm catálogos para mostrar aqui. Podes usar a pesquisa ou juntar um addon com catálogos.')));
            page.appendChild(box); return { el: page, route: 'descobrir' };
        }
        function fila(cls, rotulo) { var f = el('div', 'fp-desc-f ' + cls); f.setAttribute('role', 'group'); f.setAttribute('aria-label', rotulo); page.appendChild(f); return f; }
        var fTipo = fila('is-tipo', FP.t('Filmes') + ' / ' + FP.t('Séries')), fLista = fila('is-lista', FP.t('Descobrir')), fGen = fila('is-gen', FP.t('Géneros'));
        var grelha = el('div', 'fp-desc-g'), estado = el('div', 'fp-desc-fim'); estado.setAttribute('role', 'status'); page.appendChild(grelha); page.appendChild(estado);
        function fontes() {   // as listas da casa e, a seguir, os catálogos dos addons da pessoa
            var l = FP.casa.on ? FP.casa.lists(tipo).map(function (x) { return { k: x[0], nome: FP.t(x[1]), url: FP.casa.base + '/catalog/' + tipo + '/' + x[0], generos: FP.casa.genres(tipo) }; }) : [];
            FP.pub.catalogs().forEach(function (c) { if (!c.casa && c.type === tipo) l.push({ k: c.url, nome: c.name + ' · ' + c.addon, url: c.url, generos: c.genres }); });
            return l;
        }
        function botao(f, texto, on, faz) {
            var b = el('button', 'fp-pub-chip' + (on ? ' is-on' : ''), texto); b.type = 'button'; b.setAttribute('aria-pressed', on ? 'true' : 'false');
            b.addEventListener('click', function () { if (!on) { faz(); mudar(); } }); f.appendChild(b); return b;
        }
        function atual() { var l = fontes(); return l.filter(function (x) { return x.k === lista; })[0] || l[0]; }
        function filtros() {
            var a = atual(); if (!a) return;
            var rolado = [fLista.scrollLeft, fGen.scrollLeft];
            fTipo.textContent = fLista.textContent = fGen.textContent = '';
            [['movie', 'Filmes'], ['series', 'Séries']].forEach(function (x) { botao(fTipo, FP.t(x[1]), tipo === x[0], function () { tipo = x[0]; FP.ls.set('fp.desc.tipo', tipo); lista = 'populares'; if (genero && FP.casa.genres(tipo).indexOf(genero) < 0) genero = ''; }).setAttribute('data-fp', 'desc-' + x[0]); });
            fontes().forEach(function (x) { botao(fLista, x.nome, x.k === a.k, function () { lista = x.k; }).setAttribute('data-fp', 'desc-lista'); });
            fGen.hidden = !a.generos.length;
            [''].concat(a.generos).forEach(function (g) { botao(fGen, g ? FP.genre(g) : FP.t('Todos os géneros'), g === genero, function () { genero = g; }).setAttribute('data-fp', 'desc-genero'); });
            fLista.scrollLeft = rolado[0]; fGen.scrollLeft = rolado[1];
            [fLista, fGen].forEach(function (f) { var on = f.querySelector('.is-on'); if (on && (on.offsetLeft < f.scrollLeft || on.offsetLeft + on.offsetWidth > f.scrollLeft + f.clientWidth)) f.scrollLeft = on.offsetLeft - 60; });
        }
        var m = null, ocupado = false;
        function junta(l) { l.forEach(function (x) { grelha.appendChild(FP.cartaoPub(x, tipo)); }); }
        function ossos(n) { for (var i = 0; i < n; i++) { var o = el('span', 'fp-desc-osso'); o.setAttribute('aria-hidden', 'true'); grelha.appendChild(o); } }
        function semOssos() { [].forEach.call(grelha.querySelectorAll('.fp-desc-osso'), function (o) { o.remove(); }); }
        function mais() {
            if (ocupado || !m || m.fim || !vivo) return;
            var meu = volta, aqui = m, a = atual();
            ocupado = true; estado.textContent = ''; ossos(aqui.itens.length ? 3 : 12);
            var cam = [genero ? 'genre=' + encodeURIComponent(genero) : '', aqui.salta ? 'skip=' + aqui.salta : ''].filter(Boolean).join('&');
            FP.fetchJSON(a.url + (cam ? '/' + cam : '') + '.json', { timeout: 10000, credentials: 'omit' }).then(function (d) {
                var novos = ((d && d.metas) || []).filter(function (x) { return x && x.id && x.name && !aqui.ids[x.id]; });
                novos.forEach(function (x) { aqui.ids[x.id] = 1; aqui.itens.push(x); });
                aqui.salta += FP.casa.on && a.url.indexOf(FP.casa.base) === 0 ? 20 : ((d && d.metas) || []).length;
                if (!novos.length || aqui.itens.length >= 400) aqui.fim = true;
                if (!vivo || meu !== volta) return;
                ocupado = false; semOssos(); junta(novos);
                if (!aqui.itens.length) estado.appendChild(el('p', null, FP.t('Sem resultados')));
                requestAnimationFrame(perto);
            }, function () {
                if (!vivo || meu !== volta) return;
                ocupado = false; semOssos(); estado.textContent = '';
                estado.appendChild(el('p', null, FP.t('Verifica a ligação à internet e tenta outra vez.')));
                var b = el('button', 'fp-pub-btn', FP.t('Tentar outra vez')); b.type = 'button'; b.addEventListener('click', mais); estado.appendChild(b);
            });
        }
        function perto() { if (vivo && !estado.querySelector('button') && page.isConnected && page.getBoundingClientRect().bottom < w.innerHeight * 2.2) mais(); }
        function mudar(inicio) {
            var a = atual(); if (!a) return;
            if (genero && a.generos.indexOf(genero) < 0) genero = '';
            volta++; ocupado = false; filtros();
            var k = [FP.lang(), a.url, genero].join('|');
            m = memoria[k]; if (!m || Date.now() - m.t > 30 * 6e4) m = memoria[k] = { t: Date.now(), itens: [], ids: {}, salta: 0, fim: false };
            grelha.textContent = ''; estado.textContent = '';
            junta(m.itens);
            if (!inicio) { w.scrollTo(0, 0); }
            try { w.history.replaceState(null, '', '#/descobrir/' + tipo + '/' + encodeURIComponent(a.k) + (genero ? '/' + encodeURIComponent(genero) : '')); } catch (e) {}
            if (!m.itens.length) mais();
        }
        w.addEventListener('scroll', perto, { passive: true });
        var off = FP.on('addons', function () { filtros(); });
        mudar(true);
        return { el: page, route: 'descobrir', shown: function () { filtros(); if (m && m.y) w.scrollTo(0, m.y); perto(); }, destroy: function () { vivo = false; if (m) m.y = w.scrollY || 0; off(); w.removeEventListener('scroll', perto); } };
    }
    FP.router.add('descobrir', vista);
})(window);
