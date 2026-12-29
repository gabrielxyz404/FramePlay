"""Capturas da página da DC (HBO Max) nas três versões, com as imagens verdadeiras (IMG_MOCK=1: sem internet). OUT=/tmp/dc python3 dc_capturas.py"""
import os, sys
from concurrent.futures import ThreadPoolExecutor
from playwright.sync_api import sync_playwright
import common, mocks
from common import PROFILES, NATIVE_JS, collect_errors
OUT = os.environ.get("OUT", "/tmp/dc"); os.makedirs(OUT, exist_ok=True); BASE = os.environ.get("BASE", "http://localhost:8099")
AUTH = "localStorage.setItem('fp.auth2', JSON.stringify({key:'fake-auth-key',email:'tester@example.com'}));localStorage.setItem('fp.auth', JSON.stringify({key:'fake-auth-key',email:'tester@example.com'}));"
def uma(a):
    v, prof = a; errs = []
    with sync_playwright() as p:
        b = p.chromium.launch(**({"executable_path": os.environ["CHROME_EXE"]} if os.environ.get("CHROME_EXE") else {})); kw = dict(PROFILES[prof]); kw.update(locale="pt-PT", service_workers="block", device_scale_factor=2)
        c = b.new_context(**kw); c.add_init_script(NATIVE_JS); mocks.install(c, mocks.State()); c.add_init_script(AUTH + f"localStorage.setItem('fp.dc','{v}')")
        if not os.environ.get("IMG_MOCK"):
            for h in ("images.metahub.space", "images.justwatch.com", "image.tmdb.org"): c.route(f"https://{h}/**", lambda r: r.continue_())
        pg = c.new_page(); collect_errors(pg, errs); pg.goto(BASE + "/ui/index.html#/servico/hbo", wait_until="domcontentloaded"); pg.wait_for_selector(".fp-dc-porta", timeout=25000); pg.wait_for_selector(".fp-row-track .fp-poster.img-ready", timeout=25000)
        if v == "a":
            pg.wait_for_timeout(2500); pg.evaluate("document.querySelector('.fp-dc-porta').scrollIntoView({block:'center'})"); pg.wait_for_timeout(1500); pg.screenshot(path=f"{OUT}/entrada-{prof}.jpg", type="jpeg", quality=82)
        pg.evaluate("document.querySelector('.fp-dc-porta').click()"); pg.wait_for_selector(".fp-poster.img-ready", timeout=25000); pg.wait_for_timeout(3500)
        H = pg.viewport_size["height"]
        for i in range(4):
            pg.evaluate(f"window.scrollTo(0,{int(i * H * .8)})"); pg.wait_for_timeout(1500 if i else 300); pg.screenshot(path=f"{OUT}/{v}-{prof}-{i}.jpg", type="jpeg", quality=82)
        if v == "b":
            pg.evaluate("window.scrollTo(0,0)"); pg.locator("[data-p=batman]").click(); pg.wait_for_timeout(2500); pg.screenshot(path=f"{OUT}/{v}-{prof}-batman.jpg", type="jpeg", quality=82)
        print(v, prof, "erros:", errs, "transborda:", pg.evaluate("document.documentElement.scrollWidth - innerWidth"), "capas:", pg.locator(".fp-poster-grid .fp-poster").count()); b.close()
def candidatas():   # escolha das fotos: as largas de cada personagem e universo (sai depois de escolhidas)
    import json
    D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../data/"); g = json.load(open(D + "hbo-dc-grupos.json")); por = {m["id"]: m for m in json.load(open(D + "hbo-dc.json"))["metas"]}
    h = "<body style='margin:0;background:#111;color:#fff;font:13px sans-serif'>"
    for x in g["personagens"] + g["universos"]:
        h += f"<b>{x['title']}</b><div style='display:flex;gap:4px;margin:2px 0 8px'>"
        for i in x["ids"][:7]:
            m = por.get(i)
            if m and m.get("background"): h += f"<div style='width:230px'><img src='{m['background']}' style='width:230px;height:129px;object-fit:cover;display:block'>{(m.get('en') or m['name'])[:26]} {m.get('releaseInfo')}</div>"
        h += "</div>"
    with sync_playwright() as p:
        b = p.chromium.launch(**({"executable_path": os.environ["CHROME_EXE"]} if os.environ.get("CHROME_EXE") else {})); pg = b.new_page(viewport={"width": 1640, "height": 900}); pg.set_content(h); pg.wait_for_timeout(9000); pg.screenshot(path=f"{OUT}/candidatas.jpg", type="jpeg", quality=75, full_page=True); b.close()
if not os.environ.get("IMG_MOCK"): candidatas()
with ThreadPoolExecutor(3) as ex: list(ex.map(uma, [(v, p) for v in "abc" for p in ("phone", "mac")]))
