"""O destaque do Início segue o dedo (telemóvel e tablet), o menu e as folhas de baixo entram, saem e puxam-se com movimento. No Mac o destaque troca aparecendo por cima.
Uso: BASE=http://localhost:8099 python3 inicio_dedo.py   (os toques vão pelo Chrome DevTools: só Chromium)"""
import io
from PIL import Image
from playwright.sync_api import sync_playwright
from common import new_ctx, collect_errors, BASE, PROFILES
res = []
def check(n, ok, info=""): res.append(bool(ok)); print("OK   " if ok else "FALHA", n, str(info)[:300], flush=True)
AUTH = "localStorage.setItem('fp.auth2', JSON.stringify({key:'fake-auth-key',email:'tester@example.com'}));localStorage.setItem('fp.auth', JSON.stringify({key:'fake-auth-key',email:'tester@example.com'}))"
SVG = '<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="1920"><rect width="1280" height="1920" fill="#456"/></svg>'
PROFILES["tablet"] = dict(PROFILES["phone"], viewport={"width": 1280, "height": 800})
REG = """s=>{window.L=[];let on=1,n=0;const id=new WeakMap();window.fim=()=>{on=0;return L};const f=()=>{if(!on)return;L.push([...document.querySelectorAll(s)].filter(e=>getComputedStyle(e).visibility!='hidden').map(e=>{if(!id.has(e))id.set(e,++n);const r=e.getBoundingClientRect();return [id.get(e),r.left,r.top]}));requestAnimationFrame(f)};requestAnimationFrame(f)}"""
T = "()=>{const l=[...document.querySelectorAll('.fp-ini-slide:not(.is-next)')];return l.length+'|'+l.at(-1).querySelector('.fp-ini-title').textContent+'|'+getComputedStyle(l.at(-1)).transform}"
PONTO = "()=>[...document.querySelectorAll('.fp-ini-pg')].findIndex(e=>e.classList.contains('is-on'))"
def abre(b, prof):
    ctx, st = new_ctx(b, prof); ctx.add_init_script(AUTH); ctx.route("**/image.tmdb.org/**", lambda r: r.fulfill(status=200, content_type="image/svg+xml", body=SVG)); pg = ctx.new_page(); errs = []; collect_errors(pg, errs)
    pg.goto(BASE + "/ui/index.html"); pg.wait_for_selector(".fp-ini-slide:not(.is-next) .fp-ini-title", timeout=30000); pg.wait_for_timeout(3000); return ctx, pg, errs
