"""Cartões das marcas (Disney+ e DC) com movimento e listas por herói e por equipa da Marvel e da DC.
Ecrã de toque: mexem sempre. Com rato: quietos, e ganham vida ao passar por cima. Só transform e opacity. Com «reduzir movimento» nada mexe. Fora do ecrã param.
Uso: ENGINE=chromium|webkit OUT=/tmp/marcas BASE=http://localhost:8099 python3 marcas_animadas.py   (IMG_MOCK=1 sem internet)"""
import json, os, sys
from playwright.sync_api import sync_playwright
import mocks
from common import PROFILES, NATIVE_JS, collect_errors
ENGINE = os.environ.get("ENGINE", "chromium"); EXE = os.environ.get("CHROME_EXE", ""); OUT = os.environ.get("OUT", "/tmp/marcas"); os.makedirs(OUT, exist_ok=True); BASE = os.environ.get("BASE", "http://localhost:8099")
AUTH = "localStorage.setItem('fp.auth2', JSON.stringify({key:'fake-auth-key',email:'tester@example.com'}));localStorage.setItem('fp.auth', JSON.stringify({key:'fake-auth-key',email:'tester@example.com'}));"
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../data/"); le = lambda n: json.load(open(D + n + ".json")); bad = []
def check(n, ok, info=""):
    print("OK   " if ok else "FALHA", n, str(info)[:300], flush=True)
    if not ok: bad.append(n)
L = le("marcas-listas")
for k, f in (("marvel", "disney-marvel"), ("dc", "hbo-dc")):
    ids = {m["id"] for m in le(f)["metas"]}
    curtas = [l["n"] for l in L[k] if sum(i in ids for i in l["ids"]) < 3]; check(f"dados: as listas da {k} têm títulos no catálogo e sem repetidos", not curtas and all(len(set(l["ids"])) == len(l["ids"]) for l in L[k]), curtas)
VE = "(()=>[...document.querySelectorAll('.fp-marca')].map(c=>{const m=c.querySelector('.fp-mc');return {id:c.dataset.marca,op:+getComputedStyle(m).opacity,an:document.getAnimations().filter(a=>a.effect.target&&m.contains(a.effect.target)&&a.animationName).map(a=>a.playState)}}))()"
PROPS = "(()=>[...new Set(document.getAnimations().filter(a=>a.effect.target&&a.effect.target.closest('.fp-mc')&&a.animationName).flatMap(a=>a.effect.getKeyframes().flatMap(k=>Object.keys(k))))].filter(k=>!['offset','easing','composite','computedOffset','transform','opacity'].includes(k)))()"
with sync_playwright() as p:
    b = getattr(p, ENGINE).launch(**(dict(executable_path=EXE, args=["--no-sandbox"]) if EXE else {}))
    for nome, prof, rm in (("tel", "phone", ""), ("mac", "mac", ""), ("tel-sem-movimento", "phone", "reduce")):
        errs = []; kw = dict(PROFILES[prof]); kw.update(locale="pt-PT", service_workers="block", device_scale_factor=2)
        if rm: kw["reduced_motion"] = rm
        c = b.new_context(**kw); c.add_init_script(NATIVE_JS); mocks.install(c, mocks.State()); c.add_init_script(AUTH); toque = prof == "phone"
        if not os.environ.get("IMG_MOCK"):
            for h in ("images.metahub.space", "images.justwatch.com", "image.tmdb.org"): c.route(f"https://{h}/**", lambda r: r.continue_())
        pg = c.new_page(); collect_errors(pg, errs)
        for s, n in (("disney", 5), ("hbo", 1)):
            pg.goto(f"{BASE}/ui/index.html#/servico/{s}"); pg.reload(); pg.wait_for_selector(".fp-marca .fp-mc", state="attached", timeout=25000); pg.wait_for_selector(".fp-mc-f", state="attached", timeout=25000)
            if not toque: pg.mouse.move(700, 5)
            pg.wait_for_timeout(1500); v = pg.evaluate(VE); pg.screenshot(path=f"{OUT}/{nome}-{s}.jpg", type="jpeg", quality=88)
            check(f"{nome} {s}: {n} cartões com cenário", len(v) == n, v)
            if rm: check(f"{nome} {s}: nada mexe", all(not x["an"] for x in v), v); continue
            if toque:
                check(f"{nome} {s}: os cenários vêem-se e mexem sem tocar", all(x["op"] == 1 and x["an"] and set(x["an"]) == {"running"} for x in v), v)
                pg.evaluate("window.scrollTo(0, 2600)"); pg.wait_for_timeout(700); v = pg.evaluate(VE); check(f"{nome} {s}: fora do ecrã param", all(set(x["an"]) == {"paused"} for x in v), v); pg.evaluate("window.scrollTo(0, 0)")
            else:
                check(f"{nome} {s}: em repouso não se vê nem mexe", all(x["op"] == 0 and "running" not in x["an"] for x in v), v)
                for i in range(n):
                    pg.locator(".fp-marca").nth(i).hover(); pg.wait_for_timeout(500); v = pg.evaluate(VE)
                    check(f"{nome} {s}: com o rato em cima só o {v[i]['id']} ganha vida", v[i]["op"] == 1 and set(v[i]["an"]) == {"running"} and all(x["op"] < 1 and "running" not in x["an"] for j, x in enumerate(v) if j != i), v)
                    pg.screenshot(path=f"{OUT}/{nome}-{v[i]['id']}.jpg", type="jpeg", quality=88)
            check(f"{nome} {s}: só mexe em transform e opacity", not pg.evaluate(PROPS), pg.evaluate(PROPS)); check(f"{nome} {s}: nada transborda", pg.evaluate("document.documentElement.scrollWidth - innerWidth") <= 0)
        if not rm:
            pg.goto(f"{BASE}/ui/index.html#/servico/disney"); pg.reload(); pg.wait_for_selector(".fp-marca[data-marca=marvel]", timeout=25000); pg.wait_for_timeout(1200); pg.locator(".fp-marca[data-marca=marvel]").click(); pg.wait_for_selector(".fp-filas .fp-row", timeout=25000); pg.wait_for_timeout(1500)
            k = pg.evaluate("(()=>({t:[...document.querySelectorAll('.fp-row-title')].map(e=>e.textContent),h:[...document.querySelectorAll('.fp-lm-h')].map(e=>e.textContent),v:[...document.querySelectorAll('.fp-filas .fp-row')].map(e=>e.querySelectorAll('.fp-poster').length)}))()")
            check(nome + ": Marvel: a ordem da história fica em cima e depois vêm as equipas e os heróis", k["t"][0] == "Pela ordem da história" and k["t"][1:1 + len(L["marvel"])] == [l["n"] for l in L["marvel"]] and k["h"] == ["Equipas", "Heróis", "Todos os títulos"] and min(k["v"]) > 2, k)
            W = pg.viewport_size; pg.set_viewport_size({"width": W["width"], "height": 3200}); pg.wait_for_timeout(2500); pg.screenshot(path=f"{OUT}/{nome}-pagina-marvel.jpg", type="jpeg", quality=85)
        check(nome + ": sem erros", not errs, errs[:2]); c.close()
    b.close()
print("FALHAS:", len(bad)); sys.exit(1 if bad else 0)
