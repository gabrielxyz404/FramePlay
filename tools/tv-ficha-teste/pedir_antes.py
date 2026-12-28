#!/usr/bin/env python3
"""Prova (emulador Android TV): o ficheiro é pedido ao serviço ANTES de abrir o leitor, e o relatório de arranque não conta o tempo de um clique antigo.
Uso: pedir_antes.py APK SAIDA [APK_SEM_A_CORREÇÃO]   (com o mock.py a correr na porta 8300)"""
import sys, os, re, time
from comum import *
apk, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
FALHAS = []
def check(nome, ok, extra=''):
    linha = f"{'OK   ' if ok else 'FALHA'} {nome} {str(extra)[:400]}"
    print(linha, flush=True)
    open(f'{OUT}/pedir-antes.txt', 'a').write(linha + '\n')
    if not ok: FALHAS.append(nome)
    return ok
def pedidos(n0=0): return [x for x in mock_log() if x.get('api') == 'video'][n0:]
def adiantado(x): return x.get('range') == 'bytes=0-0'      # LinkCache pergunta só por um byte; o leitor pede o ficheiro
M = dict(id='tt1000001', type='movie', name='Runner')

prepara(apk)
# 1. a ficha aberta e ninguém carrega em nada: quando o addon mais lento responde (11 s), pede UMA fonte, a melhor (4K pronta)
n0 = len(pedidos())
assert lancar(OUT, M), 'a ficha não abriu'
time.sleep(16)
v = pedidos(n0); shot(OUT, '1-ficha')
check('ficha: pede só a melhor fonte, um byte, sem abrir o leitor', [x['q'] for x in v] == ['s=a1'] and adiantado(v[0]) and 'TvDetailActivity' in resumed(), v)

# 2. a janela aberta logo, antes de o último addon responder: a fonte com o foco é pedida; andar para outra pede essa
n0 = len(pedidos())
assert lancar(OUT, M, depois=0.5), 'a ficha não abriu'
key('DPAD_CENTER'); time.sleep(5); shot(OUT, '2-janela')
a = pedidos(n0)
check('janela: a melhor fonte é pedida antes do OK', any(x['q'] == 's=a1' and adiantado(x) for x in a) and all(adiantado(x) for x in a), a)
key('DPAD_RIGHT'); time.sleep(3); shot(OUT, '3-outra-fonte')
if len(pedidos(n0)) == len(a): key('DPAD_LEFT'); time.sleep(3)      # o emulador lento repete a tecla e vai parar à fonte por preparar, que nunca se pede: volta uma
b = pedidos(n0)[len(a):]
check('janela: parar noutra fonte pede essa', len(b) >= 1 and b[0]['q'] != 's=a1' and all(adiantado(x) for x in b), b)
check('janela: nunca pede fontes por preparar', all(x['q'] not in ('s=a3', 's=b3') for x in pedidos(n0)), [x['q'] for x in pedidos(n0)])
alvo = b[0]['q'] if b else None
key('DPAD_CENTER'); time.sleep(12); shot(OUT, '4-leitor')
c = [x for x in pedidos(n0)[len(a) + len(b):] if not adiantado(x)]
check('OK abre o leitor nessa fonte', 'PlayerActivity' in resumed() and bool(c) and all(x['q'] == alvo for x in c), (resumed(), c[:3]))

# 3. sair com HOME (o leitor é solto ao fim de 10 s) e voltar: a tela recria-se e o relatório não pode contar desde o clique de há mais de 30 s
def sair_e_voltar(nome):
    sh('shell', 'appops', 'set', PKG, 'PICTURE_IN_PICTURE', 'ignore'); time.sleep(1)      # o emulador abre a janela pequena ao sair e o leitor não chega a ser solto
    key('HOME'); time.sleep(20)
    antes = shs('logcat', '-d'); solto = 'leitor solto ao sair' in antes
    sh('logcat', '-c')
    sh('shell', 'monkey', '-p', PKG, '-c', 'android.intent.category.LEANBACK_LAUNCHER', '1'); time.sleep(18); shot(OUT, f'5-voltou-{nome}')
    lg = shs('logcat', '-d')
    open(f'{OUT}/logcat-{nome}.txt', 'w').write(antes + '\n=== volta ===\n' + lg)
    ok = check(f'{nome}: o leitor foi solto e reabriu', solto and 'recriada=true' in lg and 'PlayerActivity' in resumed(), (solto, 'recriada=true' in lg, resumed()))
    if not ok: print('\n'.join(l[:260] for l in (antes + lg).splitlines() if re.search(r'GFLIFE|ciclo:|leitor|fonte de|janela pequena|arranque', l))[-5000:], flush=True)
    return [int(x) / 1000 for x in re.findall(r'arranque lento \((\d+) ms\)', lg)]      # o corpo do relatório não vai para o logcat nas versões de teste; esta linha vai
tot = sair_e_voltar('volta')
check('volta: nenhum relatório com o tempo do clique antigo', not [x for x in tot if x > 30], tot)
if len(sys.argv) > 3:      # a mesma app sem a correção: tem de dar o relatório falso (prova de que o teste mede)
    prepara(sys.argv[3])
    assert lancar(OUT, M), 'a ficha não abriu'
    key('DPAD_CENTER'); time.sleep(4); key('DPAD_CENTER'); time.sleep(12)
    tot = sair_e_voltar('sem a correção')
    check('sem a correção: aparece o relatório falso', bool(tot) and max(tot) > 30, tot)
check('sem falhas fatais', not fatais(), fatais()[:2])
print(f'{len(FALHAS)} falhas')
sys.exit(1 if FALHAS else 0)
