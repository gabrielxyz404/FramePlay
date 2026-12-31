"""Capturas das páginas da Marvel e da DC (listas por herói) e dos cartões das marcas com foto, com várias fotos à escolha. Só imagens da página, para ver antes de decidir.
Uso: ENGINE=chromium OUT=/tmp/previa BASE=http://localhost:8099 python3 previa_marcas.py"""
import json, os
from playwright.sync_api import sync_playwright
import mocks
from common import PROFILES, NATIVE_JS
OUT = os.environ.get("OUT", "/tmp/previa"); os.makedirs(OUT, exist_ok=True); BASE = os.environ.get("BASE", "http://localhost:8099")
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../data/")
AUTH = "localStorage.setItem('fp.auth2', JSON.stringify({key:'fake-auth-key',email:'tester@example.com'}));"
CAND = {"marvel": ("disney-marvel", "tt2395427 tt0848228 tt4154756"), "dc": ("hbo-dc", "tt0974015 tt12361974")}
BG = {k: [next((m["background"] for m in json.load(open(D + f + ".json"))["metas"] if m["id"] == i), "") for i in l.split()] for k, (f, l) in CAND.items()}
with sync_playwright() as p:
    b = p.chromium.launch()
    for q in ("phone", "mac"):
        kw = dict(PROFILES[q]); kw.update(locale="pt-PT", service_workers="block", device_scale_factor=3 if q == "phone" else 2)
        c = b.new_context(**kw); c.add_init_script(NATIVE_JS); mocks.install(c, mocks.State()); c.add_init_script(AUTH)
        for h in ("images.metahub.space", "images.justwatch.com", "image.tmdb.org"): c.route(f"https://{h}/**", lambda r: r.continue_())
        pg = c.new_page()
        for s, t in (("disney", "marvel"), ("hbo", "dc")):
            pg.goto(f"{BASE}/ui/index.html#/servico/{s}"); pg.reload(); pg.wait_for_selector(".fp-mc-f", state="attached", timeout=25000); pg.wait_for_timeout(2500)
            if q == "phone": pg.screenshot(path=f"{OUT}/inicio-{s}.jpg", type="jpeg", quality=90)
            pg.add_style_tag(content=".fp-mc,.fp-mc *,.fp-mc::before{animation:none!important}.fp-mc{opacity:1!important}.fp-mc::before,.fp-mc::after{display:none}.fp-marca{color:transparent!important;border-radius:0!important}.fp-marca .fp-lg{visibility:hidden}")
            pg.wait_for_timeout(700)
            for n in range(len(BG[t])):
                pg.evaluate("""([u,t])=>new Promise(r=>{const f=document.querySelector('.is-'+t+' .fp-mc-f');f.onload=f.onerror=()=>setTimeout(r,400);f.src=FP.leve(u)})""", [BG[t][n], t]) if n else None
                pg.locator(f".fp-marca[data-marca={t}]").screenshot(path=f"{OUT}/cartao-{q}-{t}-{n}.png")
            print("OK", q, s, flush=True)
        c.close()
    b.close()
