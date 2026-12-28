"""As capas e fotos do JustWatch pedem-se em WebP/AVIF (muito mais leves); se esse formato falhar, vem o JPEG de sempre e nada fica em branco. O endereço guardado não muda.
Uso: ENGINE=chromium|webkit BASE=http://localhost:8099 python3 imagens_leves.py"""
import collections, os, sys
from playwright.sync_api import sync_playwright
from common import new_ctx, collect_errors, BASE
ENGINE = os.environ.get("ENGINE", "chromium"); EXE = os.environ.get("CHROME_EXE", ""); bad = []
def check(n, ok, info=""):
    print("OK   " if ok else "FALHA", n, str(info)[:300], flush=True)
    if not ok: bad.append(n)
AUTH = "localStorage.setItem('fp.auth2', JSON.stringify({key:'fake-auth-key',email:'tester@example.com'}));localStorage.setItem('fp.auth', JSON.stringify({key:'fake-auth-key',email:'tester@example.com'}))"
with sync_playwright() as p:
    b = getattr(p, ENGINE).launch(**(dict(executable_path=EXE, args=["--no-sandbox"]) if EXE else {}))
    for falha in (False, True):
        ctx, st = new_ctx(b, "phone"); ctx.add_init_script(AUTH); n = collections.Counter()
        def h(r):
            u = r.request.url; k = "leve" if u.endswith((".avif", ".webp")) else "jpg"; n[("capa " if "/poster/" in u else "foto ") + k] += 1
            return r.abort() if falha and k == "leve" else r.fallback()
        ctx.route("**/images.justwatch.com/**", h); pg = ctx.new_page(); errs = []; collect_errors(pg, errs)
        pg.goto(BASE + "/ui/index.html#/servico/disney"); pg.wait_for_selector(".fp-row-track .fp-poster.img-ready", timeout=25000); pg.wait_for_timeout(3000); t = "sem o formato leve" if falha else "normal"
        check(f"{t}: pede sempre primeiro a versão leve", n["capa leve"] > 5 and (n["capa jpg"] == 0 if not falha else n["capa jpg"] > 5), dict(n))
        v = pg.evaluate("[document.querySelectorAll('.fp-poster.img-ready').length, document.querySelectorAll('.fp-poster.no-img').length, !!document.querySelector('.fp-hero-bg.is-ready')]"); check(f"{t}: as capas e o destaque aparecem", v[0] > 5 and v[1] == 0 and v[2], v)
        if not falha: check("no telemóvel os cartazes pedem-se em 592 e os endereços dos outros sítios não mudam", pg.evaluate("[FP.leve('https://images.justwatch.com/poster/1/s332/img').slice(0,46), FP.leve('https://images.metahub.space/poster/medium/tt1/img'), FP.leve(''), FP.leve(null)]") == ["https://images.justwatch.com/poster/1/s592/img", "https://images.metahub.space/poster/medium/tt1/img", "", None])
        ctx.close()
    # telemóvel: primeiro o de 332 (rápido), e os que estão à vista acabam em 592; computador fica com os 332
    for modo, quer in (("phone", "/s592/"), ("mac", "/s332/")):
        ctx, st = new_ctx(b, modo); ctx.add_init_script(AUTH); pg = ctx.new_page(); ped = []; pg.on("request", lambda r: ped.append(r.url)); pg.goto(BASE + "/ui/index.html#/servico/disney"); pg.wait_for_selector(".fp-row-track .fp-poster.img-ready", timeout=25000)
        if modo == "phone":
            pg.evaluate("document.querySelector('.fp-row-track .fp-poster').scrollIntoView({block: 'center'})")
            pg.wait_for_function("(() => { const l = [...document.querySelectorAll('.fp-row-track .fp-poster img')].filter(i => { const r = i.getBoundingClientRect(); return r.left < innerWidth && r.right > 0 && r.top < innerHeight && r.bottom > 0; }); return l.length > 3 && l.every(i => /s592/.test(i.src)); })()", timeout=20000)
            ps = [u for u in ped if "/poster/" in u]; check("phone: cada capa aparece primeiro com o de 332", len(ps) > 5 and "/s332/" in ps[0] and all(u.replace("/s592/", "/s332/") in ps[:ps.index(u)] for u in ps if "/s592/" in u), ps[:3])
            check("phone: fora do ecrã fica o de 332", sum("/s592/" in u for u in ps) < sum("/s332/" in u for u in ps), len(ps))
        v = pg.evaluate("[...document.querySelectorAll('.fp-row-track .fp-poster img')].filter(i => { const r = i.getBoundingClientRect(); return /justwatch/.test(i.src) && r.left < innerWidth && r.right > 0 && r.top < innerHeight && r.bottom > 0; }).slice(0, 12).map(i => [i.src, Math.round(i.getBoundingClientRect().width * devicePixelRatio)])")
        check(f"{modo}: os cartazes das filas vêm no tamanho certo", len(v) > 1 and all(quer in x[0] and x[1] <= int(quer[2:5]) for x in v), v[:3]); ctx.close()
    b.close()
print("FALHAS:", len(bad)); sys.exit(1 if bad else 0)
