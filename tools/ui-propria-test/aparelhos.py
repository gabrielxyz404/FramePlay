#!/usr/bin/env python3
"""Fluidez da interface em cada aparelho (telemóvel, tablet, Windows, computador): o que a página gasta parada, a rolar e a trocar de separador, e quanto pesa cada efeito visual.
Sem placa gráfica o desenho é feito pelo processador: por isso o custo de um efeito vê-se no processador de todo o navegador (s de processador por s de relógio), comparando com e sem ele. Não diz quantos quadros dá um aparelho verdadeiro.
Uso: BASE=http://localhost:8099 PERFIS=phone,tablet,windows RONDAS=3 [EFEITOS=1] [CANAL=msedge] OUT=/tmp/ap python3 aparelhos.py   (dados inventados, mocks.py)"""
import io, json, os, statistics as S, time
import psutil
from PIL import Image
from playwright.sync_api import sync_playwright
import common, mocks
import fluidez as F
from common import PROFILES, new_ctx, collect_errors, BASE, UA_AND, UA_MAC
def _jpg(w, h):
    im = Image.blend(Image.effect_noise((w, h), 40).convert('RGB'), Image.linear_gradient('L').resize((w, h)).convert('RGB'), .6); b = io.BytesIO(); im.save(b, 'JPEG', quality=72); return b.getvalue()
_P, _B = _jpg(332, 498), _jpg(1920, 1080); mocks.image_bytes = lambda u: _P if 'poster' in u else _B   # tamanhos verdadeiros: capas de 332, fundos w1920
PROFILES['tablet'] = dict(viewport={'width': 1280, 'height': 800}, user_agent=UA_AND.replace('Pixel 8', 'SM-X210').replace(' Mobile', ''), device_scale_factor=1.5, is_mobile=True, has_touch=True)   # Galaxy Tab A9+: 1920x1200
PROFILES['windows'] = dict(viewport={'width': 1536, 'height': 816}, user_agent=UA_MAC + ' GabiFlixWin/1.0', device_scale_factor=1.25)
OUT = os.environ.get('OUT', '/tmp/aparelhos'); os.makedirs(OUT, exist_ok=True); RONDAS = int(os.environ.get('RONDAS', '3')); PERFIS = os.environ.get('PERFIS', 'phone,tablet,windows').split(',')
# com o processador abrandado o próprio abrandamento gasta processador: os efeitos medem-se sem ele
LENTO = {'phone': 4, 'tablet': 4, 'windows': 1, 'mac': 1} if os.environ.get('EFEITOS', '1') != '1' else {'phone': 1, 'tablet': 1, 'windows': 1, 'mac': 1}
T = '*,*::before,*::after'
EFEITOS = {'tudo': '', 'sem vidro': T + '{backdrop-filter:none!important;-webkit-backdrop-filter:none!important}', 'sem sombras': T + '{box-shadow:none!important;text-shadow:none!important;filter:none!important}',
           'sem máscaras': T + '{mask-image:none!important;-webkit-mask-image:none!important}', 'sem animações': T + '{animation:none!important;transition:none!important}'}
ECRAS = {'Início': '#/', 'Netflix': '#/servico/netflix', 'Ficha': '#/detail/series/tt0944947', 'Pesquisa': '#/search?search=inter', 'Mais Tarde': '#/library'}
def cpu(raiz):
    t = 0
    for q in [raiz] + raiz.children(recursive=True):
        try: c = q.cpu_times(); t += c.user + c.system
        except psutil.Error: pass
    return t
def fase(pg, cdp, raiz, fn):
    pg.evaluate('window.__fr=[];window.__rec=true'); m0 = F.metrics(cdp); t0 = pg.evaluate('performance.now()'); c0, w0 = cpu(raiz), time.time(); fn(); dt = time.time() - w0; c = cpu(raiz) - c0
    pg.evaluate('window.__rec=false'); r = F.frames(pg); lt = F.lt_since(pg, t0); m = F.mdiff(m0, F.metrics(cdp))
    return {'cpu': round(c / dt, 2), 'p50': r.get('p50_ms', 0), 'p95': r.get('p95_ms', 0), 'max': r.get('max_ms', 0), 'maus_%': r.get('janky_%', 0), 'tarefas_longas': lt['n'], 'pior_tarefa': lt['max_ms'], 'pagina_ms_por_s': round(1000 * m['TaskDuration'] / dt), 'estilos': m['RecalcStyleCount'], 'disposicoes': m['LayoutCount']}
