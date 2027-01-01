"""Caça a bugs de 31/12: conta, perfis, progresso, fontes, vistos, addons, pesquisa e línguas. Conta, addons e ponte de mentira.
Uso: ENGINE=chromium|webkit BASE=http://localhost:8099 python3 bugs_dez31.py   (na versão anterior às correções quase todas falham)"""
import base64, json, os, sys, time, zlib
sys.path.insert(0, os.path.dirname(__file__))
import mocks, common
from playwright.sync_api import sync_playwright

ENGINE = os.environ.get("ENGINE", "chromium"); BASE = common.BASE
API = "https://frameplay-contas.frameplay-casa.workers.dev/api/"
fails = []
def check(n, ok, x=""):
    print(("ok    " if ok else "FALHA ") + n + ("" if ok else "  " + str(x)[:300]), flush=True)
    if not ok: fails.append(n)

AUTH = "if(!localStorage.getItem('_x')){localStorage.setItem('_x','1');localStorage.setItem('fp.auth2',JSON.stringify({key:'fake-auth-key',email:'tester@example.com'}));}"
def perfil(i, nome, lang="auto"): return {"id": i, "name": nome, "avatar": "a1", "appLang": lang, "audioLang": "pt", "subLang": "pt", "created": "2026-12-01T00:00:00.000Z"}

class Cena:
    """uma janela nova com a conta de mentira; api(nome, fn): fn(corpo) devolve None (segue), 'cai' (sem rede), ('erro', código) ou segundos de espera"""
    def __init__(self, b, prof="phone", st=None, auth=True, perfil="p1", init=""):
        kw = dict(common.PROFILES[prof]); kw["locale"] = "pt-PT"; kw["service_workers"] = "block"
        self.ctx = b.new_context(**kw); self.st = st or mocks.State()
        self.st.profiles = getattr(self.st, "profiles", None) or [perfil_("p1", "Um"), perfil_("p2", "Dois")]
        self.st.libs = getattr(self.st, "libs", {}); self.st.profile_calls = []
        if auth: self.ctx.add_init_script(AUTH)
        self.ctx.add_init_script(common.NATIVE_JS + init)
        mocks.install(self.ctx, self.st, perfil=perfil)
        self.regras = {}
        def rota(route):
            nome = route.request.url.split("/api/")[1].split("?")[0]
            if route.request.method != "POST" or nome not in self.regras: return route.fallback()
            r = self.regras[nome](json.loads(route.request.post_data or "{}"))
            if r is None: return route.fallback()
            if r == "cai": return route.abort()
            route.fulfill(status=200, headers={**mocks.CORS, "content-type": "application/json"}, body=json.dumps({"error": {"message": "x", "code": r[1]}}))
        self.ctx.route(API + "**", rota)
        self.pg = self.ctx.new_page(); self.erros = []; self.pg.on("pageerror", lambda e: self.erros.append(str(e)[:200]))
    def ir(self, h="#/", espera="#view > *", ms=700):
        self.pg.goto(BASE + "/ui/index.html" + h); self.pg.wait_for_selector(espera, timeout=20000); self.pg.wait_for_timeout(ms); return self
    def js(self, s, a=None): return self.pg.evaluate(s, a)
    def fim(self):
        if self.erros: check("sem erros de JavaScript", False, self.erros)
        self.ctx.close()
perfil_ = perfil

