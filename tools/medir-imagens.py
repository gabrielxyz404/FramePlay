# Compara a main com este ramo, com as imagens verdadeiras e uma rede de telemóvel simulada (Chrome DevTools): quanto demoram o destaque e as capas à vista. Só lê.
import os, sys, time, statistics as st
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, 'tools/ui-propria-test')
from playwright.sync_api import sync_playwright
from common import new_ctx
import re
AUTH = "localStorage.setItem('fp.avif','1');localStorage.setItem('fp.auth2', JSON.stringify({key:'fake-auth-key',email:'tester@example.com'}));localStorage.setItem('fp.auth', JSON.stringify({key:'fake-auth-key',email:'tester@example.com'}))"
VIS = "[...document.querySelectorAll('.fp-row-track .fp-poster')].filter(i => { const r = i.getBoundingClientRect(); return r.left < innerWidth && r.right > 0 && r.top < innerHeight && r.bottom > 0; })"
MBIT = float(os.environ.get('MBIT', '10'))
def corre(a):
    nome, porta, svc = a
    with sync_playwright() as p:
        b = p.chromium.launch(); ctx, _ = new_ctx(b, 'phone'); ctx.add_init_script(AUTH)
        ctx.route(re.compile(r'^https://(images\.justwatch\.com|images\.metahub\.space|image\.tmdb\.org)/'), lambda r: r.continue_())
        pg = ctx.new_page(); c = ctx.new_cdp_session(pg); c.send('Network.enable'); kb = [0]
        c.on('Network.loadingFinished', lambda e: kb.__setitem__(0, kb[0] + e['encodedDataLength'] / 1024))
        c.send('Network.emulateNetworkConditions', dict(offline=False, latency=60, downloadThroughput=MBIT * 125000, uploadThroughput=400000))
        t = time.time(); pg.goto(f'http://localhost:{porta}/ui/index.html#/servico/{svc}', wait_until='commit')
        pg.wait_for_selector('.fp-hero-bg.is-ready', timeout=60000); h = time.time() - t
        # rolagem de quem procura: um ecrã de cada vez; em cada paragem conta-se o tempo até as capas à vista estarem todas
        es = []
        for i in range(6):
            pg.evaluate('scrollBy(0, innerHeight * 0.85)'); t1 = time.time()
            try: pg.wait_for_function(f"(() => {{ const l = {VIS}; return l.length > 2 && l.every(x => x.classList.contains('img-ready') || x.classList.contains('no-img')); }})()", timeout=20000, polling=50)
            except Exception: pass
            es.append(time.time() - t1); pg.wait_for_timeout(300)
        b.close(); return nome, svc, h, es, kb[0]
if __name__ == '__main__':
    J = [(n, p, s) for s in ('globoplay', 'netflix', 'disney', 'prime') for n, p in (('antes', 8098), ('depois', 8099))]
    with ThreadPoolExecutor(2) as x: R = list(x.map(corre, J))
    for r in R: print(f'{r[0]:7}{r[1]:10} destaque {r[2]:.1f}s | capas por ecrã ' + ' '.join(f'{e:.1f}' for e in r[3]) + f' | {r[4]/1024:.1f} MB')
    for n in ('antes', 'depois'):
        q = [r for r in R if r[0] == n]; e = [x for r in q for x in r[3]]
        print(f'TOTAL {n}: {MBIT} Mbit/s destaque mediana {st.median(r[2] for r in q):.1f}s | capas mediana {st.median(e):.2f}s pior {max(e):.1f}s | MB {sum(r[4] for r in q)/1024:.1f}')
