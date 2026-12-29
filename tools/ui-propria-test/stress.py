"""Forçar a app: deslizes e rolagens muito rápidos, para cima, para baixo e para os lados, a meio de trocas de página, de rotação e de menus. Procura o que fica mal DEPOIS do gesto:
folhas presas a meio, duas folhas, página a saltar sozinha, capas em branco, transbordo, erros, um trailer a tocar que não é o que se vê, elementos que se acumulam.
Uso: BASE=http://localhost:8099 PROF=phone|tablet|tablet-alto|mac|windows ENGINE=chromium|webkit [LENTO=4] python3 stress.py   (o dedo é pelo Chrome DevTools; em WebKit só a roda)"""
import os, random, sys
from playwright.sync_api import sync_playwright
import common, mocks
from common import new_ctx, collect_errors, BASE, PROFILES
ENGINE = os.environ.get("ENGINE", "chromium"); PROF = os.environ.get("PROF", "phone"); SHOTS = os.environ.get("SHOTS", "/tmp/stress"); os.makedirs(SHOTS, exist_ok=True)
AUTH = "localStorage.setItem('fp.auth2', JSON.stringify({key:'fake-auth-key',email:'tester@example.com'}));localStorage.setItem('fp.auth', JSON.stringify({key:'fake-auth-key',email:'tester@example.com'}))"
PROFILES["tablet"] = dict(PROFILES["phone"], viewport={"width": 1280, "height": 800}, device_scale_factor=1.5); PROFILES["tablet-alto"] = dict(PROFILES["phone"], viewport={"width": 800, "height": 1280}, device_scale_factor=1.5)
for _p in PROFILES.values(): _p["device_scale_factor"] = 1
PROFILES["windows"] = dict(PROFILES["mac"], user_agent=PROFILES["mac"]["user_agent"] + " GabiFlixWin/1.0")
DEDO = PROF in ("phone", "tablet", "tablet-alto"); res = []
def check(n, ok, info=""): res.append((n, bool(ok))); print("OK   " if ok else "FALHA", PROF, ENGINE, n, "" if ok else str(info)[:420], flush=True)
YT = "window.YT={Player:function(f,o){var s=this,id=(f.src.match(/embed\\/([^?]+)/)||[])[1];window.__yt={id:id,n:(window.__yt?window.__yt.n:0)+1};this.loadVideoById=function(i){window.__yt.id=i;setTimeout(function(){o.events.onStateChange({data:1})},30)};this.cueVideoById=this.loadVideoById;this.playVideo=function(){setTimeout(function(){o.events.onStateChange({data:1})},10)};this.pauseVideo=function(){};this.mute=this.unMute=this.seekTo=this.destroy=function(){};this.isMuted=function(){return true};setTimeout(function(){o.events.onReady()},30)}};window.onYouTubeIframeAPIReady&&window.onYouTubeIframeAPIReady()"
FIM = """()=>{const W=document.documentElement.clientWidth,v=(e)=>{const r=e.getBoundingClientRect();return r.width>1&&r.height>1&&r.bottom>0&&r.top<innerHeight&&r.right>0&&r.left<W},o={};
 o.lado=Math.max(document.documentElement.scrollWidth,document.body.scrollWidth)-W; o.sx=scrollX;
 const ini=[...document.querySelectorAll('.fp-ini-slide:not(.is-next)')];o.folhas=ini.length;o.presa=[...ini,...document.querySelectorAll('.fp-hero .fp-hero-bg,.fp-hero .fp-hero-inner')].filter(e=>Math.abs(e.getBoundingClientRect().left-(e.closest('.fp-ini-stage,.fp-hero').getBoundingClientRect().left))>1).length;
 o.soltas=[...document.querySelectorAll('.fp-ini-slide.is-lado')].filter(v).length;
 const h=document.querySelector('.fp-hero');o.fotos=h?h.querySelectorAll('.fp-hero-bg').length:0;o.nomes=h?h.querySelectorAll('.fp-hero-inner').length:0;
 o.vazias=[...document.querySelectorAll('.fp-poster,.fp-dm-card,.fp-trl-row.is-cur .fp-trl-video')].filter(v).filter(p=>{const i=p.querySelector('img');return !i?!p.textContent.trim():!(i.complete&&i.naturalWidth)||+getComputedStyle(i).opacity<.9||+getComputedStyle(p).opacity<.9}).length;
 o.capas=[...document.querySelectorAll('.fp-poster')].filter(v).length;o.nos=document.querySelectorAll('*').length;o.menus=document.querySelectorAll('.fp-menu:not([hidden])').length;return o}"""
