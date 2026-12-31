#!/usr/bin/env python3
"""Fotos das páginas da DC (HBO Max) e da Marvel (Disney+) na TV, em português, e dos cartões das marcas com o foco (com movimento). Uso: fotos_dc.py APK (no emulador, com adb root). Grava em shots/."""
import os, subprocess, sys, time
PKG = 'io.github.gabrielxyz404.gabiflix'; apk = sys.argv[1]; os.makedirs('shots', exist_ok=True); L = []
def adb(*a, t=180):
    try: return subprocess.run(['adb', *a], capture_output=True, timeout=t).stdout
    except Exception: return b''
def tecla(k, n=1, e=.7):
    for _ in range(n): adb('shell', 'input', 'keyevent', 'DPAD_' + k); time.sleep(e)
def foto(n, e=4): time.sleep(e); b = adb('exec-out', 'screencap', '-p'); open(f'shots/{n}.png', 'wb').write(b); L.append(f"{'OK' if len(b) > 30000 else 'FALHA'} foto {n} {len(b)}")
subprocess.Popen([sys.executable, '-m', 'http.server', '8077', '--bind', '127.0.0.1'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); SITE = 'http://10.0.2.2:8077/'   # os dados deste ramo, não os que já estão no ar
adb('root'); time.sleep(3); adb('wait-for-device')
adb('shell', 'setprop persist.sys.locale pt-PT; stop; start'); time.sleep(15)
for _ in range(60):
    if adb('shell', 'getprop', 'sys.boot_completed').strip() == b'1' and b'package:' in adb('shell', 'pm', 'path', 'android'): break
    time.sleep(2)
time.sleep(10); adb('shell', 'settings', 'put', 'global', 'hide_error_dialogs', '1'); adb('install', '-r', '-g', apk, t=300)
for k in ('animator_duration_scale', 'transition_animation_scale', 'window_animation_scale'): adb('shell', 'settings', 'put', 'global', k, '1')   # os cartões das marcas só mexem com as animações ligadas
def abre(onde): adb('shell', 'am', 'force-stop', PKG); adb('shell', 'am', 'start', '-n', PKG + '/.tv.TvHomeActivity', '--es', 'gfTestScreen', 'catalog:' + onde, '--es', 'gfTestSite', SITE)
abre('hbo:0'); foto('0-inicio-hbo', 22); tecla('DOWN', 2, 1.2); foto('1-cartao-dc', 3); tecla('CENTER'); foto('2-dc-aberta', 8)
tecla('DOWN', 1, 1.5); foto('3-dc-primeira-fila'); tecla('DOWN'); tecla('RIGHT', 3); foto('4-dc-joker'); tecla('DOWN', 14); foto('5-dc-fim')
abre('disney:0'); foto('6-inicio-disney', 22); tecla('DOWN', 1, 1.2)
for m in ('disney', 'pixar', 'marvel', 'starwars', 'natgeo'):
    for q in range(2): foto(f'7-cartao-{m}-{q}', 1.2)
    if m != 'natgeo': tecla('RIGHT')
tecla('LEFT', 2); tecla('CENTER'); foto('8-marvel-aberta', 8); tecla('DOWN', 1, 1.5); foto('9-marvel-historia'); tecla('DOWN'); foto('10-marvel-vingadores'); tecla('DOWN', 6); foto('11-marvel-herois'); tecla('DOWN', 15); foto('12-marvel-fim')
tecla('CENTER'); foto('13-ficha', 10)
L += ['FALHA a app fechou: ' + x[-200:] for x in adb('logcat', '-d', '-s', 'AndroidRuntime:E').decode('utf8', 'ignore').splitlines() if 'FATAL' in x or 'gabiflix' in x][:6]
open('rapido-fotos.txt', 'w').write('\n'.join(L) + '\n'); print('\n'.join(L))
