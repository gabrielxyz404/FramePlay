
(function (w) {
    'use strict';
    w.FP.people = {
        isPerson: function () { return false; },
        key: function (n) { return String(n || '').trim().toLowerCase(); },
        cached: function () { return ''; }, resolve: function () {}, hint: function () {}
    };
})(window);
