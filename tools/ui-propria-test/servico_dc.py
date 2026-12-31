"""Página da DC dentro da HBO Max, igual às das marcas do Disney+: cartão com o logótipo no Início da HBO, separador com o logótipo, e o catálogo completo com Tudo | Filmes | Séries.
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
check("dados (página da DC na TV): as filas e os destaques só têm títulos do catálogo", all(i in tipo for x in g["filas"] for i in x["ids"]) and all(i in tipo for i in g["destaques"]) and len(g["destaques"]) >= 5)
LISTAS = [l["n"] for l in le("marcas-listas")["dc"]]
GR = "[].map.call(document.querySelectorAll('.fp-poster-grid .fp-poster[data-id]'),e=>e.getAttribute('data-type'))"
with sync_playwright() as p:
    b = getattr(p, ENGINE).launch(**(dict(executable_path=EXE, args=["--no-sandbox"]) if EXE else {}))
    for nome, prof, tam in (("tel", "phone", (412, 915)), ("tel-estreito", "phone", (360, 740)), ("mac", "mac", (1440, 900))):
        errs = []; kw = dict(PROFILES[prof]); kw.update(viewport={"width": tam[0], "height": tam[1]}, locale="pt-PT", service_workers="block", device_scale_factor=2)
        c = b.new_context(**kw); c.add_init_script(NATIVE_JS); mocks.install(c, mocks.State()); c.add_init_script(AUTH)
        if not os.environ.get("IMG_MOCK"):
            for h in ("images.metahub.space", "images.justwatch.com", "image.tmdb.org"): c.route(f"https://{h}/**", lambda r: r.continue_())
        pg = c.new_page(); collect_errors(pg, errs); pg.goto(BASE + "/ui/index.html#/servico/hbo", wait_until="domcontentloaded"); pg.wait_for_selector(".fp-row-track .fp-poster.img-ready", timeout=25000)
        SEP = "[].filter.call(document.querySelectorAll('.fp-ctab'),e=>e.getClientRects().length).map(e=>e.getAttribute('data-tab'))"; check(nome + ": no Início da HBO a DC não está na fila de separadores", pg.evaluate(SEP) == ["Início", "Filmes", "Séries"], pg.evaluate(SEP))
        k = pg.evaluate("(()=>{const e=document.querySelectorAll('.fp-marcas .fp-marca'),h=document.querySelector('.fp-hero').getBoundingClientRect(),f=document.querySelector('.fp-row').getBoundingClientRect();if(e.length!==1)return null;const r=e[0].getBoundingClientRect(),i=e[0].querySelector('img');return {nome:e[0].getAttribute('aria-label'),logo:!!i&&i.naturalWidth>0,entre:r.top>=h.bottom-2&&r.bottom<=f.top,alto:r.height,larg:r.width/innerWidth,dentro:r.left>=0&&r.right<=innerWidth}})()")
        check(nome + ": um cartão com o logótipo da DC entre o destaque e a primeira fila", k and k["nome"] == "DC" and k["logo"] and k["entre"] and k["alto"] >= 60 and k["larg"] > .8 and k["dentro"], k); pg.screenshot(path=f"{OUT}/{nome}-inicio.jpg", type="jpeg", quality=85)
        pg.locator(".fp-marcas .fp-marca").click(); pg.wait_for_selector(".fp-poster-grid .fp-poster", state="attached", timeout=25000)
        # a grelha fica por baixo das listas e as capas dela são «lazy»: longe do ecrã o motor pode não as pedir; vai-se até ela e volta-se ao cimo
        pg.evaluate("document.querySelector('.fp-poster-grid').scrollIntoView()"); pg.wait_for_selector(".fp-poster-grid .fp-poster.img-ready", timeout=25000); pg.evaluate("scrollTo(0,0)"); pg.wait_for_timeout(900); pg.screenshot(path=f"{OUT}/{nome}-tudo.jpg", type="jpeg", quality=85)
        check(nome + ": o cartão abre o separador da DC, com o logótipo", pg.evaluate("(()=>{const t=document.querySelector('.fp-ctab.is-active');return t.getAttribute('data-tab')==='DC'&&t.getAttribute('aria-label')==='DC'&&!!t.querySelector('img')&&getComputedStyle(t.querySelector('img')).opacity==='1'&&t.querySelector('img').getBoundingClientRect().height>=24})()"))
        check(nome + ": na página da DC o separador dela aparece, inteiro", pg.evaluate(SEP) == ["Início", "Filmes", "Séries", "DC"] and pg.evaluate("(()=>{const t=document.querySelector('[data-tab=DC]').getBoundingClientRect();return t.left>=0&&t.right<=innerWidth})()"))
        k = pg.evaluate("(()=>{const s=document.querySelector('.fp-sub').getBoundingClientRect(),r=[...document.querySelectorAll('.fp-filas .fp-row')];return [!!document.querySelector('.fp-hero'),[...document.querySelectorAll('.fp-lm-h')].map(e=>e.textContent),r.length,r.length&&r[r.length-1].getBoundingClientRect().bottom<=s.top,r.map(e=>e.querySelector('.fp-row-title').textContent)]})()")
        check(nome + ": sem destaque; as listas por herói e por equipa, e o catálogo completo por baixo", not k[0] and k[1] == ["Heróis", "Equipas", "Todos os títulos"] and k[2] == len(LISTAS) and k[3] and k[4] == LISTAS, k)
        check(nome + ": «Tudo» mostra filmes e séries", set(pg.evaluate(GR)) == {"movie", "series"})
        for n, tp in (("Séries", "series"), ("Filmes", "movie")):
            pg.evaluate("document.querySelector('.fp-sub').scrollIntoView({block:'center'})"); pg.wait_for_timeout(400); y = pg.evaluate("scrollY"); pg.evaluate("window.__cl=[];if(!window.__ouve){window.__ouve=1;for(const t of ['pointerdown','pointerup','click'])addEventListener(t,e=>__cl.push([t,e.target.className,Math.round(e.clientY),Math.round(document.querySelector('.fp-sub').getBoundingClientRect().top),scrollY]),true)}"); pg.locator(f".fp-sub-b[data-n={n}]").click()
            try: pg.wait_for_function("t=>{const l=[].map.call(document.querySelectorAll('.fp-poster-grid .fp-poster[data-id]'),e=>e.getAttribute('data-type'));return l.length>20&&l.every(x=>x===t)}", arg=tp, timeout=9000)
            except Exception as e:   # diz o que aconteceu ao toque, em vez de só «tempo esgotado»
                print("INFO", nome, n, pg.evaluate("({cl:__cl,ativo:document.querySelector('.fp-sub-b.is-active').dataset.n,y:scrollY,sub:document.querySelector('.fp-sub').getBoundingClientRect().top,n:document.querySelectorAll('.fp-poster-grid .fp-poster[data-id]').length,g:document.querySelectorAll('.fp-poster-grid').length,hash:location.hash})"), flush=True); raise
            pg.wait_for_timeout(300)
            check(f"{nome}: «{n}» troca só a grelha, sem mexer na posição", abs(pg.evaluate("scrollY") - y) < 3, [y, pg.evaluate("scrollY")])
        pg.locator(".fp-poster-grid .fp-poster").nth(1).scroll_into_view_if_needed(); pg.wait_for_timeout(400); TG = "Math.round(document.querySelector('.fp-poster-grid').getBoundingClientRect().top)"; y = pg.evaluate("scrollY"); g0 = pg.evaluate(TG); pg.locator(".fp-poster-grid .fp-poster").nth(1).click(); pg.wait_for_function("!location.hash.startsWith('#/servico')", timeout=9000); pg.wait_for_timeout(700); pg.evaluate("history.back()"); pg.wait_for_selector(".fp-poster-grid .fp-poster", timeout=15000); pg.wait_for_timeout(2500)
        r = pg.evaluate("[document.querySelector('.fp-ctab.is-active').getAttribute('data-tab'),document.querySelector('.fp-sub-b.is-active').dataset.n,Math.round(scrollY)]"); g1 = pg.evaluate(TG); check(nome + ": ao voltar de um filme a grelha está no mesmo sítio do ecrã", r[0] == "DC" and r[1] == "Filmes" and abs(g1 - g0) < 40, [g0, g1, y, r])
        check(nome + ": nada transborda", pg.evaluate("document.documentElement.scrollWidth - innerWidth") <= 0); check(nome + ": sem erros", not errs, errs[:2]); c.close()
    b.close()
print("FALHAS:", len(bad)); sys.exit(1 if bad else 0)