with sync_playwright() as p:
    b = p.chromium.launch()
    for prof in ("phone", "tablet"):
        ctx, pg, errs = abre(b, prof); c = ctx.new_cdp_session(pg); W = pg.viewport_size["width"]; y = 330
        def t(tipo, x=None, y=y): c.send("Input.dispatchTouchEvent", dict(type="touch" + tipo, touchPoints=[] if x is None else [dict(x=x, y=y)]))
        def arrasta(xs):
            t("Start", xs[0]); [(t("Move", x), pg.wait_for_timeout(16)) for x in xs[1:]]
        def mede(g):
            pg.evaluate(REG, ".fp-ini-slide"); g(); pg.wait_for_timeout(700); L = pg.evaluate("fim()"); ps = []
            for a, z in zip(L, L[1:]): a = {x[0]: x[1] for x in a}; ps += [x[1] - a[x[0]] for x in z if x[0] in a and abs(x[1] - a[x[0]]) > .01]
            return L, ps
        # a meio do gesto: cada folha só pinta o seu espaço, e o título fica por cima de tudo o que a folha tem (a luz do texto não muda ao começar a andar)
        def titulo_claro(): return pg.evaluate("(()=>{const r=[...document.querySelectorAll('.fp-ini-slide:not(.is-next)')].at(-1).querySelector('.fp-ini-title').getBoundingClientRect();return {x:Math.max(0,r.left),y:r.top,width:Math.min(r.width,220),height:r.height}})()")
        def luz():
            im = Image.open(io.BytesIO(pg.screenshot(clip=titulo_claro()))).convert("L"); return im.getextrema()[1]
        parado = luz(); arrasta([300 + 10 * k for k in range(13)]); pg.wait_for_timeout(120); andar = luz()
        fora = pg.evaluate("[...document.querySelectorAll('.fp-ini-slide')].filter(e=>getComputedStyle(e).visibility!='hidden'&&getComputedStyle(e).overflowX=='visible'&&[...e.querySelectorAll('img')].some(i=>{const a=i.getBoundingClientRect(),b=e.getBoundingClientRect();return a.left<b.left-1||a.right>b.right+1})).length")
        for k in range(12, -1, -2): t("Move", 300 + 10 * k); pg.wait_for_timeout(16)
        pg.wait_for_timeout(120); t("End"); pg.wait_for_timeout(700)   # volta ao sítio: não troca
        check(f"{prof}: a foto de uma folha não tapa a do lado", fora == 0, fora); check(f"{prof}: o título não escurece ao andar", parado > 200 and abs(parado - andar) < 12, [parado, andar])
        t0, p0 = pg.evaluate(T), pg.evaluate(PONTO)
        L, ps = mede(lambda: (arrasta([300 - 10 * k for k in range(int(W * .32 / 10))]), t("End")))
        t1 = pg.evaluate(T); check(f"{prof}: o destaque segue o dedo e passa ao seguinte", t1.split("|")[1] != t0.split("|")[1] and t1.startswith("1|") and t1.endswith("none") and pg.evaluate(PONTO) == p0 + 1, [t0, t1])
        check(f"{prof}: vai sempre para o mesmo lado e sem saltos", len(ps) > 15 and max(ps) < 1 and abs(ps[0]) <= 21 and min(ps) > -W * .16, [len(ps), max(ps or [9]), min(ps or [9])])
        check(f"{prof}: as duas folhas andam encostadas", all(abs(abs(l[0][1] - l[1][1]) - W) < 1 for l in L if len(l) == 2 and l[0][1] != l[1][1]))
        mede(lambda: (arrasta([60 + 12 * k for k in range(int(W * .3 / 12))]), t("End"))); check(f"{prof}: para o outro lado volta ao anterior", pg.evaluate(T).split("|")[1] == t0.split("|")[1] and pg.evaluate(PONTO) == p0, pg.evaluate(T))
        mede(lambda: (arrasta([300 - 4 * k for k in range(9)]), pg.wait_for_timeout(120), t("End"))); check(f"{prof}: um gesto curto não troca", pg.evaluate(T) == t0, pg.evaluate(T))
        for _ in range(5): arrasta([300 - 20 * k for k in range(8)]); t("End"); pg.wait_for_timeout(60)
        pg.wait_for_timeout(900); n = pg.evaluate(T); check(f"{prof}: deslizes seguidos deixam uma só folha no lugar", n.startswith("1|") and n.endswith("none"), n)
        a = pg.evaluate(T); pg.evaluate(REG, ".fp-ini-slide"); pg.wait_for_timeout(9500); L = pg.evaluate("fim()"); check(f"{prof}: a troca sozinha também desliza", pg.evaluate(T) != a and sum(len(l) == 2 and l[0][1] != l[1][1] for l in L) > 8, [a, pg.evaluate(T)])
        # menu
        pg.locator(".fp-ini-menubtn:visible, .fp-top-menu:visible").first.click(); pg.wait_for_timeout(500); check(f"{prof}: o menu abre", pg.locator(".fp-menu:visible").count() == 1)
        if prof == "phone":
            r = pg.evaluate("(()=>{const r=document.querySelector('.fp-menu:not([hidden])').getBoundingClientRect();return [r.top,r.height]})()")
            pg.evaluate(REG, ".fp-menu:not([hidden])"); t("Start", 200, r[0] + 12); [(t("Move", 200, r[0] + 12 + 4 * k), pg.wait_for_timeout(16)) for k in range(1, 9)]; pg.wait_for_timeout(120); t("End"); pg.wait_for_timeout(500); L = pg.evaluate("fim()"); ys = [l[0][2] for l in L if l]
            check("phone: puxar pouco: o menu volta ao lugar sem saltar", abs(ys[-1] - r[0]) < 1 and max(ys) > r[0] + 20 and max(abs(a - z) for a, z in zip(ys, ys[1:])) < 14, [r, max(ys), max(abs(a - z) for a, z in zip(ys, ys[1:]))])
            pg.evaluate(REG, ".fp-menu:not([hidden])"); t("Start", 200, r[0] + 12); [(t("Move", 200, r[0] + 12 + 12 * k), pg.wait_for_timeout(16)) for k in range(1, 12)]; t("End"); pg.wait_for_timeout(500); L = pg.evaluate("fim()"); ys = [l[0][2] for l in L if l]
            check("phone: puxar para baixo fecha o menu, sempre a descer", pg.locator(".fp-menu:visible").count() == 0 and all(z >= a - .5 for a, z in zip(ys, ys[1:])), [len(ys), ys[-3:]])
            pg.locator(".fp-ini-menubtn:visible").first.click(); pg.wait_for_timeout(500); check("phone: e volta a abrir no lugar", abs(pg.evaluate("document.querySelector('.fp-menu:not([hidden])').getBoundingClientRect().top") - r[0]) < 1)
        pg.evaluate(REG, ".fp-menu:not([hidden])"); pg.keyboard.press("Escape"); pg.wait_for_timeout(400); L = pg.evaluate("fim()"); check(f"{prof}: o menu sai com movimento", pg.locator(".fp-menu:visible").count() == 0 and len({round(l[0][2], 1) for l in L if l}) > 3)
        check(f"{prof}: sem erros", not errs, errs); ctx.close()
    ctx, pg, errs = abre(b, "mac"); a = pg.evaluate(T); pg.evaluate("window.O=[];(function f(){const l=[...document.querySelectorAll('.fp-ini-slide:not(.is-next)')];O.push([l.length,+getComputedStyle(l.at(-1)).opacity]);requestAnimationFrame(f)})()"); pg.wait_for_timeout(9500); O = pg.evaluate("O")
    check("mac: o destaque seguinte aparece por cima, aos poucos", pg.evaluate(T).split("|")[1] != a.split("|")[1] and sum(n == 2 and 0 < o < 1 for n, o in O) > 8 and not errs, [a, pg.evaluate(T), errs]); ctx.close(); b.close()
print("FALHAS:", res.count(False)); raise SystemExit(1 if False in res else 0)