SALTO = """()=>{window.__cls=0;window.__lento=[];try{new PerformanceObserver(l=>l.getEntries().forEach(e=>{if(!e.hadRecentInput)window.__cls+=e.value})).observe({type:'layout-shift',buffered:true})}catch(e){}
 try{new PerformanceObserver(l=>l.getEntries().forEach(e=>window.__lento.push(Math.round(e.duration)))).observe({type:'longtask',buffered:true})}catch(e){}}"""
def pagina(b, hs, st=None):
    ctx, st = new_ctx(b, PROF, st=st); ctx.add_init_script(AUTH); ctx.add_init_script("(" + SALTO + ")()")
    ctx.route("https://www.youtube.com/iframe_api", lambda r: r.fulfill(status=200, content_type="application/javascript", body=YT)); ctx.route("https://www.youtube-nocookie.com/**", lambda r: r.fulfill(status=200, content_type="text/html", body="<body style='background:#123'>"))
    ctx.route("https://i.ytimg.com/**", lambda r: r.fulfill(status=200, content_type="image/jpeg", body=mocks.image_bytes(r.request.url)))
    def ficha(r):   # todas as fichas com um trailer
        import json, re
        m = re.match(r".*/meta/(\w+)/(tt\d+)\.json", r.request.url)
        if not m: return r.fallback()
        d = mocks.meta(m[1], "tt0816692" if m[1] == "movie" else "tt0944947"); d.update(id=m[2], imdb_id=m[2]); d["trailerStreams"] = [{"title": "T", "ytId": "yt_" + m[2]}]
        r.fulfill(status=200, headers=mocks.CORS, content_type="application/json", body=json.dumps({"meta": d}))
    ctx.route(mocks.CINEMETA + "/**", ficha)
    pg = ctx.new_page(); errs = []; collect_errors(pg, errs); pg.goto(BASE + "/ui/index.html" + hs); pg.wait_for_selector("#view > *", timeout=20000); pg.wait_for_timeout(2200)
    c = ctx.new_cdp_session(pg) if ENGINE == "chromium" else None; W, H = pg.viewport_size["width"], pg.viewport_size["height"]
    if c and os.environ.get("LENTO"): c.send("Emulation.setCPUThrottlingRate", {"rate": float(os.environ["LENTO"])})   # LENTO=4: processador de tablet
    def dedo(x0, y0, x1, y1, passos=5, espera=4, larga=True):
        t = lambda k, *p: c.send("Input.dispatchTouchEvent", dict(type="touch" + k, touchPoints=[dict(x=x, y=y) for x, y in p]))
        t("Start", (x0, y0))
        for k in range(1, passos + 1): t("Move", (x0 + (x1 - x0) * k / passos, y0 + (y1 - y0) * k / passos)); pg.wait_for_timeout(espera)
        t("End" if larga else "Cancel")
    pg.W, pg.H, pg.dedo, pg.errs = W, H, dedo, errs; return ctx, pg
def vertical(pg, n=14, sobe=False):
    for k in range(n):
        if DEDO and pg.H: (pg.dedo(pg.W * .5, pg.H * .25, pg.W * .5, pg.H * .9) if sobe else pg.dedo(pg.W * .5, pg.H * .9, pg.W * .5, pg.H * .2))
        else: pg.mouse.move(pg.W * .5, pg.H * .6); pg.mouse.wheel(0, -2400 if sobe else 2400)
        pg.wait_for_timeout(35)
def ve(pg, nome, limite_nos=None):
    pg.wait_for_timeout(1500); f = pg.evaluate(FIM)
    if f["presa"] or f["soltas"] or f["folhas"] > 1 or f["fotos"] > 1: pg.wait_for_timeout(900); f = pg.evaluate(FIM)   # o destaque também roda sozinho de 8 em 8 s: só conta se continuar assim
    y = pg.evaluate("scrollY"); pg.wait_for_timeout(300); y2 = pg.evaluate("scrollY")
    for _ in range(8):   # o embalo de um deslize forte pode durar uns 3 s
        if y == y2: break
        y = y2; pg.wait_for_timeout(300); y2 = pg.evaluate("scrollY")
    mal = [k for k, m in (("transborda para o lado", f["lado"] > 1 or f["sx"]), ("folha presa a meio", f["presa"]), ("mais de uma folha", f["folhas"] > 1 or f["fotos"] > 1 or f["nomes"] > 1), ("folha do lado à vista", f["soltas"]), ("capas em branco", f["vazias"]), ("a página mexe-se sozinha", abs(y - y2) > 1), ("erros", pg.errs)) if m]
    if mal: pg.screenshot(path=f"{SHOTS}/{PROF}-{ENGINE}-{nome.replace(' ', '_').replace('/', '-')}.png")
    check(nome, not mal, [mal, f, y, y2, pg.errs[:3]]); return f
