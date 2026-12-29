#!/usr/bin/env python3
"""Fotos do Início, dos separadores e das grelhas da Marvel e da Pixar na TV, com o foco em cada sítio. Uso: fotos_tv.py APK (no emulador, com adb root). Grava em shots/."""
import os, subprocess, sys, time
PKG = 'io.github.gabrielxyz404.gabiflix'; apk = sys.argv[1]; os.makedirs('shots', exist_ok=True); L = []
def adb(*a, t=180):
    try: return subprocess.run(['adb', *a], capture_output=True, timeout=t).stdout
    except Exception: return b''
def tecla(k, n=1, e=.7):
    for _ in range(n): adb('shell', 'input', 'keyevent', 'DPAD_' + k); time.sleep(e)
def foto(n, e=4): time.sleep(e); b = adb('exec-out', 'screencap', '-p'); open(f'shots/{n}.png', 'wb').write(b); L.append(f"{'OK' if len(b) > 30000 else 'FALHA'} foto {n} {len(b)}")
adb('root'); time.sleep(3); adb('wait-for-device')
adb('shell', 'setprop persist.sys.locale pt-PT; stop; start'); time.sleep(15)
for _ in range(60):
    if adb('shell', 'getprop', 'sys.boot_completed').strip() == b'1' and b'package:' in adb('shell', 'pm', 'path', 'android'): break
    time.sleep(2)
time.sleep(10); adb('shell', 'settings', 'put', 'global', 'hide_error_dialogs', '1'); adb('install', '-r', '-g', apk, t=300)
T = lambda i, tipo, n, off, vid: f'"{i}":{{"type":"{tipo}","name":"{n}","removed":false,"temp":false,"state":{{"lastWatched":"2026-12-28T1{off}:00:00.000Z","timeOffset":900000,"duration":2800000,"timesWatched":0,"flaggedWatched":0,"video_id":{vid}}}}}'
LIB = '{' + ','.join([T('tt3322314', 'series', 'Luke Cage', 5, '"tt3322314:1:6"'), T('tt2455546', 'series', 'Avengers Assemble', 4, '"tt2455546:1:2"'), T('tt0133093', 'movie', 'Matrix', 3, 'null'), T('tt0111161', 'movie', 'Os Condenados de Shawshank', 2, 'null'), T('tt0068646', 'movie', 'O Padrinho', 1, 'null')]) + '}'
def abre(*x, api='10.0.2.2'): adb('shell', 'am', 'force-stop', PKG); adb('shell', f"am start -n {PKG}/.tv.TvHomeActivity --es gfTestApi http://{api}:9/ --ez gfTestLogin true --es gfTestLib '{LIB}' " + ' '.join(x))
def aba(s): abre('--es', 'gfTestScreen', 'catalog:' + s)
abre(); foto('0-inicio', 22)
tecla('RIGHT'); foto('1-inicio-direita', 1); tecla('DOWN'); foto('2-inicio-ver', 1); tecla('DOWN'); foto('2-inicio-continuar', 1)
tecla('UP', 3); foto('3-inicio-topo', 1)
aba('netflix:0'); time.sleep(20); tecla('UP'); foto('4-netflix-aberta', 1); tecla('RIGHT', 2); foto('5-netflix-outra', 1)
aba('disney:3'); foto('6-disney', 22)
aba('disney:5'); foto('7-marvel', 25); tecla('DOWN', 1, 1.2); foto('8-marvel-baixo-1', 1); tecla('DOWN', 1, 1.2); foto('9-marvel-baixo-2', 1); tecla('DOWN', 1, 1.2); foto('10-marvel-baixo-3', 1); tecla('RIGHT'); foto('11-marvel-direita', 1)
tecla('DOWN', 1, 1.2); foto('12-marvel-grelha-1', 2); tecla('DOWN', 3); foto('13-marvel-grelha-4', 3); tecla('UP', 5); foto('14-marvel-volta', 2)
abre('--es', 'gfTestScreen', 'account'); foto('15-definicoes', 15); tecla('DOWN'); foto('16-definicoes-linha', 1)
abre('--es', 'gfTestMeta', '\'{"id":"tt0903747","type":"series","name":"Breaking Bad"}\'', api='127.0.0.1'); foto('17-ficha', 22); tecla('RIGHT'); foto('18-ficha-botao', 1); tecla('DOWN'); foto('19-ficha-temporadas', 3); tecla('DOWN'); foto('20-ficha-episodios', 2); L += [x[-300:] for x in adb('logcat', '-d', '-s', 'GFFICHA:E').decode('utf8', 'ignore').splitlines()[:40]]
abre('--es', 'gfTestQuery', 'batman', '--ez', 'gfTestQueryGrid', 'true'); foto('21-pesquisa', 15); tecla('UP', 2); foto('22-pesquisa-separador', 1)
abre('--ez', 'gfTestPicker', 'true'); foto('23-fontes', 15); tecla('DOWN'); foto('24-fontes-baixo', 1)
open('rapido-fotos.txt', 'w').write('\n'.join(L) + '\n'); print('\n'.join(L))
