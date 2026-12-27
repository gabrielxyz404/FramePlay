#!/usr/bin/env python3
"""Cartazes desfocados de origem: há títulos cujo cartaz do JustWatch é uma imagem pequena esticada. Aqui troca-se esse cartaz por outro do mesmo título (Metahub, pelo número IMDb), só quando o outro é bem mais nítido.
data/cartazes-trocados.json guarda {número do cartaz no JustWatch: número IMDb}. Os catálogos são refeitos todos os dias, por isso as trocas aplicam-se sempre no fim.
Em cada corrida só se medem os cartazes que ainda não estavam no índice publicado. `todos` mede tudo outra vez (uns 20 minutos); --lista mostra as trocas no fim."""
import concurrent.futures as C, glob, json, os, re, subprocess, sys, time, urllib.error, urllib.request
import cv2, numpy as np
RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); DATA = os.path.join(RAIZ, 'data'); LISTA = os.path.join(DATA, 'cartazes-trocados.json'); LARGO = 425   # o maior cartaz de lista num telemóvel, em pontos

def outro(tt): return f'https://images.metahub.space/poster/medium/{tt}/img'

def pega(u):
    """a imagem a cinzento; None se não existe ou se o serviço não respondeu (nesse caso não se troca nada)"""
    for t in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0 (FramePlay)', 'Accept': 'image/webp,*/*'}), timeout=20) as f: return cv2.imdecode(np.frombuffer(f.read(), np.uint8), cv2.IMREAD_GRAYSCALE)
        except urllib.error.HTTPError as e:
            if e.code in (400, 404): return None
        except Exception: pass
        time.sleep(1.5 * (t + 1))
    return None

def nitidez(a):
    """(contornos, detalhe que se perde ao reduzir para metade), com o cartaz no tamanho em que o telemóvel o mostra. Uma imagem pequena esticada tem os dois baixos"""
    h, w = a.shape; H = round(LARGO * h / w); g = cv2.resize(a, (LARGO, H), interpolation=cv2.INTER_AREA if w > LARGO else cv2.INTER_CUBIC)
    p = cv2.resize(cv2.resize(g, (LARGO // 2, H // 2), interpolation=cv2.INTER_AREA), (LARGO, H), interpolation=cv2.INTER_CUBIC)
    return float(cv2.Laplacian(g, cv2.CV_64F).var()), float(np.abs(g.astype(np.float32) - p).mean())

def mau(n): return n[0] < 62 and n[1] < 1.3   # acima disto apanhava cartazes escuros ou simples que estão bons
def melhor(n, v): return n[0] >= max(150, v[0] * 2.5) and n[1] >= v[1] * 1.5
def ao_alto(a): return 1.35 <= a.shape[0] / a.shape[1] <= 1.6

def ve(par):
    jw, tt = par; a = pega(f'https://images.justwatch.com/poster/{jw}/s592/img.webp')
    if a is None or not mau(nitidez(a)): return None
    b = pega(outro(tt))
    return par if b is not None and b.shape[1] >= 300 and ao_alto(b) and melhor(nitidez(b), nitidez(a)) else None

def indice(txt): return {x[4][2:]: x[0] for x in json.loads(txt)['t'] if x[4].startswith('jw') and re.match(r'tt\d+$', x[0])}

def aplica(lista, pasta=DATA):
    n = 0
    for f in sorted(glob.glob(os.path.join(pasta, '*.json'))):
        if f.endswith('cartazes-trocados.json'): continue
        t = open(f, encoding='utf-8').read()
        def um(m):
            tt = lista.get(m.group(1)); return '"' + outro(tt) + '"' if tt else m.group(0)
        s = re.sub(r'"https://images\.justwatch\.com/poster/(\d+)/s\d+/img"', um, t)
        if f.endswith('search-index.json'): s = re.sub(r'"jw(\d+)"', um, s)
        if s != t: json.loads(s); open(f, 'w', encoding='utf-8').write(s); n += 1
    return n

def main():
    try: lista = json.load(open(LISTA, encoding='utf-8'))
    except (OSError, ValueError): lista = {}
    agora = indice(open(os.path.join(DATA, 'search-index.json'), encoding='utf-8').read())
    if 'todos' in sys.argv: ver = list(agora.items())
    else:
        r = subprocess.run(['git', 'show', 'HEAD:data/search-index.json'], cwd=RAIZ, capture_output=True, text=True); antes = indice(r.stdout) if r.returncode == 0 else agora
        ver = [(j, t) for j, t in agora.items() if j not in antes and j not in lista][:3000]
    with C.ThreadPoolExecutor(32) as p: novos = [x for x in p.map(ve, ver) if x]
    lista.update(novos); json.dump(dict(sorted(lista.items())), open(LISTA, 'w', encoding='utf-8'), separators=(',', ':'))
    print(f'cartazes: {len(ver)} medidos, {len(novos)} trocas novas, {len(lista)} no total; {aplica(lista)} ficheiros mudados')
    if '--lista' in sys.argv: print(json.dumps(lista, separators=(',', ':')))

if __name__ == '__main__': main()
