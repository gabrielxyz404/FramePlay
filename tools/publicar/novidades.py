#!/usr/bin/env python3
"""Novidades que o aviso de versão nova mostra, lidas de novidades/<app>/<versão do VERSAO>.txt e postas (escondidas) no corpo da release.
Formato do ficheiro: uma linha por novidade, «língua: texto» (pt, en, es, fr, de), no máximo 3 por língua; linhas com # são notas.
Uso: novidades.py tv 2.6  (sem ficheiro ou sem linhas não escreve nada)
As mesmas linhas só se mostram uma vez: se a release anterior já as trazia (e ninguém mudou o ficheiro desde então), sai uma linha geral em vez delas.
A release anterior lê-se de corpo-<app>.txt (android.yml) ou da API do GitHub; sem resposta, saem as linhas do ficheiro."""
import hashlib, json, os, sys, urllib.request

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
LINGUAS = ("pt", "en", "es", "fr", "de")


def bloco(texto):
    conta, linhas = {}, []
    for linha in texto.splitlines():
        linha = linha.strip()
        lingua, _, resto = linha.partition(":")
        resto = resto.strip()
        if lingua not in LINGUAS or not resto or "-->" in resto:
            continue
        conta[lingua] = conta.get(lingua, 0) + 1
        if conta[lingua] <= 3:
            linhas.append(f"{lingua}: {resto}")
    return "<!-- novidades\n" + "\n".join(linhas) + "\n-->" if linhas else ""


GERAL = """pt: Correções e melhorias por dentro.
en: Fixes and improvements under the hood.
es: Correcciones y mejoras internas.
fr: Corrections et améliorations internes.
de: Fehlerbehebungen und interne Verbesserungen."""


def saida(texto, anterior):
    """as linhas do ficheiro, ou a linha geral se a release anterior (o corpo dela) já as mostrou. Fica escondida a marca do ficheiro, para a release seguinte também saber"""
    novo = bloco(texto)
    if not novo:
        return ""
    marca = "<!-- nov-id %s -->" % hashlib.sha256(novo.encode()).hexdigest()[:12]
    corpo = (anterior or "").replace("\r\n", "\n")
    ja = marca in corpo or novo in "\n".join(l.strip() for l in corpo.splitlines())
    return (bloco(GERAL) if ja else novo) + "\n" + marca


def corpo_anterior(app):
    try:
        with open("corpo-%s.txt" % app, encoding="utf-8") as h:
            return h.read()
    except OSError:
        pass
    repo = os.environ.get("GITHUB_REPOSITORY")
    if not repo:
        return ""
    try:
        with urllib.request.urlopen("https://api.github.com/repos/%s/releases/tags/%s" % (repo, app), timeout=15) as r:
            return json.load(r).get("body") or ""
    except Exception as e:
        print("novidades: sem a release anterior (%s)" % e, file=sys.stderr)
        return ""


if __name__ == "__main__":
    f = os.path.join(RAIZ, "novidades", sys.argv[1], sys.argv[2] + ".txt")
    if os.path.isfile(f):
        with open(f, encoding="utf-8") as h:
            s = saida(h.read(), corpo_anterior(sys.argv[1]))
        if s:
            print(s)
