
(function (w, d) {
    'use strict';
    var el = d.getElementById('abertura');
    if (!el) return;
    if (!d.documentElement.hasAttribute('data-ab')) { el.remove(); return; }
    var done = false, safety = 0;
    function fim() {
        if (done) return; done = true;
        clearTimeout(safety);
        w.removeEventListener('keydown', tecla, true);
        el.removeEventListener('click', clique);
        el.removeEventListener('animationend', acabou);
        el.remove();
        d.documentElement.removeAttribute('data-ab');
    }
    function salta() {
        if (done || el.__salta) return; el.__salta = true;
        var o = '1';
        try { o = w.getComputedStyle(el).opacity; } catch (e) {}
        el.style.animation = 'none';
        el.style.opacity = o;
        void el.offsetWidth;
        el.style.transition = 'opacity .16s ease-out';
        el.style.opacity = '0';
        el.style.pointerEvents = 'none';
        setTimeout(fim, 220);
    }
    function clique(e) { e.preventDefault(); e.stopPropagation(); salta(); }
    function tecla(e) { e.preventDefault(); e.stopPropagation(); salta(); }   
    function acabou(e) { if (e.target === el) fim(); }
    el.addEventListener('click', clique);
    el.addEventListener('animationend', acabou);
    w.addEventListener('keydown', tecla, true);
    safety = setTimeout(fim, 2400);   
})(window, document);
