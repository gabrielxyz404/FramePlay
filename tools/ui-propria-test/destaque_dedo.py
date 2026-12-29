"""O destaque dos serviços segue o dedo sem solavancos (telemóvel): arranca de onde está, larga à velocidade do dedo, e apanhado a meio do movimento continua desse ponto.
No tablet também segue o dedo. No Mac, no Windows e no navegador a troca não mexe a foto nem o texto do sítio.
Uso: ENGINE=chromium BASE=http://localhost:8099 python3 destaque_dedo.py   (os toques vão pelo Chrome DevTools: só Chromium)"""
import json, os, re, time
from playwright.sync_api import sync_playwright
from common import new_ctx, collect_errors, BASE, PROFILES
res = []
def check(n, ok, info=""): res.append(bool(ok)); print("OK   " if ok else "FALHA", n, str(info)[:260], flush=True)
AUTH = "localStorage.setItem('fp.auth2', JSON.stringify({key:'fake-auth-key',email:'tester@example.com'}));localStorage.setItem('fp.auth', JSON.stringify({key:'fake-auth-key',email:'tester@example.com'}))"
M = [{"id": f"tt00010{i:02}", "type": "movie", "name": f"Filme {i}", "poster": f"https://images.justwatch.com/poster/{i}/s332/img", "releaseInfo": "2020", "background": f"https://image.tmdb.org/t/p/original/boa{i}.jpg", "hd": f"https://image.tmdb.org/t/p/original/boa{i}.jpg"} for i in range(5)]
FILAS = {"destaque": M[0], "filas": [{"id": "top10-movie", "title": "Top 10 filmes hoje", "top10": True, "metas": M}]}
SVG = '<svg xmlns="http://www.w3.org/2000/svg" width="1920" height="1080"><rect width="1920" height="1080" fill="#456"/></svg>'
# em cada quadro: a posição de cada foto e de cada nome (por elemento)
REG = """()=>{window.L=[];let on=1,n=0;const id=new WeakMap(),h=document.querySelector('.fp-hero');window.fim=()=>{on=0;return L};
const f=()=>{if(!on)return;L.push([performance.now(),[...h.querySelectorAll('.fp-hero-bg,.fp-hero-inner')].map(e=>{if(!id.has(e))id.set(e,++n);const r=e.getBoundingClientRect();return [id.get(e),e.tagName=='IMG'?'I':'T',r.left,r.top]})]);requestAnimationFrame(f)};requestAnimationFrame(f)}"""
ATUAL = "()=>{const l=[...document.querySelectorAll('.fp-hero .fp-hero-title')].filter(e=>Math.abs(e.closest('.fp-hero-inner').getBoundingClientRect().left)<2);return l.length&&l[0].textContent}"
PROFILES["phone"] = dict(PROFILES["phone"], device_scale_factor=3); PROFILES["tablet"] = dict(PROFILES["phone"], viewport={"width": 1280, "height": 800}, device_scale_factor=2)
PROFILES["windows"] = dict(PROFILES["mac"], user_agent=PROFILES["mac"]["user_agent"].replace("GabiFlixApp/mac", "GabiFlixApp/win"))
def abre(b, prof):
    ctx, st = new_ctx(b, prof); ctx.add_init_script(AUTH); ctx.route("**/data/netflix-filas.json*", lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(FILAS)))
    ctx.route("**/boa*", lambda r: r.fulfill(status=200, content_type="image/svg+xml", body=SVG)); pg = ctx.new_page(); errs = []; collect_errors(pg, errs)
    pg.goto(BASE + "/ui/index.html#/servico/netflix"); pg.wait_for_selector(".fp-hero-bg.is-ready", timeout=30000); pg.wait_for_timeout(1500); return ctx, pg, errs
