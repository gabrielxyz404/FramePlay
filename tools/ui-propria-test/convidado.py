"""O convidado do princípio ao fim, com o servidor de contas verdadeiro (cloudflare/contas/worker.js, a correr aqui com uma base vazia; precisa de node).
O dono cria o código na app; a pessoa entra só com ele, sem escolher perfil; tem os addons do dono, não vê «Perfis», «Trocar de perfil» nem «Convites»; guarda um título sem mexer na conta do dono.
Acaba o mês: ao abrir a app aparece «Renovar o acesso», e o código antigo já não entra. O dono renova, e com o código novo a pessoa volta a entrar com o que tinha guardado.
Uso: ENGINE=chromium|webkit OUT=/tmp/out BASE=http://localhost:8099 python3 convidado.py"""
import json, os, socket, subprocess, time, urllib.request
from playwright.sync_api import sync_playwright
import common, mocks
from common import collect_errors, BASE, UA_AND, UA_MAC
ENGINE = os.environ.get("ENGINE", "chromium"); OUT = os.environ.get("OUT", "/tmp/convidado"); os.makedirs(OUT, exist_ok=True)
RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."); KEY = "d" * 64
SIZES = {"tel": (412, 915, UA_AND, True), "tablet": (1340, 800, UA_AND, True), "mac": (1280, 800, UA_MAC, False)}
ADDONS = [{"transportUrl": "https://addon%d.exemplo.test/manifest.json" % i, "manifest": {"id": "a%d" % i, "name": n, "version": "1", "resources": ["stream"], "types": ["movie", "series"], "catalogs": []}, "flags": {}} for i, n in enumerate(["Fonte A", "Fonte B"])]
res = []
def check(n, ok, info=""):
    res.append(bool(ok)); print(("OK   " if ok else "FALHA"), n, str(info)[:300], flush=True)
def pedir(url, body): return urllib.request.urlopen(urllib.request.Request(url, json.dumps(body).encode(), {"Content-Type": "application/json"}), timeout=10).read()
def ctx_for(b, tag, porta, dono):
    w, h, ua, touch = SIZES[tag]
    common.PROFILES["cd"] = dict(viewport={"width": w, "height": h}, user_agent=ua, device_scale_factor=1, is_mobile=touch, has_touch=touch)
    ctx = b.new_context(**common.PROFILES["cd"], locale="pt-PT", service_workers="block"); mocks.install(ctx, mocks.State(), perfil="")   # sem perfil posto à força: é o que aqui se prova
    def api(route):
        if route.request.method == "OPTIONS": return route.fulfill(status=204, headers=mocks.CORS)
        r = pedir(f"http://localhost:{porta}/api/" + route.request.url.split("/api/")[1], json.loads(route.request.post_data or "{}"))
        route.fulfill(status=200, headers={**mocks.CORS, "content-type": "application/json"}, body=r)
    ctx.route("https://frameplay-contas.frameplay-casa.workers.dev/api/**", api)
    if dono: ctx.add_init_script("if(!localStorage.getItem('fp.auth2'))localStorage.setItem('fp.auth2', JSON.stringify({key:'%s',email:'teste@exemplo.test'}))" % KEY)
    pg = ctx.new_page(); errs = []; collect_errors(pg, errs); return ctx, pg, errs
