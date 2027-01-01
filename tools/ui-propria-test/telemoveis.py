"""Os telemóveis do dono, ao alto e deitados: S25 (360x780, 3x) e S25 Ultra / S26 Ultra (412x891, 3,5x). Deitados passam dos 701 px de largura com 360-412 px de altura (css/deitado.css).
Verifica, sem transbordo horizontal: Início (botões e fila dos serviços no primeiro ecrã, foto à vista), serviço («Ver» no primeiro ecrã), ficha (título e «Ver» no primeiro ecrã; ao alto os quatro
separadores cabem), Addons (nomes dos números sem se partirem). Uso: ENGINE=chromium OUT=/tmp/out BASE=http://localhost:8099 python3 telemoveis.py (dados simulados)."""
import os, sys
from playwright.sync_api import sync_playwright
import common
from common import new_ctx, collect_errors, BASE, UA_AND
ENGINE = os.environ.get("ENGINE", "chromium"); OUT = os.environ.get("OUT", "/tmp/telemoveis"); os.makedirs(OUT, exist_ok=True)
AUTH = "localStorage.setItem('fp.auth2', JSON.stringify({key:'fake-auth-key',email:'tester@example.com'}));localStorage.setItem('fp.auth', JSON.stringify({key:'fake-auth-key',email:'tester@example.com'}))"
APARELHOS = {"s25": (360, 780, 3, "SM-S931B"), "ultra": (412, 891, 3.5, "SM-S948B")}
res = []
def check(n, ok, info=""):
    res.append(bool(ok)); print(("OK   " if ok else "FALHA"), n, str(info)[:300], flush=True)
CX = "s=>{var e=[].find.call(document.querySelectorAll(s),e=>e.offsetWidth>0);if(!e)return null;var r=e.getBoundingClientRect();return {x:r.left,y:r.top,r:r.right,b:r.bottom}}"
def dentro(pg, nome, sel):
    c = pg.evaluate(CX, sel); W, H = pg.evaluate("[innerWidth,innerHeight]")
    check(nome, c and c["y"] >= 0 and c["b"] <= H + 1 and c["x"] >= -1 and c["r"] <= W + 1, f"{c} em {W}x{H}")
def abre(pg, rota, sel):
    pg.evaluate("h=>{location.hash=h}", rota); pg.wait_for_selector(sel, timeout=20000); pg.wait_for_timeout(900)
with sync_playwright() as p:
    b = getattr(p, ENGINE).launch()
    for ap, (w, h, d, modelo) in APARELHOS.items():
        for deitado in (False, True):
            n = ap + ("-deitado" if deitado else "")
            common.PROFILES[n] = dict(viewport={"width": h if deitado else w, "height": w if deitado else h}, user_agent=UA_AND.replace("Pixel 8", modelo), device_scale_factor=d, is_mobile=True, has_touch=True)
            ctx, _ = new_ctx(b, n); ctx.add_init_script(AUTH); pg = ctx.new_page(); errs = []; collect_errors(pg, errs)
            def fim(ecra):
                sw, W = pg.evaluate("[document.documentElement.scrollWidth,innerWidth]"); check(f"{n} {ecra}: sem transbordo", sw <= W + 1, f"{sw}/{W}"); pg.screenshot(path=f"{OUT}/{n}-{ecra}.png")
            pg.goto(BASE + "/ui/index.html#/"); pg.wait_for_selector(".fp-ini-svc", state="attached", timeout=40000); pg.wait_for_timeout(1500)
            dentro(pg, f"{n} Início: botões do destaque no ecrã", ".fp-ini-slide:not([aria-hidden=true]) .fp-ini-actions, .fp-ini-actions")
            dentro(pg, f"{n} Início: fila dos serviços no ecrã", ".fp-ini-svcs") if deitado else None
            fim("inicio")
            abre(pg, "#/servico/netflix", ".fp-hero-btn.is-primary"); dentro(pg, f"{n} serviço: «Ver» no ecrã", ".fp-hero-btn.is-primary"); fim("servico")
            abre(pg, "#/detail/series/tt0944947", ".fp-dp-play"); dentro(pg, f"{n} ficha: título no ecrã", ".fp-dp-title"); dentro(pg, f"{n} ficha: «Ver» no ecrã", ".fp-dp-play")
            t = pg.evaluate("()=>{var e=document.querySelector('.fp-dp-tabs');return [e.scrollWidth,e.clientWidth]}"); check(f"{n} ficha: os separadores cabem", t[0] <= t[1] + 1, t); fim("ficha")
            abre(pg, "#/addons", ".fp-ap-stat .fp-ap-sl")
            alt = pg.evaluate("[].map.call(document.querySelectorAll('.fp-ap-stat .fp-ap-sl'),e=>Math.round(e.getBoundingClientRect().height/parseFloat(getComputedStyle(e).fontSize)*10)/10)")
            check(f"{n} Addons: nomes em duas linhas no máximo", alt and max(alt) <= 3.2, alt); fim("addons")
            check(f"{n}: sem erros", not errs, errs[:3]); ctx.close()
    b.close()
print(f"{sum(res)}/{len(res)}"); sys.exit(0 if all(res) else 1)
