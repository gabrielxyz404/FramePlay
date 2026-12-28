# Mede tamanho e tempo das imagens que o telemóvel pede: cartazes (332 e 592) e fotos dos destaques (hd). Só lê; escreve no registo.
import json, glob, random, statistics as st, subprocess, concurrent.futures as cf
def pede(u):
    r = subprocess.run(['curl', '-s', '-m', '40', '-o', '/dev/null', '-D', '-', '-w', '\n@@%{http_code} %{time_starttransfer} %{time_total} %{size_download}', u], capture_output=True, text=True).stdout
    h, f = r.rsplit('@@', 1); c, a, b, s = f.split()
    cab = ' '.join(l.strip() for l in h.splitlines() if l.lower().startswith(('cf-cache', 'x-cache', 'age:', 'cache-control')))
    return int(c), float(a), float(b), int(s), cab
def grupo(nome, us, par=6):
    with cf.ThreadPoolExecutor(par) as p: r = list(p.map(pede, us))
    ok = [x for x in r if x[0] == 200]; t = sorted(x[1] for x in ok) or [0]
    print(f"{nome}: {len(ok)}/{len(us)} ok | 1.º byte mediana {st.median(t):.2f}s p90 {t[int(len(t)*.9)]:.2f}s máx {t[-1]:.2f}s | KB mediana {st.median([x[3] for x in ok] or [0])/1024:.0f} máx {max([x[3] for x in ok] or [0])/1024:.0f} | {ok[0][4] if ok else ''} | erros {sorted(set(x[0] for x in r if x[0] != 200))}", flush=True)
ps, hd = set(), {}
def anda(o):
    if isinstance(o, dict):
        p = o.get('poster') or ''
        if p.startswith('https://images.justwatch.com/poster/') and p.endswith('/s332/img'): ps.add(p)
        if o.get('hd'): hd[o['hd']] = o.get('background')
        for v in o.values(): anda(v)
    elif isinstance(o, list):
        for v in o: anda(v)
for f in glob.glob('data/*-filas.json') + ['data/destaques.json']: anda(json.load(open(f)))
print(len(ps), 'cartazes;', len(hd), 'fotos hd')
random.seed(7); a = random.sample(sorted(ps), 120)
# grupos separados: cada cartaz só se pede num formato, para não aquecer o servidor para o seguinte
g = [a[i::4] for i in range(4)]
F = [('332 avif', '/s332/img.avif'), ('592 avif', '/s592/img.avif'), ('332 webp', '/s332/img.webp'), ('592 webp', '/s592/img.webp')]
for (n, s), us in zip(F, g):
    l = [u.replace('/s332/img', s) for u in us]; grupo(n + ' 1.ª vez', l); grupo(n + ' 2.ª vez', l)
for k in ('/original/', '/w1920/', 'metahub', 'justwatch'):
    l = [u for u in hd if k in u]
    if l: grupo('hd ' + k, l[:30])
o = [u for u in hd if '/original/' in u][:30]
for t in ('w1280', 'w1920'): grupo('as mesmas em ' + t, [u.replace('/original/', f'/{t}/') for u in o])
c = [m['cz'] for m in json.load(open('data/sugestoes.json'))['t'][:30]]
grupo('cz da Início (w1280)', c)
