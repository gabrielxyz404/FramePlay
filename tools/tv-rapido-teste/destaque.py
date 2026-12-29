#!/usr/bin/env python3
"""O destaque do Início da TV com a imagem lenta, a falhar e a voltar: o nome tem de aparecer sempre e a imagem assim que puder.
Uso: destaque.py APK (no emulador, com adb root). O servidor daqui dá as sugestões verdadeiras com uma imagem lisa cor-de-rosa, ao ritmo pedido. Grava fotos em shots/."""
import http.server, json, os, re, subprocess, sys, threading, time, zlib, struct, random
PKG = 'io.github.gabrielxyz404.gabiflix'; apk = sys.argv[1]; PORTA = 8137; BASE = f'http://10.0.2.2:{PORTA}/'; os.makedirs('shots', exist_ok=True); L = []
def png(w, h):
    b = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d))
    return b'\x89PNG\r\n\x1a\n' + b(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)) + b(b'IDAT', zlib.compress((b'\0' + b'\xff\x10\xd0' * w) * h)) + b(b'IEND', b'')
IMG = png(1280, 720); modo = {'segundos': 0, 'falha': False}; pedidos = []
sug = json.load(open('data/sugestoes.json'))
for i, t in enumerate(sug['t']): t['background'] = f'{BASE}img/{i}.png'
NOMES = {t.get(k) for t in sug['t'] for k in ('name', 'en')} - {None, ''}; SUG = json.dumps(sug).encode()
class S(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        c = self.path.split('?')[0]
        if c.endswith('data/sugestoes.json'): return self.manda('application/json', SUG)
        if not c.startswith('/img/'): return super().do_GET()
        pedidos.append(c)
        if modo['falha']: return self.send_error(503)
        self.manda('image/png', IMG, modo['segundos'])
    def manda(self, tipo, b, seg=0):   # aos bocados, um por segundo: uma ligação lenta que nunca chega a parar
        self.send_response(200); self.send_header('Content-Type', tipo); self.send_header('Content-Length', str(len(b))); self.end_headers()
        n = max(1, seg); p = len(b) // n + 1
        try:
            for i in range(n):
                self.wfile.write(b[i * p:(i + 1) * p]); self.wfile.flush()
                if seg: time.sleep(1)
        except OSError: pass
threading.Thread(target=http.server.ThreadingHTTPServer(('0.0.0.0', PORTA), S).serve_forever, daemon=True).start()
def adb(*a, t=180):
    try: return subprocess.run(['adb', *a], capture_output=True, timeout=t).stdout
    except Exception: return b''
def tecla(k): adb('shell', 'input', 'keyevent', k)
def lib():
    it = {'type': 'movie', 'state': {'timeOffset': 900000, 'duration': 2700000, 'lastWatched': '2026-12-28T20:00:00.000Z', 'video_id': None}}
    return json.dumps({i: dict(it, name='Titulo' + str(n)) for n, i in enumerate(['tt0111161', 'tt0068646', 'tt0468569'])}, separators=(',', ':'))
def abre(fila=True):
    adb('shell', 'am', 'force-stop', PKG)
    x = f"am start -n {PKG}/.tv.TvHomeActivity --es gfTestSite {BASE} --es gfTestApi {BASE}"
    adb('shell', x + (f" --ez gfTestLogin true --es gfTestLib '{lib()}'" if fila else ''))
def nome():   # o título em destaque que se lê no ecrã
    adb('shell', 'uiautomator', 'dump', '/sdcard/u.xml'); x = adb('exec-out', 'cat', '/sdcard/u.xml').decode('utf8', 'ignore')
    import html
    return next((t for t in map(html.unescape, re.findall(r' text="([^"]+)"', x)) if t in NOMES), None)
def imagem():
    b = adb('exec-out', 'screencap'); w, h = struct.unpack('<II', b[:8]); o = len(b) - w * h * 4 + (int(h * .3) * w + int(w * .8)) * 4; r, g, a = b[o:o + 3]
    return r > 120 and a > 100 and g < 90
def foto(n): open(f'shots/{n}.png', 'wb').write(adb('exec-out', 'screencap', '-p'))
def espera(f, s):
    t0 = time.time()
    while True:
        v = f()
        if v or time.time() - t0 > s: return v, round(time.time() - t0, 1)
        time.sleep(1)
def diz(ok, n, x): L.append(f"{'OK' if ok else 'FALHA'} {n}: {x}"); print(L[-1], flush=True)
def confere(n, s_nome, s_img):
    v, t = espera(nome, s_nome); diz(v, n + ' (nome)', f'{v} aos {t} s'); foto(n + '-a')
    v, t = espera(imagem, s_img); diz(v, n + ' (imagem)', f'{"chegou" if v else "não chegou"} aos {t} s'); foto(n + '-b')
adb('root'); time.sleep(3); adb('wait-for-device')
adb('shell', 'setprop persist.sys.locale pt-PT; stop; start'); time.sleep(15)
for _ in range(60):
    if adb('shell', 'getprop', 'sys.boot_completed').strip() == b'1' and b'package:' in adb('shell', 'pm', 'path', 'android'): break
    time.sleep(2)
time.sleep(10); adb('shell', 'settings', 'put', 'global', 'hide_error_dialogs', '1'); adb('install', '-r', '-g', apk, t=300)
abre(); time.sleep(20)   # o primeiro arranque é o mais lento: não conta
def prepara(fila):   # sugestões de hoje já guardadas, imagem ainda por baixar: é assim ao reabrir a app
    adb('shell', 'pm', 'clear', PKG); modo.update(segundos=0, falha=True); abre(fila); espera(lambda: pedidos, 40); time.sleep(3)
    adb('shell', 'am', 'force-stop', PKG); pedidos.clear(); modo.update(falha=False)
prepara(True); modo['segundos'] = 0; abre(); confere('normal', 30, 20)
for fila in (True, False):
    for v in range(2):
        prepara(fila); modo['segundos'] = 25; abre(fila); time.sleep(4); tecla('DPAD_LEFT'); tecla('DPAD_DOWN')   # o foco no trilho: o destaque não roda sozinho
        confere(f'lenta-{"com" if fila else "sem"}-fila-{v + 1}', 12, 45)
prepara(True); modo['falha'] = True; abre(); time.sleep(4); tecla('DPAD_LEFT'); tecla('DPAD_DOWN')
v, t = espera(nome, 20); diz(v, 'sem-imagem (nome)', f'{v} aos {t} s'); foto('sem-imagem-a')
modo['falha'] = False; v, t = espera(imagem, 40); diz(v, 'sem-imagem (volta sozinha)', f'{"chegou" if v else "não chegou"} aos {t} s'); foto('sem-imagem-b')
prepara(True); modo['segundos'] = 15; abre(); time.sleep(5); tecla('DPAD_LEFT'); tecla('HOME'); time.sleep(3)
adb('shell', 'am', 'start', '-n', PKG + '/.tv.TvHomeActivity'); confere('sair-e-voltar', 15, 45)
diz(b'FATAL EXCEPTION' not in adb('logcat', '-d', '-s', 'AndroidRuntime:E'), 'a app', 'nunca fechou')
open('rapido-destaque.txt', 'w').write('\n'.join(L) + '\n')
