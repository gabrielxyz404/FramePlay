#!/usr/bin/env python3
"""Fotos da página da DC (HBO Max) na TV, em português: entrada, filas e fim da página. Uso: fotos_dc.py APK (no emulador, com adb root). Grava em shots/."""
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
def abre(aba): adb('shell', 'am', 'force-stop', PKG); adb('shell', 'am', 'start', '-n', PKG + '/.tv.TvHomeActivity', '--es', 'gfTestScreen', 'catalog:hbo:%d' % aba)
abre(0); foto('0-inicio-hbo', 22)
abre(3); foto('1-dc-entrada', 22)
tecla('DOWN', 2, 1.2); foto('2-dc-primeira-fila')
tecla('DOWN'); tecla('RIGHT', 3); foto('3-dc-batman')
tecla('DOWN', 3); foto('4-dc-meio')
tecla('DOWN', 9); foto('5-dc-fim')
tecla('CENTER'); foto('6-ficha', 10)
open('rapido-fotos.txt', 'w').write('\n'.join(L) + '\n'); print('\n'.join(L))
