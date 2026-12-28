(function (w) {
    'use strict';
    // Catálogo da casa: títulos, cartazes e sinopses do TMDB, no mesmo formato de um addon. Não traz nenhuma fonte de vídeo.
    var FP = w.FP, BASE = 'https://tmdb.casa.invalid', API = 'https://api.themoviedb.org/3', IMG = 'https://image.tmdb.org/t/p/';
    var chave = String(w.FP_CHAVE || '').trim();
    var LING = { pt: ['pt-PT', 'PT'], en: ['en-US', 'US'], es: ['es-ES', 'ES'], fr: ['fr-FR', 'FR'], de: ['de-DE', 'DE'] };
    var TX = {
        'Filmes populares': ['Popular films', 'Películas populares', 'Films populaires', 'Beliebte Filme'],
        'Séries populares': ['Popular series', 'Series populares', 'Séries populaires', 'Beliebte Serien'],
        'Nos cinemas': ['In cinemas', 'En cines', 'Au cinéma', 'Im Kino'],
        'Séries com episódios novos': ['Series with new episodes', 'Series con episodios nuevos', 'Séries avec de nouveaux épisodes', 'Serien mit neuen Folgen'],
        'Filmes mais bem avaliados': ['Top rated films', 'Películas mejor valoradas', 'Films les mieux notés', 'Bestbewertete Filme'],
        'Séries mais bem avaliadas': ['Top rated series', 'Series mejor valoradas', 'Séries les mieux notées', 'Bestbewertete Serien'],
        'Populares': ['Popular', 'Populares', 'Populaires', 'Beliebt'],
        'Episódios novos': ['New episodes', 'Episodios nuevos', 'Nouveaux épisodes', 'Neue Folgen'],
        'Mais bem avaliados': ['Top rated', 'Mejor valorados', 'Les mieux notés', 'Bestbewertet'],
        'Descobrir': ['Discover', 'Descubrir', 'Découvrir', 'Entdecken'],
        'Ver tudo': ['See all', 'Ver todo', 'Tout voir', 'Alle ansehen'],
        'Tudo': ['All', 'Todo', 'Tout', 'Alle'],
        'Todos os géneros': ['All genres', 'Todos los géneros', 'Tous les genres', 'Alle Genres'],
        'Popular esta semana': ['Popular this week', 'Popular esta semana', 'Populaire cette semaine', 'Diese Woche beliebt'],
        'Falta um addon para ver': ['You need an addon to watch', 'Falta un addon para ver', 'Il manque un addon pour regarder', 'Zum Ansehen fehlt ein Addon'],
        'O FramePlay mostra-te os filmes e as séries, mas não traz os vídeos. Um addon é um serviço à parte que diz à app onde está o vídeo.': ['FramePlay shows you films and series, but does not bring the videos. An addon is a separate service that tells the app where the video is.', 'FramePlay te muestra películas y series, pero no trae los vídeos. Un addon es un servicio aparte que le dice a la app dónde está el vídeo.', 'FramePlay vous montre les films et les séries, mais ne fournit pas les vidéos. Un addon est un service à part qui indique à l’application où se trouve la vidéo.', 'FramePlay zeigt dir Filme und Serien, liefert aber keine Videos. Ein Addon ist ein eigener Dienst, der der App sagt, wo das Video liegt.'],
        'Ver o trailer': ['Watch the trailer', 'Ver el tráiler', 'Voir la bande-annonce', 'Trailer ansehen'],
        'Não foi possível carregar o Início': ['Home could not be loaded', 'No se pudo cargar el Inicio', 'Impossible de charger l’accueil', 'Startseite konnte nicht geladen werden'],
        'Verifica a ligação à internet e tenta outra vez.': ['Check your internet connection and try again.', 'Comprueba tu conexión a internet e inténtalo de nuevo.', 'Vérifiez votre connexion internet et réessayez.', 'Prüfe deine Internetverbindung und versuche es noch einmal.'],
        'Tentar outra vez': ['Try again', 'Intentar de nuevo', 'Réessayer', 'Erneut versuchen'],
        'Os títulos, os cartazes e as sinopses do Início vêm do TMDB. Os vídeos vêm só dos addons que juntares.': ['The titles, posters and synopses on Home come from TMDB. Videos come only from the addons you add.', 'Los títulos, los carteles y las sinopsis del Inicio vienen de TMDB. Los vídeos vienen solo de los addons que añadas.', 'Les titres, affiches et résumés de l’accueil viennent de TMDB. Les vidéos viennent uniquement des addons que vous ajoutez.', 'Titel, Poster und Beschreibungen der Startseite kommen von TMDB. Videos kommen nur von den Addons, die du hinzufügst.']
    };
    var t0 = FP.t;
    FP.t = function (k, v) { var e = TX[k], j = ['en', 'es', 'fr', 'de'].indexOf(FP.lang()); return e && j >= 0 ? t0(e[j], v) : t0(k, v); };
    var GM = { Action: 28, Adventure: 12, Animation: 16, Comedy: 35, Crime: 80, Documentary: 99, Drama: 18, Family: 10751, Fantasy: 14, History: 36, Horror: 27, Music: 10402, Mystery: 9648, Romance: 10749, 'Sci-Fi': 878, Thriller: 53, War: 10752, Western: 37 };
    var GS = { Action: 10759, Animation: 16, Comedy: 35, Crime: 80, Documentary: 99, Drama: 18, Family: 10751, Mystery: 9648, 'Sci-Fi': 10765, War: 10768, Western: 37 };
    var NOMES = {}; [GM, GS].forEach(function (g) { Object.keys(g).forEach(function (k) { NOMES[g[k]] = k; }); }); NOMES[10762] = 'Family';
    var FORA = '10763,10764,10766,10767';   // noticiários, concursos, telenovelas diárias e programas de conversa
    function lingua() { return LING[FP.lang()] || LING.en; }
    function dia(n) { return new Date(Date.now() + n * 864e5).toISOString().slice(0, 10); }
    var real = FP.fetchJSON;
    function tmdb(caminho, q) {
        var p = new URLSearchParams(Object.assign({ language: lingua()[0] }, q)), op = { timeout: 9000, credentials: 'omit' };
        if (chave.length > 40) op.headers = { Authorization: 'Bearer ' + chave }; else p.set('api_key', chave);
        return real(API + caminho + '?' + p.toString(), op);
    }
    // «tmdb:123» -> «tt…», o código que os addons usam
    var MAPA = 'fp.casa.tt', mapa = FP.ls.getJSON(MAPA, {}), porGravar = 0;
    function liga(tipo, n, tt) {
        if (!/^tt\d+$/.test(tt || '') || mapa[tipo + n] === tt) return;
        mapa[tipo + n] = tt;
        clearTimeout(porGravar); porGravar = setTimeout(function () { var k = Object.keys(mapa); k.slice(0, Math.max(0, k.length - 3000)).forEach(function (x) { delete mapa[x]; }); FP.ls.setJSON(MAPA, mapa); }, 500);
    }
    function idDe(tipo, n) { return mapa[tipo + n] || 'tmdb:' + n; }
    function img(p, tam) { return p ? IMG + tam + p : ''; }
    function linha(x, tipo) {
        var data = x.release_date || x.first_air_date || '';
        return {
            id: idDe(tipo, x.id), type: tipo, name: x.title || x.name || '', poster: img(x.poster_path, 'w342'), background: img(x.backdrop_path, 'w1280'),
            releaseInfo: data.slice(0, 4), released: data, description: x.overview || '',
            genres: (x.genre_ids || []).map(function (g) { return NOMES[g]; }).filter(Boolean)
        };
    }
    function linhas(l, tipo) { return (l || []).filter(function (x) { return x && x.id && x.poster_path && !x.adult && !(x.genre_ids || []).some(function (g) { return FORA.indexOf(g) >= 0 && g > 10000; }); }).map(function (x) { return linha(x, tipo); }); }
    function catalogo(tipo, lista, extra) {
        var tv = tipo === 'series', via = tv ? 'tv' : 'movie', pag = Math.floor((+extra.skip || 0) / 20) + 1, q = { page: pag };
        if (extra.search) return procura(tipo, via, extra.search, pag);
        var g = extra.genre && (tv ? GS : GM)[extra.genre], cam;
        if (extra.genre && !g) return Promise.resolve([]);
        if (g || lista === 'episodios' || (lista === 'cinemas' && !tv)) {
            cam = '/discover/' + via; q.include_adult = 'false'; q.sort_by = 'popularity.desc';
            if (g) q.with_genres = g;
            if (tv) q.without_genres = FORA;
            if (lista === 'melhores') { q.sort_by = 'vote_average.desc'; q['vote_count.gte'] = g ? 300 : 1000; }
            else if (lista === 'episodios') { q['air_date.gte'] = dia(-7); q['air_date.lte'] = dia(0); q['vote_count.gte'] = 20; }
            else if (lista === 'cinemas') { q.region = lingua()[1]; q['release_date.gte'] = dia(-45); q['release_date.lte'] = dia(0); q.with_release_type = '2|3'; }
            else { q['vote_count.gte'] = 50; q[tv ? 'first_air_date.lte' : 'primary_release_date.lte'] = dia(0); }
        } else cam = lista === 'melhores' ? '/' + via + '/top_rated' : '/trending/' + via + '/week';
        return tmdb(cam, q).then(function (d) { return linhas(d.results, tipo); });
    }
    function chaveNome(s) { return String(s || '').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').trim(); }
    function procura(tipo, via, termo, pag) {
        var m = /^(.*\S)\s+((?:19|20)\d\d)$/.exec(termo), q = { query: m ? m[1] : termo, page: pag, include_adult: 'false' };
        if (m) q[via === 'tv' ? 'first_air_date_year' : 'primary_release_year'] = m[2];
        var pessoa = pag > 1 || m ? Promise.resolve([]) : tmdb('/search/person', { query: termo, include_adult: 'false' }).then(function (d) {
            var p = (d.results || [])[0];
            if (!p || chaveNome(p.name) !== chaveNome(termo)) return [];
            return tmdb('/person/' + p.id + '/combined_credits', {}).then(function (c) {
                var visto = {}, l = (p.known_for_department === 'Acting' ? c.cast : (c.crew || []).filter(function (x) { return x.job === 'Director'; }).concat(c.cast || [])) || [];
                l = l.filter(function (x) { if (x.media_type !== via || visto[x.id]) return false; visto[x.id] = 1; return true; }).sort(function (a, b) { return (b.vote_count || 0) - (a.vote_count || 0); });
                return linhas(l.slice(0, 40), tipo);
            });
        }).catch(function () { return []; });
        return Promise.all([tmdb('/search/' + via, q).then(function (d) { return linhas(d.results, tipo); }), pessoa]).then(function (r) { return r[1].length ? r[1].concat(r[0]) : r[0]; });
    }
    var fichas = {};
    function numero(tipo, id) {
        if (/^tmdb:\d+$/.test(id)) return Promise.resolve(+id.slice(5));
        if (!/^tt\d+$/.test(id)) return Promise.reject(new Error('sem ficha'));
        for (var k in mapa) if (mapa[k] === id && k.indexOf(tipo) === 0) return Promise.resolve(+k.slice(tipo.length));
        return tmdb('/find/' + id, { external_source: 'imdb_id' }).then(function (d) {
            var x = (d[tipo === 'series' ? 'tv_results' : 'movie_results'] || [])[0];
            if (!x) throw new Error('sem ficha');
            liga(tipo, x.id, id); return x.id;
        });
    }
    function trailer(v) {
        var l = ((v && v.results) || []).filter(function (x) { return x.site === 'YouTube' && /^(Trailer|Teaser)$/.test(x.type); }), c = lingua()[0].slice(0, 2);
        function nota(x) { return (x.type === 'Trailer' ? 4 : 0) + (x.iso_639_1 === c ? 2 : 0) + (x.official ? 1 : 0); }
        return l.sort(function (a, b) { return nota(b) - nota(a); })[0];
    }
    function minutos(n) { return n > 0 ? n + ' min' : ''; }
    function ficha(tipo, id) {
        var k = FP.lang() + tipo + id;
        if (fichas[k]) return fichas[k];
        var tv = tipo === 'series', via = tv ? '/tv/' : '/movie/', c = lingua()[0].slice(0, 2);
        var p = fichas[k] = numero(tipo, id).then(function (n) {
            return tmdb(via + n, { append_to_response: 'external_ids,videos,images,watch/providers,' + (tv ? 'aggregate_credits' : 'credits'), include_image_language: c + ',en,null', include_video_language: c + ',en' }).then(function (d) {
                var tt = (d.external_ids && d.external_ids.imdb_id) || d.imdb_id || '';
                liga(tipo, n, tt);
                var fim = /^tt\d+$/.test(id) ? id : /^tt\d+$/.test(tt) ? tt : 'tmdb:' + n;
                var cr = (tv ? d.aggregate_credits : d.credits) || {}, elenco = (cr.cast || []).slice(0, 16);
                var real_ = tv ? (d.created_by || []) : (cr.crew || []).filter(function (x) { return x.job === 'Director'; });
                var limpo = (((d.images || {}).posters) || []).filter(function (x) { return !x.iso_639_1 && x.width >= 1000; })[0];
                var tr = trailer(d.videos), ini = (d.release_date || d.first_air_date || ''), ano = ini.slice(0, 4);
                if (tv && ano) { var ate = (d.last_air_date || '').slice(0, 4); ano = d.in_production ? ano + '-' : ate && ate !== ano ? ano + '-' + ate : ano; }
                var m = {
                    id: fim, type: tipo, name: d.title || d.name || '', poster: img(d.poster_path, 'w500'), limpo: limpo ? img(limpo.file_path, 'w1280') : '',
                    background: img(d.backdrop_path, 'w1280'), description: d.overview || '', releaseInfo: ano, released: ini ? ini + 'T00:00:00.000Z' : '',
                    runtime: minutos(tv ? (d.episode_run_time || [])[0] : d.runtime), genres: (d.genres || []).map(function (g) { return NOMES[g.id] || g.name; }).filter(function (g, i, l) { return l.indexOf(g) === i; }),
                    cast: elenco.map(function (x) { return x.name; }), director: real_.map(function (x) { return x.name; }),
                    app_extras: { cast: elenco.map(function (x) { return { name: x.name, character: x.character || ((x.roles || [])[0] || {}).character || '', photo: img(x.profile_path, 'w185') }; }), directors: real_.slice(0, 2).map(function (x) { return { name: x.name, photo: img(x.profile_path, 'w185') }; }) },
                    trailers: tr ? [{ source: tr.key, type: 'Trailer' }] : [], trailerStreams: tr ? [{ title: tr.name, ytId: tr.key, lang: tr.iso_639_1 }] : [],
                    wikidata: (d.external_ids && d.external_ids.wikidata_id) || '', onde: (d['watch/providers'] || {}).results || {},
                    tmdbNota: d.vote_count >= 20 ? d.vote_average.toFixed(1) : '', videos: []
                };
                var pedidos = [];
                if (!m.description && c !== 'en') pedidos.push(tmdb(via + n, { language: 'en-US' }).then(function (e) { m.description = e.overview || ''; }, function () {}));
                if (tv) {
                    var ss = (d.seasons || []).filter(function (s) { return s.episode_count > 0; }).map(function (s) { return s.season_number; });
                    for (var i = 0; i < ss.length; i += 20) (function (parte) {
                        pedidos.push(tmdb(via + n, { append_to_response: parte.map(function (s) { return 'season/' + s; }).join(',') }).then(function (e) {
                            parte.forEach(function (s) { ((e['season/' + s] || {}).episodes || []).forEach(function (x) {
                                m.videos.push({ id: fim + ':' + s + ':' + x.episode_number, title: x.name || '', name: x.name || '', season: s, episode: x.episode_number, number: x.episode_number, released: x.air_date ? x.air_date + 'T00:00:00.000Z' : '', thumbnail: img(x.still_path, 'w300'), overview: x.overview || '' });
                            }); });
                        }));
                    })(ss.slice(i, i + 20));
                }
                return Promise.all(pedidos).then(function () {
                    m.videos.sort(function (a, b) { return a.season - b.season || a.episode - b.episode; });
                    fichas[FP.lang() + tipo + fim] = p;
                    return m;
                });
            });
        });
        p.catch(function () { delete fichas[k]; });
        return p;
    }
    // listas guardadas: o Início abre logo e continua a abrir sem internet
    function guardado(url, faz) {
        var k = 'fp.casa.' + FP.lang() + '.' + url, g = FP.ls.getJSON(k, null);
        if (g && Date.now() - g.t < 6 * 36e5) return Promise.resolve(g.l);
        return faz().then(function (l) { if (l.length) FP.ls.setJSON(k, { t: Date.now(), l: l }); return l; }, function (e) { if (g) return g.l; throw e; });
    }
    function responde(url) {
        var p = url.slice(BASE.length + 1).replace(/\.json$/, '').split('/').map(decodeURIComponent), extra = {};
        if (p[0] === 'meta') return ficha(p[1], p[2]).then(function (m) { return { meta: m }; });
        // só o último pedaço traz as opções; descodifica-se aqui para os termos com «&» ou «/» chegarem inteiros
        var cru = url.slice(BASE.length + 1).replace(/\.json$/, '').split('/')[3] || '';
        cru.split('&').forEach(function (x) { var i = x.indexOf('='); if (i > 0) extra[x.slice(0, i)] = decodeURIComponent(x.slice(i + 1)); });
        var faz = function () { return catalogo(p[1], p[2], extra); };
        return (cru ? faz() : guardado(p[1] + '/' + p[2], faz)).then(function (l) { return { metas: l }; });
    }
    FP.fetchJSON = FP.json = function (url, op) {
        if (String(url).indexOf(BASE + '/') !== 0) return real(url, op);
        try { return responde(String(url)); } catch (e) { return Promise.reject(e); }
    };
    function extra(g) { return [{ name: 'genre', options: Object.keys(g) }, { name: 'search' }, { name: 'skip' }]; }
    function addon() {
        return { transportUrl: BASE + '/manifest.json', casa: true, manifest: {
            id: 'casa', name: 'TMDB', types: ['movie', 'series'], idPrefixes: ['tt', 'tmdb:'], resources: ['catalog', 'meta'],
            catalogs: [
                { type: 'movie', id: 'populares', name: FP.t('Filmes populares'), extra: extra(GM) }, { type: 'series', id: 'populares', name: FP.t('Séries populares'), extra: extra(GS) },
                { type: 'movie', id: 'cinemas', name: FP.t('Nos cinemas'), extra: [{ name: 'skip' }] }, { type: 'series', id: 'episodios', name: FP.t('Séries com episódios novos'), extra: [{ name: 'skip' }] },
                { type: 'movie', id: 'melhores', name: FP.t('Filmes mais bem avaliados'), extra: [{ name: 'skip' }] }, { type: 'series', id: 'melhores', name: FP.t('Séries mais bem avaliadas'), extra: [{ name: 'skip' }] }
            ] } };
    }
    var ativa = chave.length > 20;
    FP.casa = {
        on: ativa, base: BASE,
        with: function (l) { return ativa ? [addon()].concat(l || []) : l || []; },
        genres: function (tipo) { return Object.keys(tipo === 'series' ? GS : GM); },
        lists: function (tipo) { return tipo === 'series' ? [['populares', 'Populares'], ['episodios', 'Episódios novos'], ['melhores', 'Mais bem avaliados']] : [['populares', 'Populares'], ['cinemas', 'Nos cinemas'], ['melhores', 'Mais bem avaliados']]; },
        known: function (tipo, id) { return /^tmdb:/.test(id) ? mapa[tipo + id.slice(5)] || id : id; },
        resolve: function (tipo, id) { return !ativa || !/^tmdb:\d+$/.test(id) ? Promise.resolve(id) : ficha(tipo, id).then(function (m) { return m.id; }, function () { return id; }); }
    };
    if (!ativa) return;
    FP.data.where = function (id, tipo) { return ficha(tipo, id).then(function (m) { return FP.onde ? FP.onde.services(m).map(function (x) { return { name: x.name }; }) : []; }, function () { return []; }); };
    var S = FP.store, por = S.setInLibrary, tem = S.inLibrary;
    S.inLibrary = function (id) {
        if (tem.call(S, id)) return true;
        return /^tmdb:/.test(id) && ['movie', 'series'].some(function (x) { var tt = mapa[x + id.slice(5)]; return !!tt && ((S.lib || {})[tt] || {}).type === x && tem.call(S, tt); });
    };
    S.setInLibrary = function (m, sim) { var a = [].slice.call(arguments, 2); return FP.casa.resolve(m.type, m.id).then(function (id) { return por.apply(S, [Object.assign({}, m, { id: id }), sim].concat(a)); }); };
})(window);