def entrar(pg, code): pg.fill("[data-fp=login-code]", code); pg.click("[data-fp=code-submit]")
with sync_playwright() as p:
    b = getattr(p, ENGINE).launch()
    for tag in SIZES:
        with socket.socket() as s: s.bind(("127.0.0.1", 0)); porta = s.getsockname()[1]
        srv = subprocess.Popen(["node", "--no-warnings", os.path.join(RAIZ, "cloudflare/contas/local.mjs"), str(porta), KEY], stdout=subprocess.DEVNULL)
        try:
            for _ in range(50):
                try: socket.create_connection(("localhost", porta), 1).close(); break
                except OSError: time.sleep(.1)
            chama = lambda m, **k: json.loads(pedir(f"http://localhost:{porta}/api/{m}", {"authKey": KEY, **k}))["result"]
            chama("addonCollectionSet", addons=ADDONS); dono = chama("profileCreate", name="Dono", avatar="a3")["id"]
            # ---------- o dono cria o código na app ----------
            cd, pd, ed = ctx_for(b, tag, porta, True)
            pd.goto(f"{BASE}/ui/index.html#/settings"); pd.click(f"[data-fp=pf-{dono}]", timeout=25000); pd.wait_for_timeout(1200); pd.evaluate("location.hash='#/settings'")
            pd.wait_for_selector("[data-fp=set-convites]", timeout=25000); pd.click("[data-fp=set-convites]"); pd.fill("[data-fp=convite-nota]", "Rita"); pd.wait_for_timeout(450); pd.click("[data-fp=convite-criar]")
            pd.wait_for_selector("[data-fp=convite-codigo]", timeout=8000); code = pd.inner_text("[data-fp=convite-codigo]")
            # ---------- a pessoa entra ----------
            cg, pg, eg = ctx_for(b, tag, porta, False)
            pg.goto(f"{BASE}/ui/index.html"); pg.click("[data-fp=tab-convite]", timeout=25000)
            check(f"{tag}: antes de entrar não se fala em renovar", pg.locator("[data-fp=renovar]").count() == 0); entrar(pg, code)
            pg.wait_for_selector(".fp-ini-hero, .fp-row-track", timeout=25000); pg.wait_for_timeout(700)
            check(f"{tag}: entra direto no Início, sem escolher nem criar perfil", pg.evaluate("location.hash") in ("#/", "") and pg.evaluate("FP.profiles.current().name") == "Rita", pg.evaluate("location.hash"))
            check(f"{tag}: tem os addons do dono", pg.evaluate("FP.store.addonsNow().then(a=>a.map(x=>x.manifest.name))") == ["Fonte A", "Fonte B"])
            pg.goto(f"{BASE}/ui/index.html#/settings"); pg.wait_for_selector("[data-fp=meu-codigo]", timeout=25000); pg.wait_for_timeout(900)
            check(f"{tag}: Definições sem «Perfis», «Trocar de perfil» nem «Convites»", pg.locator("[data-fp=tab-perfis],[data-fp=set-troca],[data-fp=set-convites]").count() == 0)
            check(f"{tag}: diz até quando tem acesso", "Tens acesso até" in pg.inner_text("[data-fp=acesso-ate]"), pg.inner_text("[data-fp=meu-codigo]")); pg.screenshot(path=f"{OUT}/{tag}-convidado.png")
            for h in ("#/settings?s=perfis", "#/settings/perfis", "#/settings/convites", "#/perfis"):
                pg.evaluate("h=>{location.hash=h}", h); pg.wait_for_timeout(900)
                check(f"{tag}: {h} não abre perfis nem convites", pg.locator("[data-fp=set-perfis],[data-fp=convites],.fp-pf-grid,[data-fp=pf-create]").count() == 0)
            for m in ("inviteList", "inviteCreate"): check(f"{tag}: o servidor recusa {m}", pg.evaluate("m=>FP.api[m]('x').then(()=>0,e=>e.api.code)", m) == 403)
            check(f"{tag}: o servidor recusa ler a biblioteca do dono", pg.evaluate("d=>FP.api.call('datastoreGet',{collection:'libraryItem',profileId:d,all:true}).then(()=>0,e=>e.api.code)", dono) == 11)
            pg.evaluate("FP.api.libraryPut({_id:'tt0816692',type:'movie',name:'Interestelar',poster:'',removed:false,temp:false,_mtime:new Date().toISOString(),state:{}})"); pg.wait_for_timeout(400)
            check(f"{tag}: o que guarda não aparece na conta do dono", chama("datastoreGet", collection="libraryItem", profileId=dono, all=True) == [])
            pd.reload(); pd.wait_for_selector("[data-state=inuse]", timeout=25000); check(f"{tag}: o dono vê até quando", "Em uso até" in pd.inner_text("[data-state=inuse]"), pd.inner_text("[data-state=inuse]"))
            # ---------- acaba o mês ----------
            urllib.request.urlopen(f"http://localhost:{porta}/teste/fim-do-mes").read()
            pg.goto(f"{BASE}/ui/index.html#/"); pg.reload(); pg.wait_for_selector("[data-fp=renovar]", timeout=25000); pg.wait_for_timeout(700)
            check(f"{tag}: acabado o mês aparece «Renovar o acesso» com o campo do código", "Renovar o acesso" in pg.inner_text("[data-fp=renovar]") and pg.is_visible("[data-fp=login-code]") and pg.inner_text("[data-fp=code-submit]").strip() == "Renovar")
            check(f"{tag}: nem os addons nem a sessão ficam no aparelho", pg.evaluate("['fp.auth2','fp.addons'].every(k=>!localStorage.getItem(k))"))
            check(f"{tag}: sem rolagem lateral", pg.evaluate("document.documentElement.scrollWidth<=innerWidth")); pg.screenshot(path=f"{OUT}/{tag}-renovar.png")
            entrar(pg, code); pg.wait_for_selector("#lg-code-err:not([hidden])", timeout=8000); check(f"{tag}: o código antigo já não entra", "acabou" in pg.inner_text("#lg-code-err"), pg.inner_text("#lg-code-err"))
            pg.reload(); pg.wait_for_selector("[data-fp=renovar]", timeout=25000); check(f"{tag}: ao reabrir a app continua em «Renovar»", pg.is_visible("[data-fp=login-code]"))
            # ---------- o dono renova ----------
            pd.reload(); pd.wait_for_selector("[data-state=ended]", timeout=25000); pd.wait_for_timeout(500); pd.screenshot(path=f"{OUT}/{tag}-lista.png")
            pd.click("[data-state=ended] [data-fp^=convite-novo-]"); pd.click("[data-fp=confirm-ok]"); pd.wait_for_selector("[data-fp=convite-codigo]:visible", timeout=8000); novo = pd.inner_text("[data-fp=convite-codigo]")
            pd.wait_for_selector("[data-state=renewed]", timeout=8000); check(f"{tag}: o código novo é outro e espera pela pessoa", novo != code)
            entrar(pg, novo); pg.wait_for_selector(".fp-ini-hero, .fp-row-track", timeout=25000); pg.wait_for_timeout(700)
            check(f"{tag}: com o código novo volta a entrar, com o que tinha guardado", pg.evaluate("FP.api.library().then(l=>l.map(x=>x._id))") == ["tt0816692"])
            pg.evaluate("FP.api.logout()"); pg.goto(f"{BASE}/ui/index.html#/login"); pg.reload(); pg.wait_for_selector("[data-fp=login-email]:visible", timeout=25000); check(f"{tag}: depois de renovar, sair volta ao ecrã normal", pg.locator("[data-fp=renovar]").count() == 0)
            check(f"{tag}: sem erros", not ed and not eg, (ed + eg)[:2]); cd.close(); cg.close()
        finally: srv.terminate()
    b.close()
print("FALHAS:", res.count(False)); raise SystemExit(1 if False in res else 0)
