#!/usr/bin/env python3
"""O que torna pesada a página de um serviço no Mac: tira uma coisa de cada vez (CSS ou JS) e mede a rolagem. Uso: isola.py APP URL"""
import json, os, statistics as S, subprocess, sys, time
AQUI = os.path.dirname(os.path.abspath(__file__)); APP, URL = sys.argv[1:3]
src = open(os.path.join(AQUI, 'medir.py')).read().split('extra = []')[0]; sys.argv = ['x']; exec(compile(src.replace('__file__', repr(os.path.join(AQUI, 'medir.py'))), 'medir', 'exec'))
VAR = {'normal': '', 'sem content-visibility': '*{content-visibility:visible!important}', 'sem imagens': '.fp-poster img{display:none!important}', 'imagens sem fade': '.fp-poster img{transition:none!important;opacity:1!important}',
 'sem cantos redondos': '.fp-poster,.fp-poster *{border-radius:0!important}', 'sem fundos': 'html,body,body::before,body::after,#view,.fp-svcpage,.fp-svc{background:#111!important;background-image:none!important}', 'sem scroll-snap': '*{scroll-snap-type:none!important;scroll-snap-align:none!important}',
 'filas sem overflow': '.fp-row-track{overflow:hidden!important}', 'sem brilho': '.fp-poster::before{display:none!important}', 'sem degrades nas capas': '.fp-poster,.fp-poster::before,.fp-poster::after{background:#222!important}', 'JS sem observador': 'JS', 'imagens antes': 'EAGER'}
for ronda in range(2):
    subprocess.run(['pkill', '-x', 'FramePlay']); time.sleep(2)
    p = subprocess.Popen([APP + '/Contents/MacOS/FramePlay', '--gf-test-web', '--gf-test-no-open', '--gf-test-url', URL + '/ui/index.html#/', '--gf-test-inject', '/tmp/mock.js'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(12); W('resize 1440 860')
    J("window.__IO=window.IntersectionObserver;1")
    for nome, css in (VAR.items() if ronda == 0 else reversed(list(VAR.items()))):
        J("location.hash='#/';var q=document.getElementById('zz');if(q)q.remove();window.IntersectionObserver=window.__IO;1"); time.sleep(2)
        if css == 'JS': J("window.IntersectionObserver=function(){return {observe(){},unobserve(){},disconnect(){}}};1")
        elif css and css != 'EAGER': J("var s=document.createElement('style');s.id='zz';s.textContent=%s;document.head.appendChild(s);1" % json.dumps(css))
        J("location.hash='#/servico/netflix';1"); time.sleep(5)
        if css == 'EAGER': J("document.querySelectorAll('.fp-poster img').forEach(function(i){i.loading='eager'});1"); time.sleep(8)
        for vez in ('1.a', '2.a'):   # a segunda passagem já tem tudo descarregado
            try: r = json.loads(espera(ROLA)); [nota(f'{k}', f'{nome} ({vez})', r[k]) for k in ('n', 'p50', 'p95', 'maus')]
            except Exception as e: print(nome, repr(e)[:100])
    p.terminate()
L = [k + ': ' + ' '.join(f'{m} {S.mean(x):.0f}' for m, x in d.items()) for k, d in R.items()]
open('fluidez-mac.txt', 'w').write('\n'.join(L) + '\n'); print('\n'.join(L))