with sync_playwright() as p:
    b = p.chromium.launch(); ctx, pg, errs = abre(b, "phone"); c = ctx.new_cdp_session(pg)
    def t(tipo, x=None, y=300): c.send("Input.dispatchTouchEvent", dict(type="touch" + tipo, touchPoints=[] if x is None else [dict(x=x, y=y)]))
    def arrasta(xs, y=300):
        t("Start", xs[0], y)
        for x in xs[1:]: t("Move", x, y); pg.wait_for_timeout(16)
    def mede(gesto):
        pg.evaluate(REG); gesto(); pg.wait_for_timeout(600); L = pg.evaluate("fim()"); passos = []; junto = True
        for (t0, a), (t1, z) in zip(L, L[1:]):
            a = {x[0]: x[2] for x in a}; passos += [(t1 - t0, x[2] - a[x[0]]) for x in z if x[0] in a and x[1] == "I" and abs(x[2] - a[x[0]]) > 0.01]
        for _, z in L: junto = junto and len({round(x[2], 1) for x in z if x[1] == "I"} ^ {round(x[2], 1) for x in z if x[1] == "T"}) == 0
        return L, passos, junto
    # 1. arranque: o primeiro passo é do tamanho do que o dedo andou desde aí, não de tudo o que andou desde que pousou
    L, ps, junto = mede(lambda: (arrasta([340] + [340 - 16 - 4 * k for k in range(8)]), pg.wait_for_timeout(120), t("End")))
    check("arranca sem salto", ps and abs(ps[0][1]) <= 9, ps[:2]); check("a foto e o nome andam sempre juntos", junto)
    check("um gesto curto volta ao mesmo título", pg.evaluate(ATUAL) == "Filme 0", pg.evaluate(ATUAL))
    # 2. largar: 10 pontos por 16 ms; a folha não dispara
    L, ps, junto = mede(lambda: (arrasta([340 - 10 * k for k in range(15)]), t("End")))
    vm = max(sum(abs(d) for _, d in ps[k:k + 3]) / sum(dt for dt, _ in ps[k:k + 3]) for k in range(len(ps) - 3)); check("ao largar não dispara", vm < 2, round(vm, 2))   # em três quadros seguidos, pontos por ms; check("passa ao título seguinte", pg.evaluate(ATUAL) == "Filme 1", pg.evaluate(ATUAL))
    check("nunca anda para trás", all(d < 0.4 for _, d in ps), [d for _, d in ps if d >= 0.4][:3])
    # 3. apanhada a meio: nenhuma folha salta
    def apanha(): arrasta([340 - 10 * k for k in range(15)]); t("End"); pg.wait_for_timeout(60); arrasta([300 - 6 * k for k in range(12)]); pg.wait_for_timeout(120); t("End")
    L, ps, junto = mede(apanha); check("apanhada a meio do movimento não salta", max(abs(d) for _, d in ps) < 60, round(max(abs(d) for _, d in ps), 1)); check("apanhada a meio: juntos", junto)
    for _ in range(6): arrasta([340 - 20 * k for k in range(8)]); t("End"); pg.wait_for_timeout(70)
    pg.wait_for_timeout(800); n = pg.evaluate("[document.querySelectorAll('.fp-hero .fp-hero-bg').length, document.querySelectorAll('.fp-hero .fp-hero-inner').length, getComputedStyle(document.querySelector('.fp-hero .fp-hero-inner')).transform]")
    check("seis deslizes seguidos: fica uma só folha, no lugar", n[0] == 1 and n[1] == 1 and n[2] in ("none", "matrix(1, 0, 0, 1, 0, 0)"), n)
    y0 = pg.evaluate("scrollY"); a = pg.evaluate(ATUAL); t("Start", 200, 500); [(t("Move", 200, 500 - 20 * k), pg.wait_for_timeout(16)) for k in range(1, 12)]; t("End"); pg.wait_for_timeout(500)
    check("para cima a página rola e o destaque não muda", pg.evaluate("scrollY") > y0 + 50 and pg.evaluate(ATUAL) == a, [y0, pg.evaluate("scrollY")]); check("sem erros", not errs, errs); ctx.close()
    # tablet: igual ao telemóvel (a foto e o nome seguem o dedo, encostados à folha do lado) e a troca sozinha também desliza
    ctx, pg, errs = abre(b, "tablet"); c = ctx.new_cdp_session(pg); W = pg.viewport_size["width"]
    L, ps, junto = mede(lambda: (arrasta([900 - 14 * k for k in range(30)]), t("End")))
    check("tablet: a foto e o nome seguem o dedo, juntos e sem saltos", len(ps) > 15 and junto and abs(ps[0][1]) <= 30 and all(d < 0.4 for _, d in ps), [len(ps), junto, ps[:2]])
    check("tablet: as duas folhas andam encostadas", all(abs(abs(x[0] - x[1]) - W) < 1 for x in ([y[2] for y in z if y[1] == "I" and abs(y[2]) < W] for _, z in L) if len(x) == 2))
    check("tablet: passa ao título seguinte", pg.evaluate(ATUAL) == "Filme 1", pg.evaluate(ATUAL))
    L, ps, junto = mede(lambda: pg.wait_for_timeout(8600)); n = pg.evaluate("[document.querySelectorAll('.fp-hero .fp-hero-bg').length, document.querySelectorAll('.fp-hero .fp-hero-inner').length]")
    check("tablet: a troca sozinha também desliza e fica uma só folha", pg.evaluate(ATUAL) == "Filme 2" and len(ps) > 8 and junto and n == [1, 1] and not errs, [pg.evaluate(ATUAL), len(ps), n, errs]); ctx.close()
    # 4. ecrãs largos: a troca (8 s) não desloca nada
    for prof in ("mac", "windows", "browser"):
        ctx, pg, errs = abre(b, prof); pg.evaluate(REG); antes = pg.evaluate("document.querySelector('.fp-hero-title').textContent"); pg.wait_for_timeout(9000); L = pg.evaluate("fim()")
        pos = {(x[1], round(x[2], 1), round(x[3], 1) if x[1] == "I" else 0) for _, z in L for x in z}; dep = pg.evaluate("document.querySelector('.fp-hero-title').textContent"); dt = [z[0] - a[0] for a, z in zip(L, L[1:])]
        check(f"{prof}: a troca não mexe a foto nem o texto do sítio", antes != dep and len(pos) == 2 and not errs, [antes, dep, sorted(pos), round(max(dt)), errs]); ctx.close()
    b.close()
print("FALHAS:", res.count(False)); raise SystemExit(1 if False in res else 0)