PAGS = [("início", "#/"), ("netflix", "#/servico/netflix"), ("hbo", "#/servico/hbo"), ("disney", "#/servico/disney"), ("ficha", "#/detail/movie/tt0816692"), ("série", "#/detail/series/tt0944947"), ("pesquisa", "#/search?search=a"), ("mais tarde", "#/library"), ("definições", "#/settings"), ("addons", "#/addons")]
PARTE = os.environ.get("PARTE", "")   # páginas | destaques | resto: para correr aos bocados ao mesmo tempo
def main():
    global PAGS
    faz = lambda x: PARTE in ("", x); todas = PAGS
    if PARTE.startswith("paginas"): PAGS = PAGS[int(PARTE[7:] or 0)::2]
    with sync_playwright() as p:
        b = getattr(p, ENGINE).launch()
        for nome, hs in (PAGS if PARTE == "" or PARTE.startswith("paginas") else []):   # 1. rolar depressa até ao fundo, voltar ao topo, e trocar de sentido a meio
            ctx, pg = pagina(b, hs); vertical(pg); ve(pg, nome + ": rolar depressa para baixo"); vertical(pg, 16, True); ve(pg, nome + ": voltar depressa ao topo")
            y0 = pg.evaluate("scrollY"); [(vertical(pg, 2), vertical(pg, 1, True)) for _ in range(4)]; ve(pg, nome + ": trocar de sentido a meio")
            r = pg.evaluate("[+window.__cls.toFixed(3), Math.max(0,...window.__lento)]"); check(nome + ": nada salta de sítio ao rolar", r[0] < .1, r); print("     maior pausa (ms):", r[1]); ctx.close()
        alvo = {"início": ("#/", ".fp-ini-hero"), "netflix": ("#/servico/netflix", ".fp-hero"), "hbo": ("#/servico/hbo", ".fp-hero")}
        if DEDO and ENGINE == "chromium" and faz("destaques"):
            rnd = random.Random(7)
            for nome, (hs, sel) in alvo.items():   # 2. destaques: dezenas de deslizes seguidos, ao calhas, em diagonal, cancelados, com dois dedos
                ctx, pg = pagina(b, hs); n0 = pg.evaluate("document.querySelectorAll('*').length"); y = 300
                for k in range(30): s = 1 if k % 7 < 5 else -1; pg.dedo(pg.W * (.85 if s > 0 else .15), y, pg.W * (.15 if s > 0 else .85), y, rnd.choice([2, 4, 6]), rnd.choice([0, 6, 12])); pg.wait_for_timeout(rnd.choice([0, 15, 60, 140]))
                f = ve(pg, nome + ": 30 deslizes seguidos no destaque"); check(nome + ": os elementos não se acumulam", f["nos"] < n0 * 1.25 + 60, [n0, f["nos"]])
                for k in range(16): x = rnd.uniform(.1, .9) * pg.W; pg.dedo(x, rnd.uniform(200, 380), rnd.uniform(.1, .9) * pg.W, rnd.uniform(120, 460), 4, 5, rnd.random() > .3); pg.wait_for_timeout(rnd.choice([0, 30]))
                pg.evaluate("scrollTo(0,0)"); ve(pg, nome + ": gestos ao calhas, em diagonal e interrompidos")
                c = pg.context.new_cdp_session(pg); t = lambda k, *q: c.send("Input.dispatchTouchEvent", dict(type="touch" + k, touchPoints=[dict(x=a, y=z, id=i) for i, (a, z) in enumerate(q)]))
                for _ in range(4): t("Start", (300, y)); t("Move", (240, y)); t("Start", (200, y), (350, y + 60)); t("Move", (150, y), (300, y + 60)); t("End"); pg.wait_for_timeout(40)
                pg.evaluate("scrollTo(0,0)"); ve(pg, nome + ": dois dedos a meio do deslize")
                pg.dedo(pg.W * .8, y, pg.W * .3, y, 4, 5); pg.wait_for_timeout(50); pg.set_viewport_size({"width": pg.H, "height": pg.W}); pg.wait_for_timeout(500); ve(pg, nome + ": rodar a meio do deslize")
                pg.set_viewport_size({"width": pg.W, "height": pg.H}); pg.wait_for_timeout(500); ve(pg, nome + ": rodar de volta"); ctx.close()
        for nome, hs in (("início", "#/"), ("netflix", "#/servico/netflix"), ("ficha", "#/detail/movie/tt0816692")) if faz("resto") else ():   # 3. filas para o lado: ao fim e de volta
            ctx, pg = pagina(b, hs)
            r = pg.evaluate("""()=>{const t=[...document.querySelectorAll('.fp-row-track,.fp-ini-svcs,.fp-ini-now-list,.fp-dm-row,.fp-dp-row')].filter(e=>e.scrollWidth>e.clientWidth+40&&e.getBoundingClientRect().width>0).slice(0,3);t.forEach((e,i)=>e.setAttribute('data-stress',i));return t.length}""")
            for i in range(r):
                l = pg.locator(f"[data-stress='{i}']"); l.scroll_into_view_if_needed(); pg.wait_for_timeout(200); q = l.bounding_box(); yy = q["y"] + q["height"] / 2; vy = pg.evaluate("scrollY")
                for k in range(14):
                    d = 1 if k < 9 else -1
                    if DEDO and ENGINE == "chromium": pg.dedo(pg.W * (.9 if d > 0 else .1), yy, pg.W * (.1 if d > 0 else .9), yy, 4, 4)
                    else: pg.mouse.move(pg.W / 2, yy); pg.mouse.wheel(1500 * d, 0)
                    pg.wait_for_timeout(25)
                ve(pg, f"{nome}: fila {i + 1} para o lado, depressa"); check(f"{nome}: fila {i + 1}: a página não rolou com ela", abs(pg.evaluate("scrollY") - vy) < 3, [vy, pg.evaluate("scrollY")])
            ctx.close()
        if not faz("resto"): b.close(); return fecha()
        ctx, pg = pagina(b, "#/")   # 4. trocar de página a meio de um deslize, e voltar
        for k in range(24):
            if DEDO and ENGINE == "chromium": pg.dedo(pg.W * .8, 300, pg.W * .3, 300, 3, 3) if k % 2 else pg.dedo(pg.W * .5, pg.H * .8, pg.W * .5, pg.H * .3, 3, 3)
            else: pg.mouse.wheel(0, 1800)
            pg.evaluate("h=>{location.hash=h}", todas[k % 7][1]); pg.wait_for_timeout([0, 40, 160, 400][k % 4])
            if k % 5 == 4: pg.evaluate("history.back()")
        pg.evaluate("location.hash='#/servico/netflix'"); pg.wait_for_timeout(1500); ve(pg, "trocar de página a meio dos deslizes"); pg.evaluate("location.hash='#/'"); pg.wait_for_timeout(1200); ve(pg, "voltar ao início depois disso"); ctx.close()
        ctx, pg = pagina(b, "#/trailers"); pg.wait_for_timeout(1500)   # 5. trailers: muitos seguidos
        for k in range(22):
            if DEDO and ENGINE == "chromium": pg.dedo(pg.W * .5, pg.H * (.85 if k % 6 < 4 else .3), pg.W * .5, pg.H * (.1 if k % 6 < 4 else .95), 4, 4); pg.wait_for_timeout([20, 90, 300][k % 3])
            elif DEDO: pg.evaluate("document.querySelector('.fp-trl-feed').scrollBy(0,innerHeight)"); pg.wait_for_timeout(60)
            else: pg.keyboard.press("ArrowDown"); pg.wait_for_timeout([10, 60, 200][k % 3])
        f = ve(pg, "trailers: muitos seguidos")
        r = pg.evaluate("()=>{const f=document.querySelector('.fp-trl-feed'),c=document.querySelector('.fp-trl-row.is-cur'),p=document.querySelector('.fp-trl-player').getBoundingClientRect(),v=(c||document).querySelector('.fp-trl-video').getBoundingClientRect();return {i:document.querySelectorAll('iframe').length,id:window.__yt&&window.__yt.id,cur:c&&c.dataset.title,enc:!f||Math.abs(c.getBoundingClientRect().top)<2,sit:Math.abs(p.top-v.top)<2&&Math.abs(p.width-v.width)<2}}")
        check("trailers: toca o que se vê, no sítio certo", r["i"] == 1 and r["enc"] and r["sit"] and (not r["cur"] or (r["id"] or "").endswith(r["cur"])), r); ctx.close(); b.close()
    fecha()
def fecha():
    mal = [n for n, ok in res if not ok]; print("FALHAS:", len(mal), mal); sys.exit(1 if mal else 0)
if __name__ == "__main__": main()
