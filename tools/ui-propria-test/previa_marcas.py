"""Capturas das páginas da Marvel e da DC (listas por herói) e dos cartões das marcas com foto, com várias fotos à escolha. Só imagens da página, para ver antes de decidir.
Uso: ENGINE=chromium OUT=/tmp/previa BASE=http://localhost:8099 python3 previa_marcas.py"""
import json, os
from playwright.sync_api import sync_playwright
import mocks
from common import PROFILES, NATIVE_JS
OUT = os.environ.get("OUT", "/tmp/previa"); os.makedirs(OUT, exist_ok=True); BASE = os.environ.get("BASE", "http://localhost:8099")
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../data/")
AUTH = "localStorage.setItem('fp.auth2', JSON.stringify({key:'fake-auth-key',email:'tester@example.com'}));"
CAND = {"disney": ("disney-disney", "tt0101414 tt0325980 tt27419466 tt2948356 tt0328880 tt0363771"), "pixar": ("disney-pixar", "tt0435761 tt29355505 tt0198781 tt3606756 tt22022452 tt2380307"),
        "marvel": ("disney-marvel", "tt0848228 tt4154796 tt4154756 tt2395427 tt0848228 tt4154796"), "starwars": ("disney-starwars", "tt0080684 tt0076759 tt30825738 tt8111088 tt13622776 tt0086190"),
        "natgeo": ("disney-natgeo", "tt43661815 tt0428803 tt2395695 tt7775622 tt10115054 tt5929776"), "dc": ("hbo-dc", "tt0974015 tt12361974 tt5950044 tt0275137 tt3060952 tt2975590")}
BG = {k: [next((m["background"] for m in json.load(open(D + f + ".json"))["metas"] if m["id"] == i), "") for i in l.split()] for k, (f, l) in CAND.items()}
with sync_playwright() as p:
    b = p.chromium.launch(); ok = True
    for v in ("1", "2"):
        kw = dict(PROFILES["phone"]); kw.update(viewport={"width": 412, "height": 893}, locale="pt-PT", service_workers="block", device_scale_factor=2)
        c = b.new_context(**kw); c.add_init_script(NATIVE_JS); mocks.install(c, mocks.State()); c.add_init_script(AUTH + "localStorage.setItem('fp.previa','%s')" % v)
        for h in ("images.metahub.space", "images.justwatch.com", "image.tmdb.org"): c.route(f"https://{h}/**", lambda r: r.continue_())
        pg = c.new_page()
        for s, t in (("disney", "Marvel"), ("hbo", "DC")):
            pg.goto(f"{BASE}/ui/index.html#/servico/{s}"); pg.reload(); pg.wait_for_selector(".fp-marcas", timeout=25000); pg.wait_for_timeout(3500)
            if v == "1":
                pg.screenshot(path=f"{OUT}/inicio-{s}.jpg", type="jpeg", quality=92); pg.add_style_tag(content=".fp-marca{color:transparent!important}.fp-marca .fp-lg{visibility:hidden}")
                for n in range(6):
                    pg.evaluate("""([bg,n])=>Promise.all([...document.querySelectorAll('.fp-marca')].map(c=>{const f=c.querySelector('.fp-marca-f'),u=FP.leve(bg[c.dataset.marca][n]);return new Promise(r=>{const i=new Image();i.onload=i.onerror=()=>{if(f)f.src=u;setTimeout(r,500)};i.src=u})}))""", [BG, n])
                    pg.locator(".fp-marcas").screenshot(path=f"{OUT}/cartoes-{s}-{n}.png")
            pg.locator(f".fp-marca[data-marca={t.lower()}]").click(); pg.wait_for_timeout(2500)
            if v == "2": pg.locator(".fp-lm-b").nth(1).click(); pg.wait_for_timeout(1500)
            pg.set_viewport_size({"width": 412, "height": 3000}); pg.wait_for_timeout(6000); pg.screenshot(path=f"{OUT}/pagina-{v}-{s}.jpg", type="jpeg", quality=92); pg.set_viewport_size({"width": 412, "height": 893})
            print("OK", v, s, flush=True)
        c.close()
    b.close()
