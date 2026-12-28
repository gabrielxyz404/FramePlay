// Movimento com o dedo, igual em toda a app: folhas que passam para o lado (destaques) e folhas que se puxam para baixo (menu, géneros).
// A folha arranca de onde está (nunca do sítio onde o dedo pousou), larga à velocidade a que o dedo ia, e quem lhe toca a meio do movimento apanha-a nesse ponto. Só transform: nada se volta a desenhar.
(function (w) {
    'use strict';
    var FP = w.FP, CURVA = 'cubic-bezier(0.25, 0.65, 0.3, 1)', INICIO = 2.6;   // INICIO: a inclinação com que a CURVA começa
    FP.calmo = function () { return !!(w.matchMedia && w.matchMedia('(prefers-reduced-motion: reduce)').matches); };
    function certo(x) { var d = w.devicePixelRatio || 1; return Math.round(x * d) / d; }   // pontos inteiros do ecrã: com frações o texto e a foto ficavam ora nítidos ora esborratados a cada passo
    function em(x, y) { return 'translate3d(' + x + 'px,' + (y || 0) + 'px,0)'; }
    function poe(els, x) { x = certo(x); els.forEach(function (e) { e.style.transform = x ? em(x) : ''; }); }
    function leva(els, de, para, ms) {
        poe(els, para); if (!ms || !els.length || !els[0].animate) return [];
        return els.map(function (e) { return e.animate([{ transform: em(de) }, { transform: em(para) }], { duration: ms, easing: CURVA }); });
    }
    // todas começam no mesmo instante: cada uma à sua conta, a foto e o nome podiam ficar um quadro desencontrados (Safari)
    function juntas(mov) {
        if (mov.length < 2 || !mov[0].ready) return;
        Promise.all(mov.map(function (m) { return m.ready; })).then(function () { var s = Math.max.apply(null, mov.map(function (m) { return m.startTime; })); if (s > 0) mov.forEach(function (m) { if (m.startTime !== s) m.startTime = s; }); }, function () {});
    }
    // quanto demora o resto do caminho para a folha sair à velocidade (pontos por ms) a que o dedo ia
    function tempo(resto, v) { return FP.calmo() ? 0 : v > 0.05 ? Math.max(180, Math.min(450, INICIO * resto / v)) : 300; }

    /* Folhas lado a lado dentro de «box». o:
         liga()           se o gesto vale agora
         duas()           se há uma folha diferente para cada lado (com só dois títulos a mesma serve os dois)
         atual()          os elementos da folha que se vê
         vizinha(dir)     { els } montada e pronta a mostrar, ou null se ainda não chegou
         desmonta(v)      a vizinha afinal não foi precisa
         comeca()         o dedo começou a levar a folha
         troca(v, dir)    a vizinha passa a ser a atual (o movimento começa agora)
         fim(v, sai)      o movimento acabou: tirar os elementos «sai»
         falta(dir)       pediram a vizinha e ela ainda não está pronta
         parada()         a folha voltou ao lugar */
    FP.desliza = function (box, o) {
        var toque = null, anda = null, lados = {};
        function larg() { return box.offsetWidth; }
        function lado(dir) {
            if (!(dir in lados)) { if (!o.duas()) { if (lados[-dir]) o.desmonta(lados[-dir]); delete lados[-dir]; } var v = lados[dir] = o.vizinha(dir); if (v) { v.dir = dir; poe(v.els, dir * larg()); } }
            return lados[dir];
        }
        function solta() { var l = [lados[1], lados[-1]].filter(Boolean); lados = {}; return l; }
        // acaba já o movimento que estiver a meio e diz onde estava a folha que fica
        function para() {
            if (!anda) return 0;
            var f = anda, x = 0; anda = null; clearTimeout(f.t);
            if (f.mov.length) { try { x = new DOMMatrix(getComputedStyle(f.els[0]).transform).m41; } catch (e) {} }
            f.mov.forEach(function (a) { a.cancel(); }); f.fim(); return x;
        }
        function comeca(els, mov, ms, fim) { juntas(mov); anda = { els: els, mov: mov, fim: fim }; anda.t = setTimeout(para, ms + 20); }
        function volta(x, vs) {
            var W = larg(), els = o.atual(), ms = FP.calmo() ? 0 : 240, mov = leva(els, x, 0, ms); vs = vs || [];
            vs.forEach(function (v) { mov = mov.concat(leva(v.els, v.dir * W + x, v.dir * W, ms)); });
            comeca(els, mov, ms, function () { vs.forEach(o.desmonta); poe(els, 0); o.parada(); });
        }
        function passa(dir, v, x, vel) {
            var W = larg(), sai = o.atual(), ms = x ? tempo(W - Math.abs(x), vel) : FP.calmo() ? 0 : 340;
            o.troca(v, dir);
            comeca(v.els, leva(v.els, dir * W + x, 0, ms).concat(leva(sai, x, -dir * W, ms)), ms, function () { poe(v.els, 0); o.fim(v, sai); });
        }
        function segue(t, x) {
            var W = larg(), v; t.dx = Math.max(-W, Math.min(W, x)); v = lado(t.dx < 0 ? 1 : -1);
            t.px = v ? t.dx : t.dx * 0.25;   // a do lado ainda não chegou: a folha só cede um pouco, e assim fica até ao fim deste gesto
            poe(o.atual(), t.px); [1, -1].forEach(function (d) { if (lados[d]) poe(lados[d].els, d * W + t.px); });
        }
        function larga(t) { var l = solta(); if (t && t.anda) volta(t.px, l); else l.forEach(o.desmonta); }
        box.addEventListener('touchstart', function (e) {
            if (toque) { larga(toque); toque = null; }
            var x = para(), c = e.touches[0]; if (e.touches.length !== 1) { if (x) volta(x); return; }
            toque = { x: c.clientX, y: c.clientY, x0: c.clientX, b: x, dx: x, px: x, v: 0, ux: c.clientX, ut: e.timeStamp, h: e.timeStamp, anda: false };
            if (!o.liga()) return;
            // as vizinhas montam-se já: quando a folha começa a andar a foto grande está pintada
            if (x) { toque.anda = true; o.comeca(); segue(toque, x); } else if (o.duas()) { lado(1); lado(-1); }
        }, { passive: true });
        box.addEventListener('touchmove', function (e) {
            var t = toque, c = e.touches[0]; if (!t || !c || !o.liga()) return;
            var dx = c.clientX - t.x, dy = c.clientY - t.y, dt = e.timeStamp - t.ut;
            if (dt > 0) { t.v = 0.6 * (c.clientX - t.ux) / dt + 0.4 * t.v; t.ux = c.clientX; t.ut = e.timeStamp; }
            if (!t.anda) { if (Math.abs(dx) < 8 || Math.abs(dx) < 1.3 * Math.abs(dy)) return; t.anda = true; o.comeca(); t.x = c.clientX; dx = 0; }   // conta a partir daqui: os pontos já andados não aparecem de repente
            segue(t, t.b + dx);
        }, { passive: true });
        box.addEventListener('touchend', function (e) {
            var t = toque, c = e.changedTouches[0]; toque = null; if (!t || !c || !o.liga()) { larga(t); return; }
            var W = larg(), dx = t.dx, dir, v, forte;
            if (t.anda) {
                dir = dx < 0 ? 1 : -1; v = e.timeStamp - t.ut > 80 ? 0 : -dir * t.v;   // v > 0: o dedo ia no sentido da troca; parado antes de largar não conta
                forte = v > -0.3 && (Math.abs(dx) > W * 0.2 || (Math.abs(dx) > 15 && v > 0.35));
            } else {   // um toque tão rápido que nem houve passos pelo meio
                dx = c.clientX - t.x0; dir = dx < 0 ? 1 : -1; v = Math.abs(dx) / Math.max(1, e.timeStamp - t.h);
                forte = Math.abs(dx) > 1.3 * Math.abs(c.clientY - t.y) && (Math.abs(dx) > W * 0.22 || (Math.abs(dx) > 30 && v > 0.35)); if (forte) o.comeca();
            }
            if (!forte) { larga(t); return; }
            var l = lado(dir); if (!l) { larga(t); o.falta(dir); return; }
            solta().forEach(function (x) { if (x !== l) o.desmonta(x); }); passa(dir, l, t.anda ? dx : 0, v);
        }, { passive: true });
        box.addEventListener('touchcancel', function () { var t = toque; toque = null; larga(t); }, { passive: true });
        return {
            toca: function () { return !!toque; },
            para: para,
            // a troca sem dedo (o relógio, um ponto): o mesmo movimento. false se a vizinha não está pronta
            passa: function (dir, v) { if (toque) return false; para(); v = v || o.vizinha(dir); if (!v) return false; v.dir = dir; passa(dir, v, 0, 0); return true; }
        };
    };

    // Folha que sobe de baixo: puxa-se para baixo por «pegas» (seletor) e fecha com o dedo; se não chegar, volta ao lugar
    FP.puxa = function (pop, pegas, fecha) {
        var t = null, mov = null;
        function y() { try { return Math.max(0, new DOMMatrix(getComputedStyle(pop).transform).m42); } catch (e) { return 0; } }
        function anima(de, para, ms, fim) {
            if (mov) mov.cancel(); mov = null; if (!ms || !pop.animate) { pop.style.transform = para ? em(0, para) : ''; if (fim) fim(); return; }
            pop.style.transform = para ? em(0, para) : ''; var m = mov = pop.animate([{ transform: em(0, de) }, { transform: em(0, para) }], { duration: ms, easing: CURVA });
            m.onfinish = function () { if (mov === m) { mov = null; if (fim) fim(); } };
        }
        pop.addEventListener('pointerdown', function (e) {
            if (e.pointerType === 'mouse' && e.button) return; if (!e.target.closest(pegas) || e.target.closest('button,a')) return;
            var b = y(); pop.style.animation = 'none'; if (mov) { mov.cancel(); mov = null; } pop.style.transform = b ? em(0, certo(b)) : '';
            t = { y: e.clientY, b: b, d: b, v: 0, uy: e.clientY, ut: e.timeStamp }; try { pop.setPointerCapture(e.pointerId); } catch (er) {}
        });
        pop.addEventListener('pointermove', function (e) {
            if (!t) return; var dt = e.timeStamp - t.ut; if (dt > 0) { t.v = 0.6 * (e.clientY - t.uy) / dt + 0.4 * t.v; t.uy = e.clientY; t.ut = e.timeStamp; }
            t.d = Math.max(0, t.b + e.clientY - t.y); pop.style.transform = t.d ? em(0, certo(t.d)) : '';
        });
        function fim(e) {
            if (!t) return; var s = t, H = pop.offsetHeight, v = e.timeStamp - s.ut > 80 ? 0 : s.v; t = null;
            if (e.type === 'pointerup' && v > -0.2 && (s.d > Math.min(110, H * 0.3) || (s.d > 44 && v > 0.45))) anima(s.d, H, Math.min(260, tempo(H - s.d, v)), function () { fecha(true); });
            else if (s.d) anima(s.d, 0, FP.calmo() ? 0 : 240);
        }
        pop.addEventListener('pointerup', fim); pop.addEventListener('pointercancel', fim);
    };

    // Menu ☰: entra e sai com movimento. «aberto» deixa de ser verdade assim que se manda fechar
    FP.menuAberto = function (pop) { return !pop.hidden && !pop._sai; };
    FP.menuAbre = function (pop) { clearTimeout(pop._sai); pop._sai = 0; pop.classList.remove('is-closing'); pop.style.animation = ''; pop.style.transform = ''; pop.hidden = false; };
    FP.menuFecha = function (pop, ja) {
        if (pop.hidden || pop._sai) return;
        if (ja || FP.calmo()) { pop.hidden = true; return; }
        pop.style.animation = ''; pop.classList.add('is-closing');
        pop._sai = setTimeout(function () { pop._sai = 0; pop.hidden = true; pop.classList.remove('is-closing'); }, 170);
    };
})(window);