def medir(b, raiz, perfil, css):
    ctx, _ = new_ctx(b, perfil); ctx.add_init_script(F.AUTH); ctx.add_init_script(F.INIT)
    if css: ctx.add_init_script("document.addEventListener('DOMContentLoaded',function(){var s=document.createElement('style');s.textContent=%s;document.head.appendChild(s)})" % json.dumps(css))
    pg = ctx.new_page(); errs = []; collect_errors(pg, errs); cdp = ctx.new_cdp_session(pg); cdp.send('Performance.enable'); vp = pg.viewport_size; toque = perfil in ('phone', 'tablet'); R = {}
    pg.goto(BASE + '/ui/index.html#/'); pg.wait_for_selector('.fp-ini-svc, .fp-nv-svc', state='attached', timeout=40000); pg.wait_for_timeout(3000)
    if LENTO[perfil] > 1: cdp.send('Emulation.setCPUThrottlingRate', {'rate': LENTO[perfil]})
    for nome, rota in ECRAS.items():
        t0 = pg.evaluate("h=>{window.__t0=performance.now();location.hash=h;return __t0}", rota); pg.evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))'); R[f'{nome}|abrir'] = {'ms': round(pg.evaluate('performance.now()-__t0'))}
        pg.wait_for_timeout(3000); lt = F.lt_since(pg, t0); R[f'{nome}|abrir'].update(tarefas_longas=lt['n'], pior_tarefa=lt['max_ms'], soma_tarefas=lt['total_ms'])
        R[f'{nome}|parado'] = fase(pg, cdp, raiz, lambda: pg.wait_for_timeout(5000))
        alto = pg.evaluate('document.documentElement.scrollHeight-innerHeight')
        def rola():
            for s in (1, 1, 1, -1, -1, -1): F.gesture(cdp, vp['width'] // 2, vp['height'] // 2, dy=s * min(600, max(100, alto // 3)), touch=toque)
        if alto > 60: R[f'{nome}|rolar'] = fase(pg, cdp, raiz, rola)
        if nome == 'Netflix':
            pg.evaluate('scrollTo(0,0)'); pg.wait_for_timeout(300)
            v = pg.evaluate("""async()=>{var o=[];for(var k=0;k<4;k++){var b=document.querySelectorAll('.fp-ctab');var t=performance.now();b[k%2?0:1].click();await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));o.push(performance.now()-t);await new Promise(r=>setTimeout(r,900))}return o}""")
            R['Netflix|separador'] = {'ms': round(S.median(v)), 'pior': round(max(v))}
    if not css: pg.evaluate("location.hash='#/'"); pg.wait_for_timeout(1500); pg.screenshot(path=f'{OUT}/{perfil}.png')
    R['erros'] = {'n': len(errs)}; ctx.close(); return R
if __name__ == '__main__':
    efs = EFEITOS if os.environ.get('EFEITOS', '1') == '1' else {'tudo': ''}; res = {}
    with sync_playwright() as p:
        eu = psutil.Process(); b = p.chromium.launch(channel=os.environ.get('CANAL') or None, args=['--enable-precise-memory-info'])
        for ronda in range(RONDAS):
            for perfil in PERFIS:
                for ef in (list(efs) if ronda % 2 == 0 else list(efs)[::-1]):
                    try: r = medir(b, eu, perfil, efs[ef])
                    except Exception as e: print('FALHOU', perfil, ef, str(e)[:200], flush=True); continue
                    for k, d in r.items():
                        for m, x in d.items(): res.setdefault(perfil, {}).setdefault(ef, {}).setdefault(k, {}).setdefault(m, []).append(x)
                    print(ronda, perfil, ef, 'ok', flush=True)
        b.close()
    med = {a: {e: {k: {m: round(S.median(v), 2) for m, v in d.items()} for k, d in x.items()} for e, x in y.items()} for a, y in res.items()}
    json.dump(med, open(f'{OUT}/aparelhos.json', 'w'), indent=1, ensure_ascii=False); L = []
    for a, y in med.items():
        L.append(f'\n## {a}'); L += [f'{k}: ' + ' '.join(f'{m}={v}' for m, v in d.items()) for k, d in y.get('tudo', {}).items()]
        for e in y:
            if e != 'tudo': L.append(f'{e} (processador, antes>depois): ' + ' | '.join(f"{k} {d['cpu']}>{y[e][k]['cpu']}" for k, d in y['tudo'].items() if 'cpu' in d and k in y[e]))
    open(f'{OUT}/aparelhos.md', 'w').write('\n'.join(L)); print('\n'.join(L))