EPS = ["tt0944947:%d:%d" % (s, e) for s in (1, 2) for e in (1, 2, 3)]
def vistos(ids, quais): return "%s:%d:%s" % (ids[-1], len(ids), base64.b64encode(zlib.compress(sum(1 << ids.index(q) for q in quais).to_bytes((len(ids) + 7) // 8, "little"))).decode())
VID = [{"id": i, "season": int(i.split(":")[1]), "episode": int(i.split(":")[2]), "released": "2024-01-01"} for i in EPS]
ESP = {"id": "tt0944947:0:1", "season": 0, "episode": 1, "released": "2024-01-01"}

def addons(b):
    c = Cena(b); cai = {"v": True}; c.regras["addonCollectionGet"] = lambda _: "cai" if cai["v"] else None
    c.ir(ms=1800); novo = mocks.fake_addon("novo", "Novo"); n = len(c.st.addons)
    cai["v"] = False
    c.js("d=>FP.store.addonInstall(d).catch(()=>{})", novo); c.pg.wait_for_timeout(300)
    check("addons: adicionar sem a lista carregada não apaga os outros da conta", len(c.st.addons) == n + 1, [a["transportUrl"] for a in c.st.addons])
    cai["v"] = True; c.js("()=>{FP.store.addons=null}")
    r = c.js("d=>FP.store.addonInstall(d).then(()=>'ok',()=>'erro')", novo)
    check("addons: sem conseguir ler a lista não grava nada e avisa", r == "erro" and len(c.st.addons) == n + 1, r); cai["v"] = False
    c.js("()=>FP.store.refreshAddons()"); c.regras["addonCollectionSet"] = lambda _: "cai"
    r = c.js("d=>FP.store.addonInstall(d).then(()=>'ok',()=>'erro')", mocks.fake_addon("outro", "Outro"))
    check("addons: gravação falhada é dita como falha", r == "erro", r); c.fim()

def perfis(b):
    st = mocks.State(); st.libs = {"p2": [mocks.lib_item("tt0000777", "Do Dois", "movie", 1)]}
    c = Cena(b, st=st); c.ir()
    # a resposta do perfil 1 chega depois da do perfil 2
    r = c.js("""()=>{const o=FP.api.library;let solta;FP.api.library=()=>o().then(v=>new Promise(k=>{solta=()=>k(v)}));const a=FP.store.refreshLibrary().catch(()=>{});
      return new Promise(k=>setTimeout(k,300)).then(()=>{FP.api.library=o;return FP.profiles.select('p2')}).then(()=>new Promise(k=>setTimeout(k,300))).then(()=>{solta();return a}).then(()=>[Object.keys(FP.store.lib),(JSON.parse(localStorage.getItem('fp.lib.p2'))||[]).map(x=>x._id)])}""")
    check("perfis: a resposta atrasada de um perfil não entra noutro", r == [["tt0000777"], ["tt0000777"]], r); c.fim()
    st = mocks.State(); st.profiles = [perfil("p1", "Um"), perfil("p2", "Dois", "pt")]
    c = Cena(b, st=st, perfil=None, init="if(!localStorage.getItem('fp.lang'))localStorage.setItem('fp.lang','en');"); c.ir("#/perfis", "[data-fp=pf-p2]"); c.pg.click("[data-fp=pf-p2]"); c.pg.wait_for_timeout(1500)
    check("perfis: escolher um perfil noutra língua entra logo", "perfis" not in c.js("location.hash") and c.js("FP.lang()") == "pt", c.js("location.hash")); c.fim()
    c = Cena(b, perfil=None, init="localStorage.setItem('fp.lib.p1','[]');"); c.ir("#/perfis", "[data-fp=pf-p1]")
    c.js("()=>{FP.api.library=()=>new Promise(()=>{})}"); c.pg.click("[data-fp=pf-p1]"); c.pg.wait_for_timeout(1500)
    check("perfis: com a cópia local, a rede lenta não prende «Quem está a ver?»", "perfis" not in c.js("location.hash"), c.js("location.hash")); c.fim()

SESSAO = "localStorage.setItem('gf-vlc-session',JSON.stringify({stream:{url:'https://cdn.test/x.mkv'},type:'movie',id:'tt0816692',videoId:'tt0816692',at:Date.now(),%smeta:{id:'tt0816692',type:'movie',name:'Interstellar',poster:''}}));"
def progresso(b):
    c = Cena(b, perfil=None, init=SESSAO % "perfil:'p1',"); c.ir("#/perfis", "[data-fp=pf-p1]")
    c.js("()=>gfNativeProgress(3600000,10140000,false,'https://cdn.test/x.mkv','tt0816692',Date.now()-5000,0)"); c.pg.wait_for_timeout(400)
    c.st.puts.clear(); c.pg.click("[data-fp=pf-p1]"); c.pg.wait_for_timeout(1500)
    check("progresso: entregue antes de escolher o perfil não se perde", any(p["_id"] == "tt0816692" and p["state"]["timeOffset"] == 3600000 for p in c.st.puts), c.st.puts); c.fim()
    c = Cena(b, perfil=None, init=SESSAO % "perfil:'p1',"); c.ir("#/perfis", "[data-fp=pf-p1]")
    c.js("()=>gfNativeProgress(3700000,10140000,false,'https://cdn.test/x.mkv','tt0816692',Date.now()-5000,0)"); c.pg.click("[data-fp=pf-p2]"); c.pg.wait_for_timeout(1500)
    check("progresso: do perfil Um não vai para o Dois", not c.st.libs.get("p2"), c.st.libs); c.fim()
    # sem rede fica por enviar; a sessão expira; quem volta a entrar com a mesma conta tem-no
    c = Cena(b); c.ir(); c.regras["datastorePut"] = lambda _: "cai"
    c.js("()=>FP.store.setInLibrary({id:'tt0000555',type:'movie',name:'Por enviar'},true).catch(()=>{})")
    c.js("()=>localStorage.setItem('fp.src','{}')")
    del c.regras["datastorePut"]; c.regras["getUser"] = lambda _: ("erro", 1)
    c.js("()=>FP.api.getUser().catch(()=>{})"); c.pg.wait_for_timeout(300)
    check("sessão expirada: as fontes tocadas saem", not c.js("()=>Object.keys(localStorage).some(k=>k.indexOf('fp.src')===0)"))
    check("sessão expirada: volta à Entrada", "login" in c.js("location.hash"), c.js("location.hash")); del c.regras["getUser"]
    c.js("()=>FP.api.login('tester@example.com','certa123').then(()=>FP.profiles.load(true)).then(()=>FP.profiles.select('p1'))"); c.pg.wait_for_timeout(1200)
    check("sessão expirada: o que estava por enviar segue ao voltar a entrar", any(i["_id"] == "tt0000555" for i in c.st.lib), [i["_id"] for i in c.st.lib]); c.fim()
    # uma gravação que falhou não é apagada pela seguinte do mesmo título
    c = Cena(b); c.ir(); M = {"id": "tt0944947", "type": "series", "name": "Série de Teste", "videos": VID}
    c.js("()=>FP.store.refreshLibrary()"); c.regras["datastorePut"] = lambda _: "cai"
    c.js("m=>FP.store.saveProgress(m,'tt0944947:1:2',3000000,3000000,true,{}).catch(()=>{})", M); del c.regras["datastorePut"]
    c.js("m=>FP.store.saveProgress(m,'tt0944947:1:3',3000000,3000000,true,{}).catch(()=>{})", M); c.pg.wait_for_timeout(400)
    w = [i for i in c.st.lib if i["_id"] == "tt0944947"][0]["state"]["watched"]; bits = zlib.decompress(base64.b64decode(w.split(":")[-1]))[0]
    check("progresso: o episódio que falhou a gravar continua visto depois do seguinte", bits & 0b110 == 0b110, bin(bits)); c.fim()

def vistos_(b):
    st = mocks.State(); it = mocks.lib_item("tt0944947", "Série de Teste", "series", 3, vid="tt0944947:1:3", off=600000, dur=3000000); it["state"]["watched"] = vistos(EPS, EPS[:2]); st.lib = [it]
    c = Cena(b, st=st); c.ir("#/addons"); c.js("()=>FP.store.refreshLibrary()"); V2 = [ESP] + VID
    c.js("v=>FP.store.episodeWatched('tt0944947','x',v)", V2); c.pg.wait_for_timeout(300)
    r = c.js("v=>v.map(x=>FP.store.episodeWatched('tt0944947',x.id,v)?1:0)", V2)
    check("vistos: um especial novo não empurra os vistos para o lado", r == [0, 1, 1, 0, 0, 0, 0], r)
    c.js("v=>FP.store.setWatched({id:'tt0944947',type:'series',name:'Série de Teste'},'tt0944947:1:3',true,v)", V2); c.pg.wait_for_timeout(300)
    c.js("v=>FP.store.episodeWatched('tt0944947','x',v)", V2); c.pg.wait_for_timeout(300)
    r = c.js("v=>v.map(x=>FP.store.episodeWatched('tt0944947',x.id,v)?1:0)", V2)
    check("vistos: e continua a dar para marcar mais", r == [0, 1, 1, 1, 0, 0, 0], r)
    # a TV andou entretanto; aqui marca-se um episódio
    rem = json.loads(json.dumps(c.st.lib[0])); rem["state"].update(video_id="tt0944947:2:3", timeOffset=900000, lastWatched="2027-01-01T00:00:00.000Z"); c.st.lib = [rem]
    c.js("v=>FP.store.setWatched({id:'tt0944947',type:'series',name:'Série de Teste'},'tt0944947:2:1',true,v)", V2)
    check("vistos: marcar aqui não puxa para trás o que a TV viu", c.st.lib[0]["state"]["video_id"] == "tt0944947:2:3", c.st.lib[0]["state"]["video_id"]); c.fim()

def sessao(b):
    c = Cena(b); c.ir(); c.js("()=>FP.store.rememberSource('tt0816692',{url:'https://cdn.test/privado.mkv',name:'[RD+] 1080p'})")
    c.regras["getUser"] = lambda _: ("erro", 1); c.js("()=>FP.api.getUser().catch(()=>{})"); c.pg.wait_for_timeout(200)
    check("sair: addons e biblioteca saem da memória", c.js("()=>FP.store.addons===null&&FP.store.lib===null"), "")
    del c.regras["getUser"]; c.js("()=>FP.api.login('outra@exemplo.test','certa123')")
    check("sair: quem entra a seguir com outra conta não fica com as fontes desta", not c.js("()=>FP.store.savedSource('tt0816692')"), ""); c.fim()
    c = Cena(b, prof="mac"); c.ir(); c.js("()=>FP.emUso.begin({name:'Torrentio\\n[RD+] 1080p',description:'x'},'Filme')"); c.pg.wait_for_timeout(500); c.js("()=>FP.api.logout()"); c.pg.wait_for_timeout(500)
    check("sair: a conta deixa de dizer que está a ver", any(n == "playingStop" for n, _ in getattr(c.st, "play_calls", [])), [n for n, _ in getattr(c.st, "play_calls", [])]); c.fim()

def leitor(b):
    F = "{id:'tt0816692',type:'movie',name:'Interstellar'}"; P = lambda u: "()=>FP.player.play(%s,'tt0816692',{url:'https://cdn.test/%s.mkv',name:'x'})" % (F, u)
    c = Cena(b); c.ir(); c.js(P("a")); c.js(P("a")); n1 = c.js("__native.length"); c.pg.wait_for_timeout(900); c.js(P("b")); n2 = c.js("__native.length")
    check("leitor: o toque repetido não abre dois, outra fonte abre logo", (n1, n2) == (1, 2), (n1, n2))
    c.fim()
    c = Cena(b); c.ir(); r = c.js("""()=>{const root=document.createElement('div');document.body.appendChild(root);localStorage.setItem('fp.fs.aud','EN');
      const st={url:'https://cdn.test/e.mkv',name:'Torrentio\\n1080p',description:'Interstellar 1080p English 🇬🇧\\n💾 5 GB',addon:{name:'Torrentio'}};
      const v=FP.fontesView({root,title:'x',sub:'',poster:'',onPick:s=>FP.player.play({id:'tt0816692',type:'movie',name:'Interstellar'},'tt0816692',s),onClose(){},onAddons(){}});v.update([st],true);
      return new Promise(k=>setTimeout(k,500)).then(()=>{const e=[...root.querySelectorAll('[data-fp=fs-aud]')].find(b=>b.dataset.v==='EN');if(e&&e.getAttribute('aria-checked')!=='true')e.click();return new Promise(k=>setTimeout(k,300))})
       .then(()=>{root.querySelector('[data-fp=source]').click();return new Promise(k=>setTimeout(k,1000))})
       .then(()=>{FP.player.play({id:'tt0000123',type:'movie',name:'Outro'},'tt0000123',{url:'https://cdn.test/c.mkv',name:'x'});const D=Date.now;Date.now=()=>D()+5000;FP.player.play({id:'tt0000123',type:'movie',name:'Outro'},'tt0000123',{url:'https://cdn.test/c.mkv',name:'x'});return __native.map(n=>JSON.parse(n.a[5]).audioLang)})}""")
    check("leitor: a língua escolhida nas fontes só vale nesse vídeo", r[0] == "en" and r[-1] == "pt", r); c.fim()

def ficha(b):
    c = Cena(b); c.ir("#/detail/movie/tt0816692/tt0816692", ms=2500)
    check("Continuar um filme sem fonte guardada abre a janela de fontes", c.js("()=>!!document.getElementById('fp-sheet')")); c.fim()
    c = Cena(b); cai = {"v": True}; c.regras["addonCollectionGet"] = lambda _: "cai" if cai["v"] else None
    c.ir("#/detail/movie/tt0816692", ms=3000); cai["v"] = False
    c.pg.click("[data-fp=d-play], [data-fp=play], .fp-dp-play >> visible=true"); c.pg.wait_for_timeout(2500)
    check("fontes: depois de uma falha, abrir de novo volta a pedir", c.js("()=>document.querySelectorAll('[data-fp=source]').length") > 0, c.js("()=>(document.getElementById('fp-sheet')||{}).innerText")); c.fim()
    c = Cena(b, prof="mac", init="Object.defineProperty(window,'__hint',{value:1});"); c.ir("#/"); c.js("()=>FP.openTitle({id:'tt0816692',type:'movie',name:'Interestelar PT'})"); c.pg.wait_for_selector(".fp-dm-title"); c.pg.wait_for_timeout(1500)
    t = c.js("document.querySelector('.fp-dm-title').textContent"); check("ficha larga: em português, o nome português", t == "Interestelar PT", t); c.fim()

def resto(b):
    c = Cena(b); c.st.addons = []; c.ir("#/search?search=zzzqqq", ms=5000)
    check("pesquisa: sem addons e sem resultados, diz que não há", c.js("()=>!document.querySelector('[data-fp=search-loading]')&&!!document.querySelector('.fp-s-empty')")); c.fim()
    c = Cena(b); c.ir("#/"); r = c.js("""()=>new Promise(k=>{window.FP_I18N_SRC=null;const lento=document.head.appendChild;let s0;document.head.appendChild=function(s){if(s.tagName==='SCRIPT'){s0=s;return s}return lento.call(document.head,s)};
      FP.setLang('en');document.head.appendChild=lento;FP.setLang('pt');s0.onload();setTimeout(()=>k(FP.lang()),100)})""")
    check("línguas: vale a última escolhida", r == "pt", r); c.fim()
    c = Cena(b); c.ir("#/"); r = c.js("""()=>{let n=0;const f=window.fetch;window.fetch=function(u){if(String(u).includes('/meta/series/tt0944947'))n++;return f.apply(this,arguments)};const D=Date.now;
      return FP.addons.meta('series','tt0944947').then(()=>{const a=n;Date.now=()=>D()+21*60000;return FP.addons.meta('series','tt0944947').then(()=>[a,n])})}""")
    check("ficha: depois de 20 minutos volta a pedir os episódios", r[1] > r[0] or r == [0, 1], r); c.fim()
    st = mocks.State(); st.profiles = [perfil("p1", "Um", "en")]
    c = Cena(b, st=st, init="localStorage.setItem('fp.lang','en');"); c.ir("#/servico/netflix", ".fp-poster", 2500)
    r = c.js("""()=>fetch('../data/netflix-home.json').then(r=>r.json()).then(d=>{const m={};(function v(o){if(Array.isArray(o))o.forEach(v);else if(o&&typeof o==='object'){if(o.id&&o.en)m[o.id]=o;Object.values(o).forEach(v)}})(d);
      const l=[...document.querySelectorAll('.fp-poster[data-id]')].filter(p=>m[p.dataset.id]);return [l.length,l.filter(p=>p.querySelector('.fp-poster-name').textContent!==m[p.dataset.id].en).length]})""")
    check("serviços: em inglês, os nomes ingleses", r[0] > 0 and r[1] == 0, r); c.fim()
    c = Cena(b, prof="mac"); c.ir("#/servico/netflix", ".fp-poster[data-id]", 2500); c.js("()=>{const p=[...document.querySelectorAll('.fp-poster[data-id]')].find(x=>x.offsetParent);window.__id=p.dataset.id;p.dispatchEvent(new MouseEvent('contextmenu',{bubbles:true,cancelable:true,clientX:300,clientY:300}))}")
    c.pg.click(".fp-mt-pop [role=menuitem] >> nth=1"); c.pg.wait_for_timeout(500); i = c.js("__id"); p = [x for x in c.st.puts if x["_id"] == i]
    check("botão direito: guarda o cartaz de origem", p and not p[-1]["poster"].endswith((".webp", ".avif")), p and p[-1]["poster"]); c.fim()

with sync_playwright() as p:
    exe = os.environ.get("CHROME_EXE"); b = getattr(p, ENGINE).launch(**({"executable_path": exe, "args": ["--no-sandbox"]} if exe else {}))
    so = os.environ.get("SO", "").split()
    for f in (addons, perfis, progresso, vistos_, sessao, leitor, ficha, resto):
        if so and f.__name__.strip("_") not in so: continue
        try: f(b)
        except Exception as e: check(f.__name__ + ": correu até ao fim", False, e)
    b.close()
print("FALHAS:", fails if fails else "nenhuma"); sys.exit(1 if fails else 0)
