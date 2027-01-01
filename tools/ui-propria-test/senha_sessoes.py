"""Mudar a palavra-passe e os aparelhos com sessão, com o servidor de contas verdadeiro (cloudflare/contas/worker.js, a correr aqui com uma base vazia; precisa de node).
Erros no campo certo; a palavra-passe nova fecha as outras sessões e mantém esta; fechar uma sessão ou todas; «Terminar sessão» fecha-a também no servidor; um convidado não vê estas páginas.
Uso: ENGINE=chromium|webkit OUT=/tmp/out BASE=http://localhost:8099 python3 senha_sessoes.py"""
import json, os, socket, subprocess, time, urllib.request
from playwright.sync_api import sync_playwright
import common, mocks
from common import collect_errors, BASE, UA_AND, UA_MAC
ENGINE = os.environ.get("ENGINE", "chromium"); OUT = os.environ.get("OUT", "/tmp/senha"); os.makedirs(OUT, exist_ok=True)
RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."); KEY = "d" * 64; EU = "novo@exemplo.test"; P1, P2 = "palavra-passe-1", "palavra-passe-2"
SIZES = {"tel": (412, 915, UA_AND, True), "mac": (1280, 800, UA_MAC, False)}
res = []
def check(n, ok, info=""):
    res.append(bool(ok)); print(("OK   " if ok else "FALHA"), n, str(info)[:300], flush=True)
