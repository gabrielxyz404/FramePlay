#!/usr/bin/env python3
"""O comando impaciente na TV: parte de cada ecrã, carrega ao acaso (setas seguradas, toques seguidos, OK, Voltar, sem esperar) e confere que a app não fecha, não prende e que há sempre uma peça escolhida e à vista.
Uso: macaco.py APK ROTULO SEMENTE SEGUNDOS   (no emulador, com adb root)."""
import subprocess, sys, time, collections
PKG = 'io.github.gabrielxyz404.gabiflix'; apk, rot, sem, seg = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
def adb(*a, t=120):
    try: return subprocess.run(['adb', *a], capture_output=True, timeout=t).stdout.decode('utf8', 'ignore')
    except Exception: return ''
def morreu(l): return f'Process: {PKG}' in l or 'ANR in ' + PKG in l   # as outras apps do emulador também fecham sozinhas: não contam
LIB = '{"tt0903747":{"type":"series","name":"Breaking Bad","poster":"https://images.metahub.space/poster/medium/tt0903747/img","removed":false,"temp":false,"state":{"lastWatched":"2026-12-20T10:00:00.000Z","timeOffset":900000,"duration":2800000,"timesWatched":0,"flaggedWatched":0,"video_id":"tt0903747:1:4"}},"tt0133093":{"type":"movie","name":"The Matrix","poster":"https://images.metahub.space/poster/medium/tt0133093/img","removed":false,"temp":false,"state":{"lastWatched":"2026-12-18T10:00:00.000Z","timeOffset":0,"duration":0,"timesWatched":0,"flaggedWatched":0}}}'
CONTA = f"--es gfTestApi http://127.0.0.1:9 --ez gfTestLogin true --es gfTestLib '{LIB}'"
INICIOS = [('inicio', ''), ('netflix', '--es gfTestScreen catalog:netflix:0'), ('disney', '--es gfTestScreen catalog:disney:0'), ('dc', '--es gfTestScreen catalog:hbo:3'), ('grelha', '--es gfTestScreen catalog:hbo:1'),
           ('serie', "--es gfTestMeta '{\"id\":\"tt0903747\",\"type\":\"series\",\"name\":\"Breaking Bad\"}'"), ('filme', "--es gfTestMeta '{\"id\":\"tt0133093\",\"type\":\"movie\",\"name\":\"The Matrix\"}'"),
           ('maistarde', '--es gfTestScreen library'), ('pesquisa', '--es gfTestQuery matrix'), ('definicoes', '--es gfTestScreen perfis-conta'), ('perfis', '--es gfTestScreen perfis'), ('fontes', '--ez gfTestPicker true')]
