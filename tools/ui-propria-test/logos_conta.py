"""Logótipos dos serviços: só com sessão iniciada, guardados no aparelho, e o nome em texto quando não os há.
Uso: ENGINE=chromium|webkit BASE=http://localhost:8099 python3 logos_conta.py"""
import os, sys
from playwright.sync_api import sync_playwright
import common, mocks
ENGINE = os.environ.get("ENGINE", "chromium"); EXE = os.environ.get("CHROME_EXE", ""); BASE = common.BASE; OUT = os.environ.get("OUT", "")
AUTH = "if(!sessionStorage.getItem('t')){sessionStorage.setItem('t','1');localStorage.setItem('fp.auth2', JSON.stringify({key:'fake-auth-key',email:'tester@example.com'}))}"
N = "document.querySelectorAll('.fp-ini-svc img.fp-lg').length"; T = "[].filter.call(document.querySelectorAll('.fp-ini-svc-name'),function(e){return !e.hidden&&e.offsetWidth>0}).length"
res = []
def check(n, ok, info=""): res.append(bool(ok)); print(("OK   " if ok else "FALHA"), n, info, flush=True)
def espera(pg):
    try: pg.wait_for_function(N + " === 9", timeout=15000)
    except Exception: pass   # a verificação a seguir diz quantos há
def abre(b, prof, st, auth=True):
    c, _ = common.new_ctx(b, prof, st=st)
    if auth: c.add_init_script(AUTH)
    pg = c.new_page(); errs = []; common.collect_errors(pg, errs); pg.goto(BASE + "/ui/index.html#/"); return c, pg, errs
with sync_playwright() as p:
    b = getattr(p, ENGINE).launch(**({"executable_path": EXE} if EXE else {}))
    for prof in ("phone", "mac"):
        st = mocks.State(); c, pg, errs = abre(b, prof, st)
        espera(pg); pg.wait_for_timeout(500)
        check(prof + ": com sessão, os logótipos vêm da conta (um só pedido, para a web)", pg.evaluate(N) == 9 and pg.evaluate(T) == 0 and len(st.logos_hits) == 1 and st.logos_hits[0]["alvo"] == "web", [pg.evaluate(N), pg.evaluate(T), len(st.logos_hits)])
        pg.evaluate("location.hash='#/servico/disney'"); pg.wait_for_selector(".fp-vd-title img.fp-lg", state="attached", timeout=15000); pg.wait_for_timeout(800)
        check(prof + ": Disney+: logótipo no topo e nas cinco marcas", pg.evaluate("document.querySelectorAll('img.fp-lg').length") >= 6, pg.evaluate("document.querySelectorAll('img.fp-lg').length"))
        st.logos_down = True; pg.goto(BASE + "/ui/index.html?r=1#/"); espera(pg)
        check(prof + ": a segunda abertura usa os guardados, sem pedir nada", pg.evaluate(N) == 9 and len(st.logos_hits) == 1, len(st.logos_hits))
        pg.evaluate("(function(){var c=JSON.parse(localStorage.getItem('fp.logos'));c.t=1;localStorage.setItem('fp.logos',JSON.stringify(c))})()"); pg.goto(BASE + "/ui/index.html?r=2#/"); espera(pg); pg.wait_for_timeout(1500)
        check(prof + ": passado um dia e com o servidor em baixo, ficam os guardados", pg.evaluate(N) == 9 and len(st.logos_hits) > 1, len(st.logos_hits))
        st.logos_down = False; pg.goto(BASE + "/ui/index.html?r=3#/"); pg.wait_for_timeout(1500)
        check(prof + ": confirma a versão sem voltar a descarregar", st.logos_hits[-1]["v"] == "t1" and pg.evaluate("Date.now()-JSON.parse(localStorage.getItem('fp.logos')).t<60000") and pg.evaluate(N) == 9)
        pg.evaluate("FP.api.logout()")
        check(prof + ": sair da conta apaga-os do aparelho", pg.evaluate("localStorage.getItem('fp.logos')===null && (function(){var r;FP.logos.when('netflix',function(l){r=l});return r===null})()"))
        n = len(st.logos_hits); pg.evaluate("FP.api.login('tester@example.com','certa')"); pg.wait_for_timeout(500)
        pg.evaluate("window.__l=0;FP.logos.when('netflix',function(l){window.__l=l?1:-1})"); pg.wait_for_timeout(1000)
        check(prof + ": voltar a entrar, sem recarregar, traz os logótipos", pg.evaluate("window.__l") == 1 and len(st.logos_hits) == n + 1, [pg.evaluate("window.__l"), len(st.logos_hits) - n])
        check(prof + ": sem erros", not errs, errs[:3]); c.close()
        st = mocks.State(); st.logos_down = True; c, pg, errs = abre(b, prof, st); pg.wait_for_selector(".fp-ini-svc", timeout=20000); pg.wait_for_timeout(2500)
        check(prof + ": servidor em baixo na primeira vez: ficam os nomes", pg.evaluate(N) == 1 and pg.evaluate(T) == 8 and not errs, [pg.evaluate(N), pg.evaluate(T), errs[:2]])
        if OUT: pg.screenshot(path=f"{OUT}/logos-nomes-{prof}.png")
        c.close()
        st = mocks.State(); c, pg, errs = abre(b, prof, st, auth=False); pg.wait_for_timeout(2000)
        check(prof + ": sem sessão não se pede nada", not st.logos_hits); c.close()
    b.close()
print(sum(res), "de", len(res)); sys.exit(0 if all(res) else 1)
