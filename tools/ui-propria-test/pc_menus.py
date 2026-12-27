"""Computador (PC e Mac): botão direito num título do «Continuar a ver» (Início e página do serviço) dá para o tirar de lá; o menu mostra os perfis todos sem barra de rolagem. ENGINE, BASE, OUT como nas outras provas."""
import os, sys
from playwright.sync_api import sync_playwright
import mocks
from common import PROFILES, NATIVE_JS
ENGINE = os.environ.get("ENGINE", "chromium"); OUT = os.environ.get("OUT", "/tmp/out"); os.makedirs(OUT, exist_ok=True); BASE = os.environ.get("BASE", "http://localhost:8099"); EXE = os.environ.get("CHROME_EXE", ""); bad = []
AUTH = "localStorage.setItem('fp.auth2', JSON.stringify({key:'fake-auth-key',email:'tester@example.com'}))"
def check(n, ok, info=""):
    print("OK   " if ok else "FALHA", n, str(info)[:300], flush=True)
    if not ok: bad.append(n)
with sync_playwright() as p:
    b = getattr(p, ENGINE).launch(**(dict(executable_path=EXE, args=["--no-sandbox"]) if EXE and ENGINE == "chromium" else {}))
    for nome, ua in (("mac", PROFILES["mac"]["user_agent"]), ("pc", PROFILES["mac"]["user_agent"].replace("Macintosh; Intel Mac OS X 10_15_7", "Windows NT 10.0; Win64; x64") + " GabiFlixWin")):
        st = mocks.State(); st.lib = [mocks.lib_item("tt0816692", "Interstellar", "movie", 1), mocks.lib_item("tt0944947", "Game of Thrones", "series", 2), mocks.lib_item("tt0133093", "The Matrix", "movie", 3)]
        c = b.new_context(**{**PROFILES["mac"], "user_agent": ua, "viewport": {"width": 1707, "height": 960}, "locale": "pt-PT", "service_workers": "block"}); c.add_init_script(NATIVE_JS); mocks.install(c, st); c.add_init_script(AUTH)
        pg = c.new_page(); pg.goto(BASE + "/ui/index.html#/"); pg.wait_for_selector(".fp-ini-nowrow", timeout=30000); pg.wait_for_timeout(1500)
        ids = lambda: pg.evaluate("[].map.call(document.querySelectorAll('.fp-ini-nowrow'),e=>e.getAttribute('data-id'))"); n0 = ids()
        pg.locator(".fp-ini-nowrow").nth(1).click(button="right"); pg.wait_for_timeout(400); pg.screenshot(path=f"{OUT}/{nome}-direito.png")
        r = pg.locator(".fp-mt-pop [data-fp=cw-remove]"); check(f"{nome}: o botão direito no Continuar a ver mostra «Remover»", r.count() == 1 and r.is_visible(), pg.evaluate("(document.querySelector('.fp-mt-pop')||{}).innerText"))
        if r.count(): r.click(); pg.wait_for_timeout(1200)
        check(f"{nome}: sai só esse e nada se abre", ids() == [n0[0]] + n0[2:] and pg.evaluate("location.hash") in ("", "#/") and not pg.locator(".fp-mt-pop").count(), [n0, ids()])
        pg.locator(".fp-ini-nowrow").nth(0).click(button="right"); pg.wait_for_timeout(200); pg.keyboard.press("Escape"); pg.wait_for_timeout(200); check(f"{nome}: Esc fecha sem tirar nada", len(ids()) == len(n0) - 1 and not pg.locator(".fp-mt-pop").count())
        for n in (3, 4):   # menu ☰ com 4 e com 5 perfis (o máximo)
            pg.evaluate("n=>{var a=FP.profiles.list().slice(0,1);if(!window.__l)window.__l=a;var l=window.__l.concat(['Marina','Luis','Gonçalo','Alexandrina'].slice(0,n).map((x,i)=>({id:'x'+i,name:x,avatar:'a'+(i+2)})));FP.profiles.list=()=>l}", n)
            pg.locator(".fp-top-menu:visible, .fp-ini-menubtn:visible").first.click(); pg.wait_for_selector(".fp-mv-others", timeout=5000); pg.wait_for_timeout(500); pg.screenshot(path=f"{OUT}/{nome}-perfis{n}.png")
            m = pg.evaluate("(()=>{var o=document.querySelector('.fp-mv-others'),b=o.getBoundingClientRect(),c=getComputedStyle(o);return {over:c.overflowX,sw:o.scrollWidth-o.clientWidth,sh:o.scrollHeight-o.clientHeight,barra:o.offsetHeight-o.clientHeight,linhas:new Set([].map.call(o.children,x=>Math.round(x.getBoundingClientRect().top))).size,fora:[].some.call(o.children,x=>{var r=x.getBoundingClientRect();return r.right>b.right+1||r.bottom>b.bottom+1}),n:o.children.length}})()")
            check(f"{nome}: {n + 1} perfis à vista, sem barra", m["n"] == n and m["over"] == "visible" and m["sw"] <= 0 and m["barra"] == 0 and not m["fora"] and m["linhas"] == 1, m); pg.keyboard.press("Escape"); pg.wait_for_timeout(500)
        c.close()
    b.close()
print("FALHAS:", len(bad)); sys.exit(1 if bad else 0)
