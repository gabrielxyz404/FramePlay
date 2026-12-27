#!/usr/bin/env python3
"""Fluidez da app do Mac a sério (FramePlay.app, WebKit do sistema): uma versão contra outra, em rondas alternadas.
Parada numa página: quanto trabalha (CPU do desenho e do gráfico). A rolar e a trocar de separador: tempo de cada quadro e até o separador novo se ver.
Uso: medir.py nome=APP=http://127.0.0.1:PORTA …   Escreve fluidez-mac.txt. Num computador de testes, sem placa gráfica: serve para comparar versões, não para dizer quantos quadros dá um Mac de casa."""
import json, os, re, statistics as S, subprocess, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'mac-capa-teste'))
V = [a.split('=', 2) for a in sys.argv[1:]]; R = {}; RONDAS = int(os.environ.get('RONDAS', '3'))
def W(cmd, out=False, t=40):
    for _ in range(60):
        if not os.path.exists('/tmp/gf-web'): break
        time.sleep(0.1)
    try: os.remove('/tmp/gf-web.out')
    except OSError: pass
    open('/tmp/gf-web.tmp', 'w').write(cmd + '\n'); os.rename('/tmp/gf-web.tmp', '/tmp/gf-web')
    if not out: time.sleep(0.8); return ''
    for _ in range(t * 4):
        time.sleep(0.25)
        if os.path.exists('/tmp/gf-web.out'): time.sleep(0.1); return open('/tmp/gf-web.out').read().strip()
    return ''
def J(c): return W('js ' + c.replace('\n', ' '), True)
def espera(js, t=40):   # corre uma função assíncrona e espera pelo resultado
    J("window.__r='';(async()=>{try{window.__r=JSON.stringify(await (%s)())}catch(e){window.__r='erro '+e}})();1" % js); t0 = time.time()
    while time.time() - t0 < t:
        time.sleep(0.6); r = J('window.__r')
        if r: return r
    return 'sem resposta'
def cpu(seg=7):
    o = subprocess.run(['top', '-l', '2', '-s', str(seg), '-stats', 'command,cpu'], capture_output=True, text=True).stdout.split('Processes:')[-1]; d = {}
    for l in o.splitlines():
        m = re.match(r'(.+?)\s+([\d.]+)\s*$', l)
        if m and re.search(r'WebKit|WebConten|FramePlay|WindowServer', m[1]): k = 'grafico' if 'GPU' in m[1] else 'servidor' if 'WindowS' in m[1] else 'pagina' if 'Web' in m[1] else 'app'; d[k] = d.get(k, 0) + float(m[2])
    return d
ROLA = """async()=>{var t=[],u=performance.now(),y=scrollY,f=performance.now()+4500,d=1;scrollTo(0,0);await new Promise(r=>setTimeout(r,300));u=performance.now();
 while(performance.now()<f){await new Promise(r=>requestAnimationFrame(r));var n=performance.now();t.push(n-u);u=n;if(scrollY+innerHeight>document.documentElement.scrollHeight-60)d=-1;if(scrollY<=0)d=1;scrollBy(0,26*d)}
 t=t.slice(3).sort((a,b)=>a-b);return {n:t.length,p50:t[t.length>>1],p95:t[Math.floor(t.length*.95)],max:t[t.length-1],maus:Math.round(100*t.filter(x=>x>25).length/t.length)}}"""
ABA = """async()=>{var o=[];for(var k=0;k<6;k++){var b=document.querySelectorAll('.fp-ctab');if(b.length<3)return {erro:location.hash+' '+b.length};var t=performance.now();b[k%2?0:1].click();await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));o.push(performance.now()-t);await new Promise(r=>setTimeout(r,900))}
 o.sort((a,b)=>a-b);return {aba:o[3],pior:o[5]}}"""
ABRE = """async()=>{var o=[];for(var k=0;k<4;k++){location.hash='#/';await new Promise(r=>setTimeout(r,1200));var t=performance.now();location.hash='#/servico/'+['netflix','hbo','prime','disney'][k];await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));o.push(performance.now()-t);await new Promise(r=>setTimeout(r,1500))}
 o.sort((a,b)=>a-b);return {abre:o[2],pior:o[3]}}"""
def nota(v, k, x):
    if isinstance(x, (int, float)): R.setdefault(k, {}).setdefault(v, []).append(x)
extra = []
for ronda in range(RONDAS):
    for nome, app, url in (V if ronda % 2 == 0 else V[::-1]):
        subprocess.run(['pkill', '-x', 'FramePlay']); time.sleep(2)
        for f in ('/tmp/gf-web', '/tmp/gf-web.out'):
            if os.path.exists(f): os.remove(f)
        p = subprocess.Popen([app + '/Contents/MacOS/FramePlay', '--gf-test-web', '--gf-test-no-open', '--gf-test-url', url + '/ui/index.html#/', '--gf-test-inject', '/tmp/mock.js'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(12); W('resize 1440 860')
        if ronda == 0: extra.append(f"{nome}: {J('location.hash+String.fromCharCode(32)+innerWidth+String.fromCharCode(32)+devicePixelRatio+String.fromCharCode(32)+document.body.innerText.slice(0,60)')} | {W('ritmo', True, 6)}")
        for rota in ('#/', '#/servico/netflix', '#/servico/disney', '#/detail/series/tt0903747', '#/search?search=matrix'):
            J(f"location.hash='{rota}';1"); time.sleep(6); n = rota.split('/')[-1].split('?')[0] or 'início'
            if ronda == 0: extra.append(f"{nome} {n}: camadas do brilho {J('document.getAnimations().length')} recorte {J('(function(){var e=document.querySelector(String.fromCharCode(46)+(location.hash.indexOf(String.fromCharCode(115,101,97,114))>0?String.fromCharCode(102,112,45,115,45,112,111,115,116,101,114):String.fromCharCode(102,112,45,112,111,115,116,101,114)));if(!e)return 0;var c=getComputedStyle(e);return c.clipPath+c.borderRadius+c.boxShadow+CSS.supports(String.fromCharCode(102,111,110,116),String.fromCharCode(45)+(String.fromCharCode(97,112,112,108,101))+String.fromCharCode(45,115,121,115,116,101,109,45,98,111,100,121))})()')} peças {J('document.querySelectorAll(String.fromCharCode(42)).length')}")
            for k, x in cpu().items(): nota(nome, f'{n}: parada, CPU {k} %', x)
            r = espera(ROLA)
            try: [nota(nome, f'{n}: a rolar, {k}', x) for k, x in json.loads(r).items()]
            except Exception: extra.append(f'{nome} {n} rolar: {r[:120]}')
            if 'servico' in rota:
                r = espera(ABA)
                try: [nota(nome, f'{n}: trocar de separador, {k} ms', x) for k, x in json.loads(r).items()]
                except Exception: extra.append(f'{nome} {n} aba: {r[:120]}')
        r = espera(ABRE)
        try: [nota(nome, f'abrir um serviço, {k} ms', x) for k, x in json.loads(r).items()]
        except Exception: extra.append(f'{nome} abrir: {r[:120]}')
        p.terminate()
L = extra + [k + ': ' + ' | '.join(f'{v[0]} {S.median(d[v[0]]):.1f}' for v in V if v[0] in d) for k, d in R.items()]
open('fluidez-mac.txt', 'w').write('\n'.join(L) + '\n'); print('\n'.join(L))