adb('root'); time.sleep(3); adb('wait-for-device'); [adb('shell', 'pm', 'disable-user', '--user', '0', x) for x in ('com.android.tv', 'com.google.android.tv', 'com.google.android.tvrecommendations')]; adb('shell', 'settings', 'put', 'global', 'hide_error_dialogs', '1'); adb('uninstall', PKG); adb('install', '-r', '-g', apk, t=300); adb('shell', 'am', 'start', '-n', f'{PKG}/.tv.TvHomeActivity'); time.sleep(12); adb('shell', 'am', 'force-stop', PKG)
if 'uid=0' not in adb('shell', 'id'): sys.exit('FALHA: o emulador recusou o adb root; a prova não pode começar')
dono = adb('shell', 'stat', '-c', '%u', f'/data/data/{PKG}').strip(); F = f'/data/data/{PKG}/files'; maus = collections.OrderedDict(); oks = collections.defaultdict(set); mortes = []; rajadas = 0; donos = set()
import os
print('emulador:', adb('shell', 'id').strip()[:90], '| dono', dono, '|', adb('shell', 'pm', 'path', PKG).strip()[:120], flush=True)
soe = os.environ.get('SO', '').split()
for k, (nome, extra) in enumerate([x for x in INICIOS if not soe or x[0] in soe] * int(os.environ.get('VEZES', '1'))):
    open('/tmp/gm', 'w').write(f'{sem * 100 + k} {seg}\n'); open('/tmp/gs.sh', 'w').write(f'am start -n {PKG}/.tv.TvHomeActivity {CONTA} {extra}\n')
    adb('shell', 'am', 'force-stop', PKG); adb('shell', f'mkdir -p {F}'); adb('push', '/tmp/gm', f'{F}/gf-macaco'); adb('push', '/tmp/gs.sh', '/data/local/tmp/gs.sh'); adb('shell', f'chown {dono}:{dono} {F} {F}/gf-macaco; chmod 666 {F}/gf-macaco; restorecon -R {F}')
    adb('shell', 'input', 'keyevent', 'DPAD_RIGHT'); adb('logcat', '-c')
    for _ in range(8):   # o «logcat -c» às vezes não limpa: sem isto lia-se o «acabou» do ecrã anterior e este passava sem ser testado
        if 'GFMACACO' not in adb('logcat', '-d', '-s', 'GFMACACO:I'): break
        time.sleep(1); adb('logcat', '-b', 'all', '-c'); adb('logcat', '-c')
    else: maus.setdefault(('prova', nome), [1, nome, 'o registo não se limpou: ecrã por testar']); print(f'{nome}: registo por limpar', flush=True); continue
    adb('shell', 'sh', '/data/local/tmp/gs.sh'); t0 = time.time(); log = ''
    while time.time() - t0 < seg + 60:
        time.sleep(4); log0 = log; log = adb('logcat', '-d', '-s', 'GFMACACO:I', 'AndroidRuntime:E', 'ActivityManager:E')
        if log.count('nenhuma janela') > log0.count('nenhuma janela'): donos.add(' '.join(x.strip() for x in adb('shell', 'dumpsys window windows | grep -E "mCurrentFocus|mFocusedApp|mInputMethodTarget"').splitlines())[:300])
        if 'acabou|' in log or morreu(log): break
    if nome == 'netflix' or 'mau|' in log: open(f'macaco-{rot}-{k}-{nome}.log', 'w').write(log)
    if morreu(log):
        c = [l.split(': ', 1)[-1].strip() for l in log.splitlines() if 'AndroidRuntime' in l and ('Exception' in l or 'Error' in l or 'gabiflix' in l)][:6]; u = [l for l in log.splitlines() if 'GFMACACO' in l][-1:]
        mortes.append(f'{nome}: {"a app ficou presa (ANR)" if "ANR in" in log else "a app FECHOU"} {" < ".join(c)[:600]} | {u}')
    if 'GFMACACO' not in log:   # não chegou a começar: a prova não conta, e diz porquê
        maus.setdefault(('prova', nome), [0, nome, 'o macaco não começou'])[0] += 1
        print('  sem macaco:', adb('shell', f'ls -laZ {F}/gf-macaco; dumpsys window windows | grep -E "mCurrentFocus"; pidof {PKG}').strip()[:600], flush=True)
        print('\n'.join('  ' + x[:260] for x in adb('logcat', '-d').splitlines() if 'gabiflix' in x or 'avc:' in x)[-3500:], flush=True)
    n0 = 0
    for l in log.splitlines():
        if 'GFMACACO' not in l: continue
        q = l.split('GFMACACO', 1)[1].split(':', 1)[1].strip().split('|')
        if q[0] == 'mau': maus.setdefault((q[1], q[2][:24]), [0, nome, q[2][:230] + ' <- ' + (q[3][-130:] if len(q) > 3 else '')])[0] += 1
        elif q[0] == 'ok': oks[q[1]].add(q[2])
        elif q[0] == 'acabou': n0 = int(q[1]); rajadas += n0
        elif q[0] in ('erro', 'saiu'): print(nome, q[0], q[1][-120:], flush=True)
    print(f'{nome}: {n0} rajadas, {len(maus)} coisas más até agora', flush=True)
for a, b in oks.items(): print('  carregou em', a, sorted(b)[:12], flush=True)
if max([len(b) for b in oks.values()] or [0]) < 3: maus.setdefault(('prova', 'parada'), [1, '-', 'carregou sempre na mesma peça: as setas não chegaram à app'])
L = [f'{rot} semente {sem}: {rajadas} rajadas, {len(mortes)} fechos, {len(maus)} problemas de foco; peças carregadas: ' + ', '.join(f'{a.replace("Activity", "")} {len(b)}' for a, b in oks.items())] + ['FALHA ' + m for m in mortes] + [f'FALHA {a}: {m} (x{v[0]}, desde {v[1]}) {v[2]}' for (a, m), v in maus.items()]
L += ['foco do sistema: ' + d for d in donos]
open(f'macaco-{rot}.txt', 'w').write('\n'.join(L) + '\n'); print('\n'.join(L))
