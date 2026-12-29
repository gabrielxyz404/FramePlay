"""Página da DC dentro da HBO Max: separador «DC», destaque que roda, filas por universo e personagem, e o catálogo completo com Tudo | Filmes | Séries; no Início da HBO não há mais nada da DC.
Grava capturas em OUT. Uso: ENGINE=chromium|webkit OUT=/tmp/dc BASE=http://localhost:8099 python3 servico_dc.py   (IMG_MOCK=1 sem internet)"""
import json, os, sys
from playwright.sync_api import sync_playwright
import common, mocks
from common import PROFILES, NATIVE_JS, collect_errors
ENGINE = os.environ.get("ENGINE", "chromium"); EXE = os.environ.get("CHROME_EXE", ""); OUT = os.environ.get("OUT", "/tmp/dc"); os.makedirs(OUT, exist_ok=True); BASE = os.environ.get("BASE", "http://localhost:8099")
AUTH = "localStorage.setItem('fp.auth2', JSON.stringify({key:'fake-auth-key',email:'tester@example.com'}));localStorage.setItem('fp.auth', JSON.stringify({key:'fake-auth-key',email:'tester@example.com'}));"
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../data/"); le = lambda n: json.load(open(D + n + ".json"))
tudo = le("hbo-dc")["metas"]; g = le("hbo-dc-grupos"); tipo = {m["id"]: m["type"] for m in tudo}; bad = []
def check(n, ok, info=""):
    print("OK   " if ok else "FALHA", n, str(info)[:300], flush=True)
    if not ok: bad.append(n)
check("dados: catálogo completo, com filmes e séries", len(tudo) >= 250 and len(set(tipo)) == len(tudo) and {"movie", "series"} == set(tipo.values()), len(tudo))
check("dados: as filas e os destaques só têm títulos do catálogo", all(i in tipo for x in g["filas"] for i in x["ids"]) and all(i in tipo for i in g["destaques"]) and len(g["destaques"]) >= 5)
GR = "[].map.call(document.querySelectorAll('.fp-poster-grid .fp-poster[data-id]'),e=>e.getAttribute('data-type'))"
with sync_playwright() as p:
    b = getattr(p, ENGINE).launch(**(dict(executable_path=EXE, args=["--no-sandbox"]) if EXE else {}))
    for nome, prof, tam in (("tel", "phone", (412, 915)), ("tel-estreito", "phone", (360, 740)), ("mac", "mac", (1440, 900))):
        errs = []; kw = dict(PROFILES[prof]); kw.update(viewport={"width": tam[0], "height": tam[1]}, locale="pt-PT", service_workers="block", device_scale_factor=2)
        c = b.new_context(**kw); c.add_init_script(NATIVE_JS); mocks.install(c, mocks.State()); c.add_init_script(AUTH)
        if not os.environ.get("IMG_MOCK"):
            for h in ("images.metahub.space", "images.justwatch.com", "image.tmdb.org"): c.route(f"https://{h}/**", lambda r: r.continue_())
        pg = c.new_page(); collect_errors(pg, errs); pg.goto(BASE + "/ui/index.html#/servico/hbo", wait_until="domcontentloaded"); pg.wait_for_selector(".fp-row-track .fp-poster.img-ready", timeout=25000)
        check(nome + ": Início da HBO com o separador DC à vista e sem faixa da DC", pg.evaluate("(()=>{const t=document.querySelector('[data-tab=DC]').getBoundingClientRect();return t.left>=0&&t.right<=innerWidth&&!document.querySelector('.fp-ctab-body [data-marca=dc], .fp-ctab-body .fp-dc')})()"))
        pg.locator("[data-tab=DC]").click(); pg.wait_for_selector(".fp-hero-bg.is-ready", timeout=25000); pg.wait_for_selector(".fp-dc .fp-poster.img-ready", timeout=25000); pg.wait_for_timeout(1200); pg.screenshot(path=f"{OUT}/{nome}-topo.jpg", type="jpeg", quality=85)
        filas = pg.evaluate("[].map.call(document.querySelectorAll('.fp-dc .fp-row'),e=>e.getAttribute('data-fila'))"); check(nome + ": uma fila por grupo, pela ordem dos dados", filas == ["dc-" + x["id"] for x in g["filas"]], filas)
        t1 = pg.evaluate("document.querySelector('.fp-hero-title').textContent"); check(nome + ": o destaque é um dos títulos escolhidos", t1 in [m["name"] for m in tudo if m["id"] in g["destaques"]], t1)   # roda de 8 em 8 s
        pg.evaluate("document.querySelector('.fp-sub').scrollIntoView({block:'center'})"); pg.wait_for_selector(".fp-poster-grid .fp-poster.img-ready", timeout=25000); pg.wait_for_timeout(900); pg.screenshot(path=f"{OUT}/{nome}-tudo.jpg", type="jpeg", quality=85)
        check(nome + ": «Tudo» mostra filmes e séries", set(pg.evaluate(GR)) == {"movie", "series"})
        for n, tp in (("Séries", "series"), ("Filmes", "movie")):
            y = pg.evaluate("scrollY"); pg.locator(f".fp-sub-b[data-n={n}]").click(); pg.wait_for_function("t=>{const l=[].map.call(document.querySelectorAll('.fp-poster-grid .fp-poster[data-id]'),e=>e.getAttribute('data-type'));return l.length>20&&l.every(x=>x===t)}", arg=tp, timeout=9000); pg.wait_for_timeout(300)
            check(f"{nome}: «{n}» troca só a grelha, sem mexer na posição", abs(pg.evaluate("scrollY") - y) < 3 and pg.evaluate("document.querySelectorAll('.fp-dc .fp-row').length") == len(filas), [y, pg.evaluate("scrollY")])
        y = pg.evaluate("scrollY"); pg.locator(".fp-poster-grid .fp-poster").nth(1).click(); pg.wait_for_function("!location.hash.startsWith('#/servico')", timeout=9000); pg.wait_for_timeout(700); pg.evaluate("history.back()"); pg.wait_for_selector(".fp-dc .fp-poster", timeout=15000); pg.wait_for_timeout(2500)
        r = pg.evaluate("[document.querySelector('.fp-ctab.is-active').getAttribute('data-tab'),document.querySelector('.fp-sub-b.is-active').dataset.n,Math.round(scrollY)]"); check(nome + ": ao voltar de um filme fica no mesmo sítio", r[0] == "DC" and r[1] == "Filmes" and abs(r[2] - y) < 40, [y, r])
        check(nome + ": nada transborda", pg.evaluate("document.documentElement.scrollWidth - innerWidth") <= 0); check(nome + ": sem erros", not errs, errs[:2]); c.close()
    b.close()
print("FALHAS:", len(bad)); sys.exit(1 if bad else 0)
