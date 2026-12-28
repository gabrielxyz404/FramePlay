
(function (w) {
    'use strict';
    var FP = w.FP, el = FP.el;
    var YT_ID = /^[A-Za-z0-9_-]{6,20}$/, API = 'https://www.youtube.com/iframe_api', EMBED = 'https://www.youtube-nocookie.com/embed/', START_MS = 15000;
    var cur = null;
    function close() {
        if (!cur) return false;
        var c = cur; cur = null;
        clearTimeout(c.timer);
        try { if (c.player && c.player.destroy) c.player.destroy(); } catch (e) {}
        document.removeEventListener('keydown', c.onKey, true);
        document.removeEventListener('focusin', c.onFocus, true);
        w.removeEventListener('hashchange', c.onHash);
        c.box.remove();
        document.documentElement.removeAttribute('data-fp-trailer');
        try { if (c.opener && c.opener.focus) c.opener.focus({ preventScroll: true }); } catch (e) {}
        return true;
    }
    function message(c, text, canOpen) {
        clearTimeout(c.timer);
        if (c.failed) return;
        c.failed = true;
        try { if (c.player && c.player.destroy) c.player.destroy(); } catch (e) {}
        c.stage.textContent = '';
        var m = el('div', 'fp-tr-msg'); m.setAttribute('role', 'alert');
        m.appendChild(el('p', 'fp-tr-msg-t', text));
        if (canOpen) {
            var url = 'https://www.youtube.com/watch?v=' + encodeURIComponent(c.yt);
            var b = el('a', 'fp-tr-open', FP.t('Abrir no YouTube')); b.href = url; b.target = '_blank'; b.rel = 'noopener noreferrer'; b.setAttribute('data-fp', 'trailer-open');
            b.addEventListener('click', function (e) { e.preventDefault(); w.open(url, '_blank'); });
            m.appendChild(b);
        }
        c.stage.appendChild(m);
    }
    function loaded(c) { if (c.load) { c.load.remove(); c.load = null; } }
    function onError(c, code) {
        if (code === 100) return message(c, FP.t('Este trailer já não está disponível.'), false);
        if (code === 101 || code === 150 || code === 152 || code === 153) return message(c, FP.t('Este trailer não pode ser visto dentro da app.'), true);
        message(c, FP.t('Não foi possível tocar o trailer.'), true);
    }
    function start(c) {
        var ifr = c.ifr;
        function make() {
            try {
                c.player = new w.YT.Player(ifr, { events: {
                    onReady: function () { clearTimeout(c.timer); c.ready = true; loaded(c); try { c.player.playVideo(); } catch (e) {} },
                    onStateChange: function (e) { if (e && (e.data === 1 || e.data === 3)) { c.started = true; clearTimeout(c.timer); loaded(c); } },
                    onError: function (e) { if (cur === c) onError(c, e && e.data); }
                } });
            } catch (e) { message(c, FP.t('Não foi possível tocar o trailer.'), true); }
        }
        c.timer = setTimeout(function () { if (cur === c && !c.started) message(c, FP.t('O trailer demorou demasiado a abrir.'), true); }, START_MS);
        if (w.YT && w.YT.Player) return make();
        var prev = w.onYouTubeIframeAPIReady;
        w.onYouTubeIframeAPIReady = function () { if (typeof prev === 'function') try { prev(); } catch (e) {} if (cur === c) make(); };
        var s = document.createElement('script'); s.src = API; s.async = true;
        s.onerror = function () { if (cur === c) message(c, FP.t('Sem ligação ao YouTube. Tenta de novo mais tarde.'), true); };
        document.head.appendChild(s);
    }
    FP.trailer = {
        open: function (yt, name) {
            yt = String(yt || '');
            if (!YT_ID.test(yt)) return false;
            close();
            var box = el('div', 'fp-tr'); box.setAttribute('role', 'dialog'); box.setAttribute('aria-modal', 'true'); box.setAttribute('aria-label', name ? FP.t('Trailer de {n}', { n: name }) : FP.t('Trailer')); box.setAttribute('data-fp', 'trailer-view');
            var head = el('div', 'fp-tr-head');
            head.appendChild(el('div', 'fp-tr-title', name ? name + ' · ' + FP.t('Trailer') : FP.t('Trailer')));
            var x = el('button', 'fp-tr-close'); x.type = 'button'; x.setAttribute('aria-label', FP.t('Fechar trailer')); x.setAttribute('data-fp', 'trailer-close'); x.appendChild(FP.line('close'));
            head.appendChild(x);
            var stage = el('div', 'fp-tr-stage');
            var ifr = document.createElement('iframe');
            ifr.className = 'fp-tr-frame'; ifr.title = FP.t('Trailer'); ifr.setAttribute('data-fp', 'trailer-frame');
            ifr.setAttribute('allow', 'autoplay; fullscreen; picture-in-picture; encrypted-media');
            ifr.setAttribute('allowfullscreen', '');
            ifr.setAttribute('referrerpolicy', 'strict-origin-when-cross-origin');
            ifr.setAttribute('sandbox', 'allow-scripts allow-same-origin allow-popups allow-popups-to-escape-sandbox');
            var origin = /^https?:/.test(location.protocol) ? location.origin : '';
            ifr.src = EMBED + yt + '?autoplay=1&playsinline=1&rel=0&modestbranding=1&iv_load_policy=3&cc_load_policy=0&fs=1&enablejsapi=1' + (origin ? '&origin=' + encodeURIComponent(origin) : '');
            stage.appendChild(ifr);
            var load = el('div', 'fp-tr-load'); load.setAttribute('role', 'status'); load.appendChild(el('span', 'fp-tr-spin')); load.appendChild(el('span', null, FP.t('A carregar…'))); load.firstChild.setAttribute('aria-hidden', 'true');
            var tos = el('a', 'fp-tr-tos', FP.t('Termos de Serviço do YouTube')); tos.href = 'https://www.youtube.com/t/terms'; tos.target = '_blank'; tos.rel = 'noopener noreferrer';
            box.appendChild(head); box.appendChild(stage); box.appendChild(tos);
            var end = el('span', 'fp-tr-end'); end.tabIndex = 0; end.setAttribute('aria-hidden', 'true'); box.appendChild(end);   
            var c = cur = { yt: yt, box: box, stage: stage, ifr: ifr, load: null, opener: document.activeElement };
            function tabbables() { return [].slice.call(box.querySelectorAll('button, a[href], iframe')).filter(function (n) { return !n.disabled && n.getClientRects().length; }); }
            c.onKey = function (e) {
                if (e.key === 'Escape') { e.preventDefault(); e.stopImmediatePropagation(); close(); return; }
                if (e.key !== 'Tab') return;
                var l = tabbables(); if (!l.length) { e.preventDefault(); return; }
                var i = l.indexOf(document.activeElement);
                if (i < 0) { e.preventDefault(); l[e.shiftKey ? l.length - 1 : 0].focus(); }
                else if (e.shiftKey && i === 0) { e.preventDefault(); l[l.length - 1].focus(); }
                else if (!e.shiftKey && i === l.length - 1) { e.preventDefault(); l[0].focus(); }
                else { var back = e.shiftKey; setTimeout(function () { if (cur === c && !box.contains(document.activeElement)) { var l2 = tabbables(); if (l2.length) l2[back ? l2.length - 1 : 0].focus({ preventScroll: true }); } }, 0); }   
            };
            c.onFocus = function (e) { if (cur === c && (e.target === end || !box.contains(e.target))) { var l = tabbables(); if (l.length) l[0].focus({ preventScroll: true }); } };
            c.onHash = function () { close(); };
            document.addEventListener('keydown', c.onKey, true);
            document.addEventListener('focusin', c.onFocus, true);
            w.addEventListener('hashchange', c.onHash);
            x.addEventListener('click', close);
            document.body.appendChild(box);
            document.documentElement.setAttribute('data-fp-trailer', '1');
            try { x.focus({ preventScroll: true }); } catch (e) {}
            start(c);
            return true;
        },
        close: close,
        isOpen: function () { return !!cur; }
    };
})(window);
