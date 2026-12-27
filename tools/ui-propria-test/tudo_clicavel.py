"""Carrega em TUDO o que se pode carregar, em cada página e em cada aparelho (telemóvel, tablet, Mac, PC): cada botão, ligação, capa e campo, e também o que aparece depois (menus, folhas, janelas).
Para cada um: está mesmo à vista e por cima (não tapado), o clique faz alguma coisa, dois toques rápidos não partem nada, a página nunca fica vazia, não há erros e dá para voltar.
Uso: ENGINE=chromium|webkit PERFIS="phone tablet mac pc" BASE=http://localhost:8099 python3 tudo_clicavel.py. Só dados simulados."""
import os, sys, time
from playwright.sync_api import sync_playwright
from common import new_ctx, collect_errors, BASE, PROFILES
ENGINE = os.environ.get("ENGINE", "chromium"); EXE = os.environ.get("CHROME_EXE", ""); MAX = int(os.environ.get("MAX", "2")); LIM = float(os.environ.get("LIMITE", "1500")); maus = []; feitos = 0
PROFILES["tablet"] = dict(PROFILES["phone"], viewport={"width": 1280, "height": 800}); PROFILES["pc"] = dict(PROFILES["mac"], viewport={"width": 1707, "height": 960}, user_agent=PROFILES["mac"]["user_agent"].replace("/mac/", "/windows/").replace("Macintosh; Intel Mac OS X 10_15_7", "Windows NT 10.0; Win64; x64"))
AUTH = "if(location.protocol!=='about:'&&!sessionStorage.getItem('t')){sessionStorage.setItem('t','1');localStorage.setItem('fp.auth2', JSON.stringify({key:'fake-auth-key',email:'tester@example.com'}));localStorage.setItem('fp.auth', JSON.stringify({key:'fake-auth-key',email:'tester@example.com'}))}window.open=function(u){(window.__fora=window.__fora||[]).push(String(u));return null};window.alert=window.confirm=function(){return true};"
ROTAS = os.environ.get("ROTAS", "#/ #/servico/netflix #/servico/disney #/servico/cinemateca #/detail/movie/tt0816692 #/detail/series/tt0944947 #/search #/search?search=inter #/library #/addons #/settings #/perfis #/trailers #/convites").split()
# assinatura estável de cada peça: o mesmo tipo de botão conta uma vez (MAX vezes, para apanhar o primeiro e outro)
LISTA = """(MAX)=>{var S='a[href],button,input,select,textarea,[role=button],[role=tab],[role=menuitem],[role=switch],[role=option],[tabindex]:not([tabindex="-1"]),summary,label[for]',n={},o=[];
 var tampa=[].filter.call(document.querySelectorAll('[role=dialog],.fp-sheet,.fp-menu:not([hidden])'),e=>e.getBoundingClientRect().width).pop();
 document.querySelectorAll(S).forEach(function(e,i){var r=e.getBoundingClientRect(),c=getComputedStyle(e);if(r.width<2||r.height<2||c.visibility==='hidden'||c.pointerEvents==='none'||e.disabled||e.getAttribute('aria-disabled')==='true'||e.closest('[hidden],[aria-hidden=true],[inert]'))return;
  if(tampa&&!tampa.contains(e))return;var k=(e.getAttribute('data-fp')||'')+'|'+e.tagName+'|'+String(e.className.baseVal===undefined?e.className:'').replace(/\\b(is-|img-|fp-vis|no-img)\\S*/g,'').trim().replace(/\\s+/g,'.');n[k]=(n[k]||0)+1;if(n[k]<=MAX)o.push({k:k,n:n[k]-1,t:(e.getAttribute('aria-label')||e.textContent||e.placeholder||'').trim().slice(0,30)})});return o}"""
ACHA = """([k,n])=>{var S='a[href],button,input,select,textarea,[role=button],[role=tab],[role=menuitem],[role=switch],[role=option],[tabindex]:not([tabindex="-1"]),summary,label[for]',c=0;
 var tampa=[].filter.call(document.querySelectorAll('[role=dialog],.fp-sheet,.fp-menu:not([hidden])'),e=>e.getBoundingClientRect().width).pop();
 for(var e of document.querySelectorAll(S)){var r=e.getBoundingClientRect(),s=getComputedStyle(e);if(r.width<2||r.height<2||s.visibility==='hidden'||s.pointerEvents==='none'||e.disabled||e.getAttribute('aria-disabled')==='true'||e.closest('[hidden],[aria-hidden=true],[inert]'))continue;if(tampa&&!tampa.contains(e))continue;
  var q=(e.getAttribute('data-fp')||'')+'|'+e.tagName+'|'+String(e.className.baseVal===undefined?e.className:'').replace(/\\b(is-|img-|fp-vis|no-img)\\S*/g,'').trim().replace(/\\s+/g,'.');if(q===k&&c++===n){window.__alvo=e;e.scrollIntoView({block:'center',inline:'center'});return true}}return false}"""
