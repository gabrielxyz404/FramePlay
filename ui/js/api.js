// Conta FramePlay (servidor próprio, Cloudflare): mesmas chamadas de tv/Conta.java. A sessão antiga (fp.auth, do Stremio) é ignorada e apagada.
(function (w) {
    'use strict';
    var FP = w.FP, KEY = 'fp.auth2', ENDED = 'fp.renovar';   // ENDED: o mês de um convidado acabou neste aparelho; o ecrã de entrada pede o código novo
    FP.ls.del('fp.auth'); FP.ls.del('fp.noLegacy');
    var auth = readAuth();

    function readAuth() {
        var own = FP.ls.getJSON(KEY, null);
        return own && own.key ? own : null;
    }
    function errText(e) {
        var c = e && e.api && e.api.code;
        if (c === 2) return FP.t('E-mail ou palavra-passe errados.');
        if (c === 3) return FP.t('Não dá para criar conta com este e-mail. Se já tens conta, usa «Entrar».');
        if (c === 4) return FP.t('A palavra-passe tem de ter entre 8 e 200 caracteres.');
        if (c === 13) return FP.t('Esse código não serve. Confirma-o ou pede um novo.');
        if (c === 18) return FP.t('O teu mês de acesso acabou. Pede um código novo a quem te convidou.');
        if (c === 429 || (e && e.status === 429)) return FP.t('Demasiadas tentativas. Tenta daqui a 15 minutos.');
        return FP.t('Sem ligação. Tenta outra vez.');
    }
    function post(method, body) {
        // leituras de fundo repetem-se uma vez se a rede falhar; a entrada (login, quem espera ao ecrã) e as gravações (datastorePut...) nunca se repetem sozinhas
        return FP.fetchJSON(FP.API_BASE + method, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body), strict: false,
            timeout: 12000, bodyTimeout: 45000, retries: /^(getUser|addonCollectionGet|datastoreGet|datastoreMeta)$/.test(method) ? 1 : 0 })
            .then(function (res) {
                if (res && res.error) { var e = new Error(typeof res.error === 'object' ? res.error.message : String(res.error)); e.api = res.error; throw e; }
                return res ? res.result : null;
            });
    }
    // chamada com a sessão; se a conta recusar a sessão, sai (volta ao login)
    // key: só para acabar o que a sessão que se fecha tinha a correr (emuso.js)
    function call(method, body, key) {
        key = key || (auth && auth.key);
        if (!key) return Promise.reject(new Error('sem sessão'));
        var b = Object.assign({ authKey: key }, body);
        return post(method, b).catch(function (e) {
            // (uma resposta atrasada da sessão anterior não fecha a de agora)
            if (e && e.api && (e.api.code === 1 || e.api.code === 18) && auth && auth.key === key) { if (e.api.code === 18) FP.ls.set(ENDED, '1'); api.logout(true); FP.emit('signedout'); }
            throw e;
        });
    }
    function enter(method, body, email, extra) {
        return post(method, body).then(function (r) {
            if (!r || !r.authKey) throw new Error('sem chave');
            var u = r.user || {};
            auth = { key: r.authKey, email: email };
            if (extra) { auth.id = u._id || ''; auth.name = u.name || ''; auth.guest = true; auth.code = extra.code; auth.ver = u.codeVer || 0; }   // o código fica só neste aparelho, junto da sessão
            FP.ls.setJSON(KEY, auth); FP.ls.del(ENDED);
            var de = FP.ls.get(DONO); FP.ls.del(DONO); if (de !== null && de !== api.owner()) limpa(SO_DELE);
            return auth;
        }, function (e) { var x = new Error(errText(e)); x.api = e && e.api; throw x; });
    }
    // o que é da conta e só existe neste aparelho. O que falta enviar (biblioteca e progresso) fica quando a sessão expira, para quando a mesma conta voltar a entrar; entrando outra,
    // ou saindo de propósito, apaga-se. As fontes tocadas apagam-se sempre que se sai
    var DONO = 'fp.saiu', SO_DELE = ['fp.lib.pend.', 'fp.prog', 'fp.src'];
    function limpa(l) {
        try { Object.keys(localStorage).forEach(function (k) { if (l.some(function (p) { return k.indexOf(p) === 0; })) localStorage.removeItem(k); }); } catch (e) {}
    }
    // XXXX-XXXX-XXXX (aceita colado com ou sem hífenes, espaços e em minúsculas)
    function cleanCode(v) { return String(v || '').toUpperCase().replace(/[\s\-\u2010-\u2015]/g, ''); }
    // o que a conta diz de si: dono, nome (contas por código) e se o código guardado neste aparelho ainda é o atual
    function learn(u) {
        var next = Object.assign({}, auth);
        if (u.admin || next.admin) next.admin = !!u.admin;
        if (u.guest) { next.guest = true; next.id = u._id; next.name = u.name || ''; next.until = u.until || ''; if (next.ver !== u.codeVer) delete next.code; }
        if (JSON.stringify(next) !== JSON.stringify(auth)) { auth = next; FP.ls.setJSON(KEY, auth); }
    }
    function pid() { return FP.profiles ? FP.profiles.id() : ''; }
    function lib(b) { var p = pid(); if (!p) return Promise.reject(new Error('sem perfil')); return call('datastoreGet', Object.assign({ collection: 'libraryItem', profileId: p }, b)); }
    function libPut(items) { var p = pid(); if (!p) return Promise.reject(new Error('sem perfil')); return call('datastorePut', { collection: 'libraryItem', profileId: p, changes: items }); }
    var api = FP.api = {
        call: call,
        signedIn: function () { return !!auth; },
        /** só para o modo escondido de teste de legendas do app Android (a chave pede os addons da conta; nunca sai do aparelho) */
        authKey: function () { return auth ? auth.key : ''; },
        email: function () { return auth ? auth.email : ''; },
        errText: errText,
        login: function (email, password) { return enter('login', { type: 'Login', email: email, password: password, facebook: false }, email); },
        register: function (email, password) { return enter('register', { type: 'Register', email: email, password: password }, email); },
        // conta por código (sem e-mail nem palavra-passe): a 1.ª vez cria-a, depois entra nela
        codeLogin: function (code) { var c = cleanCode(code); return enter('codeLogin', { type: 'CodeLogin', code: c }, '', { code: (c.match(/.{1,4}/g) || []).join('-') }); },
        cleanCode: cleanCode,
        isGuest: function () { return !!(auth && auth.guest); },
        /** convidado: até quando tem acesso (ISO) */
        until: function () { return (auth && auth.until) || ''; },
        ended: function () { return !auth && !!FP.ls.get(ENDED); },
        myCode: function () { return (auth && auth.code) || ''; },
        /** o que se mostra como conta: o e-mail, ou o nome das contas por código */
        label: function () { return auth ? auth.email || auth.name || FP.t('Convidado') : ''; },
        /** identifica a conta neste aparelho (nunca se mostra) */
        owner: function () { return auth ? auth.email || auth.id || '' : ''; },
        // convites: só o dono os vê (o servidor é que manda; isto só decide se a linha aparece). Fica guardado com a sessão para não piscar.
        isAdmin: function () { return !!(auth && auth.admin); },
        refreshUser: function () { var mine = auth; return api.getUser().then(function (u) { if (auth === mine && u) learn(u); }); },
        // a palavra-passe e as sessões da conta (as contas por código não têm palavra-passe)
        passwordChange: function (old, next) { return call('passwordChange', { type: 'PasswordChange', password: old, newPassword: next }); },
        sessionsList: function () { return call('sessionsList', { type: 'SessionsList' }); },
        /** com id fecha essa sessão; sem id, todas menos a deste aparelho */
        sessionsEnd: function (id) { return call('sessionsEnd', id ? { type: 'SessionsEnd', id: id } : { type: 'SessionsEnd' }); },
        inviteCreate: function (note) { return call('inviteCreate', { type: 'InviteCreate', note: note }); },
        inviteList: function () { return call('inviteList', { type: 'InviteList' }); },
        inviteCancel: function (id) { return call('inviteCancel', { type: 'InviteCancel', id: id }); },
        inviteRename: function (id, note) { return call('inviteRename', { type: 'InviteRename', id: id, note: note }); },
        inviteRenew: function (id, endSessions) { return call('inviteRenew', { type: 'InviteRenew', id: id, endSessions: endSessions }); },
        inviteBlock: function (id) { return call('inviteBlock', { type: 'InviteBlock', id: id }); },
        // expirou: a conta recusou a sessão (não foi a pessoa a sair)
        logout: function (expirou) {
            if (FP.emUso) FP.emUso.stop();
            if (expirou) { FP.ls.set(DONO, api.owner()); limpa(['fp.src']); } else { FP.ls.del(DONO); limpa(SO_DELE); if (auth) post('logout', { type: 'Logout', authKey: auth.key }).catch(function () {}); }   // ao sair, a sessão fecha também no servidor
            auth = null;
            FP.ls.del(KEY);
            FP.ls.del('fp.lib'); FP.ls.del('fp.addons'); FP.ls.del('gf-vlc-session'); FP.ls.del('fp.logos');
            try { sessionStorage.removeItem('fp.perfil'); var ks = []; for (var i = 0; i < localStorage.length; i++) { var k = localStorage.key(i); if (k && ((k.indexOf('fp.lib.') === 0 && k.indexOf('fp.lib.pend.') !== 0) || k.indexOf('fp.sug') === 0)) ks.push(k); } ks.forEach(function (k) { localStorage.removeItem(k); }); } catch (e) {}
            if (FP.profiles) FP.profiles.reset();
            if (FP.store) FP.store.forget();
        },
        getUser: function () { return call('getUser', { type: 'GetUser' }); },
        addonCollection: function () { return call('addonCollectionGet', { type: 'AddonCollectionGet', update: true }).then(function (r) { return (r && r.addons) || []; }); },
        addonCollectionSet: function (addons) { return call('addonCollectionSet', { type: 'AddonCollectionSet', addons: addons }); },
        // biblioteca inteira (Mais Tarde e Continuar a ver) DO PERFIL em uso; sem perfil escolhido não há biblioteca (nunca se toca na antiga, sem perfil)
        library: function () { return lib({ ids: [], all: true }).then(function (r) { return Array.isArray(r) ? r : []; }); },
        libraryItem: function (id) { return lib({ ids: [id], all: false }).then(function (r) { return Array.isArray(r) && r[0] && r[0]._id === id ? r[0] : null; }); },
        libraryPut: function (item) { return libPut([item]); },
        // perfis da conta (até 5): cada um com nome, avatar e línguas; a biblioteca é por perfil, os addons são da conta
        profiles: function () { return call('profilesGet', { type: 'ProfilesGet' }); },
        profileCreate: function (p) { return call('profileCreate', Object.assign({ type: 'ProfileCreate' }, p)); },
        profileUpdate: function (id, p) { return call('profileUpdate', Object.assign({ type: 'ProfileUpdate', id: id }, p)); },
        profileDelete: function (id) { return call('profileDelete', { type: 'ProfileDelete', id: id }); },
        libPutMany: function (items) { return libPut(items); }
    };
})(window);

// várias alterações da biblioteca num só pedido (Mais Tarde: remover ou marcar vários)
(function (w) {
    'use strict';
    var api = w.FP.api;
    api.libraryPutMany = function (items) { return api.libPutMany(items); };
})(window);