with sync_playwright() as p:
    b = getattr(p, ENGINE).launch()
    for tag, (w, h, ua, touch) in SIZES.items():
        with socket.socket() as s: s.bind(("127.0.0.1", 0)); porta = s.getsockname()[1]
        srv = subprocess.Popen(["node", "--no-warnings", os.path.join(RAIZ, "cloudflare/contas/local.mjs"), str(porta), KEY], stdout=subprocess.DEVNULL)
        def pedir(m, ua_="Dalvik/2.1.0 (Linux)", **k):
            return json.loads(urllib.request.urlopen(urllib.request.Request(f"http://localhost:{porta}/api/{m}", json.dumps(k).encode(), {"Content-Type": "application/json", "User-Agent": ua_}), timeout=10).read())
        vale = lambda k: "result" in pedir("getUser", authKey=k)
        entra = lambda pw, ua_="Dalvik/2.1.0 (Linux)": pedir("login", ua_, email=EU, password=pw)
        try:
            for _ in range(50):
                try: socket.create_connection(("localhost", porta), 1).close(); break
                except OSError: time.sleep(.1)
            chave = pedir("register", ua, email=EU, password=P1)["result"]["authKey"]; prof = pedir("profileCreate", authKey=chave, name="Eu", avatar="a3")["result"]["id"]
            common.PROFILES["ss"] = dict(viewport={"width": w, "height": h}, user_agent=ua, device_scale_factor=1, is_mobile=touch, has_touch=touch)
            ctx = b.new_context(**common.PROFILES["ss"], locale="pt-PT", service_workers="block"); mocks.install(ctx, mocks.State(), perfil="")
            def api(route):
                if route.request.method == "OPTIONS": return route.fulfill(status=204, headers=mocks.CORS)
                r = pedir(route.request.url.split("/api/")[1], ua, **json.loads(route.request.post_data or "{}"))
                route.fulfill(status=200, headers={**mocks.CORS, "content-type": "application/json"}, body=json.dumps(r))
            ctx.route("https://frameplay-contas.frameplay-casa.workers.dev/api/**", api)
            ctx.add_init_script("if(!sessionStorage.getItem('posto')){sessionStorage.setItem('posto','1');localStorage.setItem('fp.auth2', JSON.stringify({key:'%s',email:'%s'}))}" % (chave, EU))
            pg = ctx.new_page(); errs = []; collect_errors(pg, errs)
            pg.goto(f"{BASE}/ui/index.html#/settings"); pg.click(f"[data-fp=pf-{prof}]", timeout=25000); pg.wait_for_timeout(1200); pg.evaluate("location.hash='#/settings'")
            # ---------- a palavra-passe ----------
            tv, pc = entra(P1)["result"]["authKey"], entra(P1, "Mozilla/5.0 GabiFlixWin")["result"]["authKey"]
            pg.wait_for_selector("[data-fp=set-senha]", timeout=25000); pg.wait_for_timeout(600); pg.screenshot(path=f"{OUT}/{tag}-conta.png"); pg.click("[data-fp=set-senha]"); pg.wait_for_selector("[data-fp=senha-atual]"); pg.wait_for_timeout(500)
            def tenta(a, n, r):
                pg.fill("[data-fp=senha-atual]", a); pg.fill("[data-fp=senha-nova]", n); pg.fill("[data-fp=senha-repete]", r); pg.click("[data-fp=senha-guardar]"); pg.wait_for_timeout(700)
            erro = lambda: pg.inner_text("[data-fp=senha-erro]") if pg.is_visible("[data-fp=senha-erro]") else ""
            foco = lambda: pg.evaluate("document.activeElement.getAttribute('data-fp')")
            tenta("", P2, P2); check(f"{tag}: sem a atual, pede-a", "Escreve" in erro() and foco() == "senha-atual", erro())
            tenta(P1, "curta", "curta"); check(f"{tag}: nova curta demais", "entre 8 e 200" in erro() and foco() == "senha-nova", erro())
            tenta(P1, P2, P2 + "x"); check(f"{tag}: as duas têm de ser iguais", "não são iguais" in erro() and foco() == "senha-repete", erro())
            tenta("errada", P2, P2); check(f"{tag}: atual errada", "atual está errada" in erro() and foco() == "senha-atual" and vale(tv), erro()); pg.screenshot(path=f"{OUT}/{tag}-senha.png")
            check(f"{tag}: sem rolagem lateral (palavra-passe)", pg.evaluate("document.documentElement.scrollWidth<=innerWidth"))
            tenta(P1, P2, P2); pg.wait_for_selector("[data-fp=set-senha]", timeout=8000)
            check(f"{tag}: muda, fecha as outras sessões e fica nesta", vale(chave) and not vale(tv) and not vale(pc) and "error" in entra(P1) and "result" in entra(P2))
            # ---------- os aparelhos ----------
            pedir("sessionsEnd", authKey=chave); tv, pc = entra(P2)["result"]["authKey"], entra(P2, "Mozilla/5.0 GabiFlixWin")["result"]["authKey"]
            pg.click("[data-fp=set-sessoes]"); pg.wait_for_selector("[data-fp^=sessao-][data-device=tv]", timeout=8000); pg.wait_for_timeout(500); pg.screenshot(path=f"{OUT}/{tag}-sessoes.png")
            linhas = pg.eval_on_selector_all("[data-fp=sessoes] .fp-ses-row", "l=>l.map(x=>x.innerText)")
            check(f"{tag}: lista os três, este em primeiro e sem botão", len(linhas) == 3 and "Este aparelho" in linhas[0] and "Terminar" not in linhas[0] and sum("Terminar sessão" in x for x in linhas) == 2, linhas)
            check(f"{tag}: sem rolagem lateral (aparelhos)", pg.evaluate("document.documentElement.scrollWidth<=innerWidth"))
            pg.click("[data-device=tv] [data-fp=sessao-fechar]"); pg.click("[data-fp=confirm-cancel]"); pg.wait_for_timeout(500); check(f"{tag}: cancelar não fecha", vale(tv))
            pg.click("[data-device=tv] [data-fp=sessao-fechar]"); pg.click("[data-fp=confirm-ok]"); pg.wait_for_selector("[data-device=tv]", state="detached", timeout=8000)
            check(f"{tag}: fecha só a escolhida", not vale(tv) and vale(pc) and vale(chave))
            tv = entra(P2)["result"]["authKey"]; pg.reload(); pg.wait_for_selector("[data-fp=sessoes-todas]:visible", timeout=25000); pg.wait_for_timeout(600); pg.click("[data-fp=sessoes-todas]"); pg.click("[data-fp=confirm-ok]"); pg.wait_for_selector("[data-fp=sessoes-todas]", state="hidden", timeout=8000)
            check(f"{tag}: «todas as outras» fecha as outras e deixa esta", not vale(tv) and not vale(pc) and vale(chave))
            # ---------- sair ----------
            pg.evaluate("location.hash='#/settings'"); pg.wait_for_selector("[data-fp=set-logout]:visible"); pg.wait_for_timeout(600); pg.click("[data-fp=set-logout]"); pg.wait_for_selector("[data-fp=login-email]:visible", timeout=25000); pg.wait_for_timeout(600)
            check(f"{tag}: «Terminar sessão» fecha-a também no servidor", not vale(chave))
            # ---------- convidado ----------
            cod = pedir("inviteCreate", authKey=KEY, note="Rita")["result"]["code"]; pg.click("[data-fp=tab-convite]"); pg.fill("[data-fp=login-code]", cod); pg.click("[data-fp=code-submit]"); pg.wait_for_timeout(2500)
            pg.evaluate("location.hash='#/settings'"); pg.wait_for_selector("[data-fp=meu-codigo]", timeout=25000); pg.wait_for_timeout(500); check(f"{tag}: o convidado não vê estas linhas", pg.locator("[data-fp=set-senha],[data-fp=set-sessoes]").count() == 0)
            for sec in ("senha", "sessoes"):
                pg.evaluate("s=>{location.hash='#/settings?sec='+s}", sec); pg.wait_for_timeout(800); check(f"{tag}: nem as abre pelo endereço ({sec})", pg.locator(f"[data-fp={sec}]").count() == 0)
            check(f"{tag}: sem erros", not errs, errs[:2]); ctx.close()
        finally: srv.terminate()
    b.close()
print("FALHAS:", res.count(False)); raise SystemExit(1 if False in res else 0)