ONDE = """()=>{var e=window.__alvo;if(!e||!e.isConnected)return null;var r=e.getBoundingClientRect(),x=Math.min(innerWidth-2,Math.max(1,r.left+r.width/2)),y=Math.min(innerHeight-2,Math.max(1,r.top+r.height/2)),t=document.elementFromPoint(x,y);
 return {x:x,y:y,ok:!!t&&(t===e||e.contains(t)||t.contains(e)&&t.closest('label,button,a')===e.closest('label,button,a')),por:t?t.tagName+'.'+String(t.className.baseVal===undefined?t.className:'').slice(0,60):'nada',fora:r.right<0||r.left>innerWidth||r.bottom<0||r.top>innerHeight}}"""
ESTADO = "()=>{var v=document.body,a=document.activeElement;var h=0,s=document.body.innerHTML.replace(/style=\"[^\"]*\"|fp-vis|is-kbd/g,'');for(var i=0;i<s.length;i+=3)h=(h*31+s.charCodeAt(i))|0;return [location.hash,h,(window.__native||[]).length,(window.__fora||[]).length,Math.round(scrollY/40),a&&a!==v&&/INPUT|SELECT|TEXTAREA/.test(a.tagName)?'escrever':'',history.length,[].reduce.call(document.querySelectorAll('*'),(z,e)=>z+(e.scrollLeft>0?Math.round(e.scrollLeft/20):0),0)].join('~')}"
CHEIA = "()=>{var v=document.querySelector('#view')||document.body;return (v.innerText||'').trim().length>0||!!document.querySelector('img,iframe')}"
IGNORA = ("ERR_", "Failed to load", "localStorage", "insecure", "youtube", "Permissions policy", "ResizeObserver", "accounts.google", "gsi", "access control checks")
def mau(perf, rota, peca, q, info=""):
    m = f"{perf} {rota} «{peca['t']}» [{peca['k'][:70]}]: {q}"; print("FALHA", m, str(info)[:260], flush=True); maus.append(m)
