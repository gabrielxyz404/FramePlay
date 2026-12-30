#!/usr/bin/env python3
"""O que torna pesada a página de um serviço no Mac: tira uma coisa de cada vez (CSS ou JS) e mede a rolagem. Uso: isola.py APP URL"""
import json, os, statistics as S, subprocess, sys, time
AQUI = os.path.dirname(os.path.abspath(__file__)); APP, URL = sys.argv[1:3]
src = open(os.path.join(AQUI, 'medir.py')).read().split('extra = []')[0]; sys.argv = ['x']; exec(compile(src.replace('__file__', repr(os.path.join(AQUI, 'medir.py'))), 'medir', 'exec'))
C = '.fp-svcpage .fp-poster'
IMG = C + ',' + C + ' *{overflow:visible!important;clip-path:none!important}' + C + ' img{border-radius:.6rem!important}'
TOTAL = C + '{border-radius:0!important;border:0!important;overflow:visible!important;clip-path:inset(0 round 8px)!important}' + C + ' img{border-radius:0!important}'
VAR = {'agora': '', 'sem borda': C + '{border:0!important}', 'sem borda nem fundo': C + '{border:0!important;background:none!important}', 'tudo do ensaio': TOTAL, 'sem recorte': C + '{clip-path:none!important}', 'sem recorte nem borda': C + '{clip-path:none!important;border:0!important}',
 'recorte so na imagem': C + '{clip-path:none!important;border:0!important}' + C + ' img{clip-path:inset(0 round 8px)}', 'borda por cima': C + '{border:0!important;position:relative}' + C + '::after{content:"";position:absolute;inset:0;border:1px solid rgba(255,255,255,.1)}'}
F_ = C + ':not(:hover):not(:focus-visible)'
if os.environ.get('SO_CANTOS'): VAR = {'agora': '', 'como antes (recorte no cartao)': F_ + '{clip-path:inset(0 round .8rem)!important;background:#1b1b20!important}' + F_ + ' img,' + F_ + '::after{border-radius:0!important;background:none!important;border:1px solid rgba(255,255,255,.1)!important}', 'sem linha': F_ + '::after{display:none!important}'}
for ronda in range(5 if os.environ.get('SO_CANTOS') else 3):
    subprocess.run(['pkill', '-x', 'FramePlay']); time.sleep(2)
    p = subprocess.Popen([APP + '/Contents/MacOS/FramePlay', '--gf-test-web', '--gf-test-no-open', '--gf-test-url', URL + '/ui/index.html#/', '--gf-test-inject', '/tmp/mock.js'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(12); W('resize 1440 860')
    J("window.__IO=window.IntersectionObserver;1")
    for nome, css in (VAR.items() if ronda % 2 == 0 else reversed(list(VAR.items()))):
        J("location.hash='#/';var q=document.getElementById('zz');if(q)q.remove();window.IntersectionObserver=window.__IO;1"); time.sleep(2)
        J("FP.leve=window.__leve||(window.__leve=FP.leve);1")
        if css[:2] in ('F:', 'P:'):
            f = css.split('|')[0][2:]; J("FP.leve=function(u){return typeof u==='string'?u.replace(/^(https:..images.justwatch.com.poster.[0-9]+.)(s332)(.img)$/,'$1%s$3%s'):u};1" % ('s166' if css[0] == 'P' else '$2', f)); css = (css.split('|') + [''])[1]
        if css: J("var s=document.createElement('style');s.id='zz';s.textContent=%s;document.head.appendChild(s);1" % json.dumps(css))
        J("location.hash='#/servico/netflix';1"); time.sleep(5)
        for vez in ('1.a', '2.a'):   # a segunda passagem já tem tudo descarregado
            try: r = json.loads(espera(ROLA)); [nota(f'{k}', f'{nome} ({vez})', r[k]) for k in ('n', 'p50', 'p95', 'maus')]
            except Exception as e: print(nome, repr(e)[:100])
    p.terminate()
L = [k + ': ' + ' '.join(f'{m} {S.mean(x):.0f}' for m, x in d.items()) for k, d in R.items()]
open('fluidez-mac.txt', 'w').write('\n'.join(L) + '\n'); print('\n'.join(L))
