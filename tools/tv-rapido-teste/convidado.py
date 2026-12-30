#!/usr/bin/env python3
"""O convidado na TV, com o servidor de contas verdadeiro (cloudflare/contas/worker.js) a correr aqui: entra só com o código, sem escolher perfil; acaba o mês e aparece
«Renovar o acesso»; o código antigo já não entra e o novo volta a entrar. Uso: convidado.py APK (no emulador, com adb root; precisa de node). Grava em shots/."""
import html, json, os, re, subprocess, sys, time, urllib.request
PKG = 'io.github.gabrielxyz404.gabiflix'; apk = sys.argv[1]; PORTA = 8139; AQUI = f'http://127.0.0.1:{PORTA}/'; KEY = 'd' * 64; os.makedirs('shots', exist_ok=True); L = []
srv = subprocess.Popen(['node', '--no-warnings', 'cloudflare/contas/local.mjs', str(PORTA), KEY], stdout=open('shots/servidor.txt', 'w')); time.sleep(2)
def api(m, **k): return json.loads(urllib.request.urlopen(urllib.request.Request(AQUI + 'api/' + m, json.dumps({'authKey': KEY, **k}).encode(), {'Content-Type': 'application/json'}), timeout=10).read())['result']
def adb(*a, t=180):
    try: return subprocess.run(['adb', *a], capture_output=True, timeout=t).stdout
    except Exception: return b''
def tecla(*ks):
    for k in ks: adb('shell', 'input', 'keyevent', k); time.sleep(.6)
def ecra(): adb('shell', 'uiautomator', 'dump', '/sdcard/u.xml'); return ' | '.join(t for t in map(html.unescape, re.findall(r' (?:text|content-desc)="([^"]+)"', adb('exec-out', 'cat', '/sdcard/u.xml').decode('utf8', 'ignore'))))
def onde(): return (re.findall(r'(?:mResumedActivity|topResumedActivity).*?\.tv\.(\w+)', adb('shell', 'dumpsys', 'activity', 'activities').decode('utf8', 'ignore')) or [''])[0]
def foto(n): open(f'shots/{n}.png', 'wb').write(adb('exec-out', 'screencap', '-p'))
def diz(ok, n, x=''): L.append(f"{'OK' if ok else 'FALHA'} {n}: {str(x)[:300]}"); print(L[-1], flush=True)
def espera(f, s=30):
    t0 = time.time()
    while not f() and time.time() - t0 < s: time.sleep(1)
    return bool(f())
def abre(**k): adb('shell', 'am', 'force-stop', PKG); adb('shell', 'am', 'start', '-n', PKG + '/.tv.TvHomeActivity', '--es', 'gfTestApi', f'http://10.0.2.2:{PORTA}/', '--ez', 'gfTestContaReal', 'true')
def escreve(c): adb('shell', 'input', 'text', re.sub(r'[^A-Z0-9]', '', c)); time.sleep(2); tecla('DPAD_CENTER'); time.sleep(5)   # com os 12 escritos o foco já está em «Entrar»
def sessoes(): return next(i['state'] for i in api('inviteList')['invites'])
adb('root'); time.sleep(3); adb('wait-for-device'); adb('shell', 'setprop persist.sys.locale pt-PT; stop; start'); time.sleep(15)
for _ in range(60):
    if adb('shell', 'getprop', 'sys.boot_completed').strip() == b'1' and b'package:' in adb('shell', 'pm', 'path', 'android'): break
    time.sleep(2)
time.sleep(10); adb('shell', 'settings', 'put', 'global', 'hide_error_dialogs', '1'); adb('install', '-r', '-g', apk, t=300)
api('addonCollectionSet', addons=[{'transportUrl': 'https://addon1.exemplo.test/manifest.json', 'manifest': {'id': 'a1', 'name': 'Fonte A', 'version': '1', 'resources': ['stream'], 'types': ['movie'], 'catalogs': []}, 'flags': {}}])
api('profileCreate', name='Dono', avatar='a3'); inv = api('inviteCreate', note='Rita'); code = inv['code']
try:
    abre(); time.sleep(20); adb('shell', 'am', 'start', '-n', PKG + '/.tv.TvLoginActivity', '--ez', 'gfTestCodeMode', 'true'); espera(lambda: onde() == 'TvLoginActivity'); time.sleep(3)
    x = ecra(); diz('Código de convite' in x and 'Renovar o acesso' not in x, 'antes: «Código de convite»', x); foto('1-codigo'); escreve(code)
    diz(espera(lambda: onde() == 'TvHomeActivity'), 'entra direto no Início', onde()); diz(sessoes() == 'inuse', 'o dono vê o convite em uso', sessoes())
    time.sleep(8); foto('2-inicio'); x = ecra(); diz('Quem está a ver' not in x and 'Dono' not in x, 'não escolhe perfil nem vê o do dono', x)
    adb('shell', 'am', 'start', '-n', PKG + '/.tv.TvSettingsActivity'); time.sleep(5); x = ecra(); foto('3-definicoes'); diz(onde() == 'TvSettingsActivity' and 'Conta e perfis' not in x and len(x) > 40, 'Definições sem «Conta e perfis»', x)
    urllib.request.urlopen(AQUI + 'teste/fim-do-mes').read(); abre()
    diz(espera(lambda: onde() == 'TvLoginActivity', 60), 'acabado o mês abre o ecrã do código', onde()); time.sleep(3); x = ecra(); foto('4-renovar'); diz('Renovar o acesso' in x and 'acabou' in x, 'diz «Renovar o acesso»', x)
    escreve(code); x = ecra(); foto('5-codigo-antigo'); diz(onde() == 'TvLoginActivity' and 'acabou' in x, 'o código antigo já não entra', x)
    abre(); diz(espera(lambda: onde() == 'TvLoginActivity'), 'ao reabrir continua a pedir o código', onde())
    tecla('BACK', 'BACK'); time.sleep(3); diz(onde() == '', 'Voltar duas vezes sai da app, sem mostrar o Início', onde())
    novo = api('inviteRenew', id=inv['id'])['code']; abre(); espera(lambda: onde() == 'TvLoginActivity'); time.sleep(3); escreve(novo)
    diz(espera(lambda: onde() == 'TvHomeActivity'), 'com o código novo volta a entrar', onde()); time.sleep(6); foto('6-de-volta'); diz(sessoes() == 'inuse', 'o convite volta a «em uso»', sessoes())
    e = adb('logcat', '-d', '-s', 'AndroidRuntime:E').decode('utf8', 'ignore'); diz('FATAL EXCEPTION' not in e, 'a app nunca fechou', e[-300:])
finally: srv.terminate(); open('rapido-convidado.txt', 'w').write('\n'.join(L) + '\n')