def corre(p, perf):
    global feitos
    b = getattr(p, ENGINE).launch(**(dict(executable_path=EXE, args=["--no-sandbox"]) if EXE and ENGINE == "chromium" else {})); toque = perf in ("phone", "tablet"); t0 = time.time(); vistos = {}
    def nova(rota):
        ctx, st = new_ctx(b, "mac" if perf == "pc" else perf) if perf != "pc" else new_ctx(b, "pc"); ctx.add_init_script(AUTH); pg = ctx.new_page(); errs = []; collect_errors(pg, errs); pg.set_default_timeout(8000)
        return ctx, pg, errs
    def abre(pg, rota):
        pg.goto("about:blank"); pg.goto(BASE + "/ui/index.html#/"); pg.wait_for_timeout(600)
        if rota != "#/": pg.evaluate("h=>{location.hash=h}", rota); pg.wait_for_timeout(300)
        pg.wait_for_timeout(1200)
        for _ in range(8):
            if pg.evaluate(CHEIA): break
            pg.wait_for_timeout(300)
    def carrega(pg, x, y): (pg.touchscreen.tap if toque else pg.mouse.click)(x, y)
    def limpos(errs): return [e for e in errs if not any(i in str(e) for i in IGNORA)]
    for rota in ROTAS:
        ctx, pg, errs = nova(rota); abre(pg, rota); fila = [([], x) for x in pg.evaluate(LISTA, MAX)]; print(f"-- {perf} {rota}: {len(fila)} peças ({time.time() - t0:.0f} s)", flush=True)
        if len(fila) < 2: print("FALHA", perf, rota, "página sem nada para carregar"); maus.append(perf + rota)
        jafeito = set()
        while fila:
            if time.time() - t0 > LIM: print(f"-- {perf}: tempo esgotado em {rota}, ficaram {len(fila)}", flush=True); fila = []; break
            antes, peca = fila.pop(0); chave = (peca["k"], peca["n"], len(antes))
            if chave in jafeito or (antes and vistos.get((peca["k"], peca["n"]))): continue
            jafeito.add(chave); vistos[(peca["k"], peca["n"])] = 1; feitos += 1
            try:
                del errs[:]; abre(pg, rota); bom = True
                for a in antes:
                    if not pg.evaluate(ACHA, [a["k"], a["n"]]): bom = False; break
                    pg.wait_for_timeout(150); o = pg.evaluate(ONDE); carrega(pg, o["x"], o["y"]); pg.wait_for_timeout(900)
                if not bom or not pg.evaluate(ACHA, [peca["k"], peca["n"]]): continue   # peça que não volta a aparecer igual (rotação, «já visto»)
                pg.wait_for_timeout(250); o = pg.evaluate(ONDE)
                if not o: continue
                if not o["ok"]:
                    pg.wait_for_timeout(700); pg.evaluate(ACHA, [peca["k"], peca["n"]]); pg.wait_for_timeout(200); o = pg.evaluate(ONDE) or o
                    if not o["ok"]: mau(perf, rota, peca, "tapado ou fora do ecrã", o); continue
                quietos = [pg.evaluate(ESTADO)]; pg.wait_for_timeout(350); quietos.append(pg.evaluate(ESTADO)); h0 = pg.evaluate("location.hash"); ativo = pg.evaluate("(()=>{var e=window.__alvo;return /is-active|is-on|is-sel/.test(e.className)||e.getAttribute('aria-selected')==='true'||e.getAttribute('aria-pressed')==='true'||e.getAttribute('aria-current')||e.tagName==='INPUT'&&document.activeElement===e||(e.tagName==='A'&&e.getAttribute('href')===location.hash)||/fp-top-home|fp-ini-logo/.test(e.className)&&location.hash==='#/'})()")
                carrega(pg, o["x"], o["y"]); pg.wait_for_timeout(120); meio = pg.evaluate(ESTADO); pg.wait_for_timeout(900); fim = pg.evaluate(ESTADO)
                if fim == quietos[1] and meio == quietos[1] and not ativo and not any(z in peca["k"] for z in ("fp-top-fs", "surpresa-outra")): mau(perf, rota, peca, "o clique não faz nada")
                if not pg.evaluate(CHEIA): mau(perf, rota, peca, "a página ficou vazia")
                e = limpos(errs)
                if e: mau(perf, rota, peca, "erro de JavaScript", e[:2])
                if len(antes) < 1 and pg.evaluate("location.hash") == h0: fila += [(antes + [peca], x) for x in pg.evaluate(LISTA, 1) if (x["k"], x["n"]) not in jafeito and not vistos.get((x["k"], x["n"]))]
                volta = "back" in peca["k"]; h1 = pg.evaluate("location.hash")
                if volta and h1 not in ("#/", ""): mau(perf, rota, peca, "o Voltar não foi à página de antes", h1)
                if h1 != h0 and h0 and not volta and h1.split("?")[0] != h0.split("?")[0]:
                    pg.go_back(); pg.wait_for_timeout(900)
                    if pg.evaluate("location.hash") != h0 and "logout" not in peca["k"] and "perfil" not in peca["k"]: mau(perf, rota, peca, "o Voltar não chegou à página de antes", [h0, pg.evaluate("location.hash")])
                    if not pg.evaluate(CHEIA): mau(perf, rota, peca, "vazia depois de voltar")
                # três toques muito seguidos no mesmo sítio
                del errs[:]; abre(pg, rota)
                for a in antes:
                    if pg.evaluate(ACHA, [a["k"], a["n"]]): pg.wait_for_timeout(120); q = pg.evaluate(ONDE); carrega(pg, q["x"], q["y"]); pg.wait_for_timeout(800)
                if pg.evaluate(ACHA, [peca["k"], peca["n"]]):
                    pg.wait_for_timeout(200); o = pg.evaluate(ONDE); hl = pg.evaluate("history.length")
                    if o:
                        for _ in range(3): carrega(pg, o["x"], o["y"]); pg.wait_for_timeout(40)
                        pg.wait_for_timeout(1100); e = limpos(errs)
                        if e: mau(perf, rota, peca, "erro com três toques seguidos", e[:2])
                        if not pg.evaluate(CHEIA): mau(perf, rota, peca, "vazia com três toques seguidos")
                        if pg.evaluate("history.length") - hl > 1: mau(perf, rota, peca, "três toques abriram mais de uma página", [pg.evaluate("history.length") - hl, pg.evaluate("location.hash")])
                        if pg.evaluate("[].filter.call(document.querySelectorAll('[role=dialog],.fp-sheet'),function(e){return !e.parentElement.closest('[role=dialog],.fp-sheet')&&!/is-clos|is-out/.test(e.className)&&e.getBoundingClientRect().width}).length") > 1: mau(perf, rota, peca, "duas janelas abertas ao mesmo tempo", pg.evaluate("[].map.call(document.querySelectorAll('[role=dialog],.fp-sheet'),e=>e.className).join(' ; ')"))
            except Exception as x:
                print("  (repetir)", perf, rota, peca["k"][:60], repr(x)[:160], flush=True)
                try: ctx.close()
                except Exception: pass
                ctx, pg, errs = nova(rota)
        ctx.close()
    b.close()
with sync_playwright() as p:
    for a in os.environ.get("PERFIS", "phone tablet mac pc").split(): corre(p, a)
print(f"peças carregadas: {feitos}"); print("FALHAS:", len(maus)); sys.exit(1 if maus else 0)
