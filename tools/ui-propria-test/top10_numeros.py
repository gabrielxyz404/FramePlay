"""Números do Top 10 dos serviços: nenhum algarismo cortado, em telemóvel, tablet e Mac. Mede a tinta de cada número (canvas) contra a caixa dele (se cortar) e contra tudo o que corta à volta (fila, secção).
Uso: ENGINE=chromium|webkit OUT=/tmp/top10 BASE=http://localhost:8099 python3 top10_numeros.py   (IMG_MOCK=1 sem internet)"""
import os, sys
from playwright.sync_api import sync_playwright
import mocks
from common import PROFILES, NATIVE_JS, collect_errors
ENGINE = os.environ.get("ENGINE", "chromium"); EXE = os.environ.get("CHROME_EXE", ""); OUT = os.environ.get("OUT", "/tmp/top10"); os.makedirs(OUT, exist_ok=True); BASE = os.environ.get("BASE", "http://localhost:8099")
AUTH = "localStorage.setItem('fp.auth2', JSON.stringify({key:'fake-auth-key',email:'tester@example.com'}));localStorage.setItem('fp.auth', JSON.stringify({key:'fake-auth-key',email:'tester@example.com'}));"
bad = []
def check(n, ok, info=""):
    print("OK   " if ok else "FALHA", n, str(info)[:300], flush=True)
    if not ok: bad.append(n)
M = """() => { const g = document.createElement('canvas').getContext('2d'), out = []; let n = 0;
  for (const e of document.querySelectorAll('.fp-top10-num')) { n++;
    const s = getComputedStyle(e), r = document.createRange(); r.selectNodeContents(e); const t = r.getBoundingClientRect(); g.font = `${s.fontWeight} ${s.fontSize} ${s.fontFamily}`; g.letterSpacing = s.letterSpacing;
    const m = g.measureText(e.textContent), base = t.top + (t.height - (m.fontBoundingBoxAscent + m.fontBoundingBoxDescent)) / 2 + m.fontBoundingBoxAscent;
    const k = { l: t.left - m.actualBoundingBoxLeft, r: t.left + m.actualBoundingBoxRight, t: base - m.actualBoundingBoxAscent, b: base + m.actualBoundingBoxDescent };
    let h = true;   // depois da fila que rola, estar para lá da ponta é normal
    for (let p = e; p && p !== document.body; p = p.parentElement) { const c = getComputedStyle(p), q = p.getBoundingClientRect(), x = c.overflowX !== 'visible', y = c.overflowY !== 'visible', rola = p.scrollWidth > p.clientWidth + 1 && p !== e;
      if (rola && x) h = false;
      if ((x && h && (k.l < q.left - .6 || k.r > q.right + .6)) || (y && (k.t < q.top - .6 || k.b > q.bottom + .6))) { out.push([e.textContent, p.className, [k.l - q.left, q.right - k.r, k.t - q.top, q.bottom - k.b].map(v => Math.round(v * 10) / 10)]); break; } }
  } return { n, out } }"""
with sync_playwright() as p:
    b = getattr(p, ENGINE).launch(**(dict(executable_path=EXE, args=["--no-sandbox"]) if EXE else {}))
    for nome, prof, vp in (("tel", "phone", None), ("tel-estreito", "phone", (320, 640)), ("tablet", "phone", (1280, 800)), ("mac", "mac", None)):
        errs = []; kw = dict(PROFILES[prof]); kw.update(locale="pt-PT", service_workers="block", device_scale_factor=2)
        if vp: kw["viewport"] = {"width": vp[0], "height": vp[1]}
        c = b.new_context(**kw); c.add_init_script(NATIVE_JS); mocks.install(c, mocks.State()); c.add_init_script(AUTH)
        if not os.environ.get("IMG_MOCK"):
            for h in ("images.metahub.space", "images.justwatch.com", "image.tmdb.org"): c.route(f"https://{h}/**", lambda r: r.continue_())
        pg = c.new_page(); collect_errors(pg, errs)
        for s in ("netflix", "hbo", "appletv", "disney"):
            pg.goto(f"{BASE}/ui/index.html#/servico/{s}"); pg.reload(); pg.wait_for_selector(".fp-top10-num", timeout=25000); pg.evaluate("document.fonts.ready.then(()=>1)"); pg.locator(".fp-row-top10").first.scroll_into_view_if_needed(); pg.wait_for_timeout(400)
            r = pg.evaluate(M); check(f"{nome} {s}: {r['n']} números inteiros", r["n"] >= 10 and not r["out"], r["out"][:3])
            if s in ("netflix", "disney", "appletv"): pg.locator(".fp-row-top10").first.screenshot(path=f"{OUT}/{nome}-{s}.png")
        if prof == "mac":
            pg.locator(".fp-top10-item").first.hover(); pg.wait_for_timeout(300); r = pg.evaluate(M); check(f"{nome}: com o rato por cima continuam inteiros", not r["out"], r["out"][:3])
        else:
            pg.evaluate("(()=>{const t=document.querySelector('.fp-row-top10 .fp-row-track');t.scrollLeft=t.scrollWidth})()"); pg.wait_for_timeout(500); r = pg.evaluate(M); check(f"{nome}: o 10, na ponta da fila, também", not r["out"], r["out"][:3]); pg.locator(".fp-row-top10").first.screenshot(path=f"{OUT}/{nome}-ponta.png")
        check(f"{nome}: sem erros", not errs, errs[:2]); c.close()
    b.close()
print("FALHAS:", len(bad)); sys.exit(1 if bad else 0)
