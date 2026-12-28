#!/usr/bin/env python3
"""python3 tools/publicar/test_novidades.py"""
import novidades

assert novidades.bloco("# nota\npt: Um.\nen: One.\nxx: não\npt:\npt: Fecha --> já") == "<!-- novidades\npt: Um.\nen: One.\n-->"
assert novidades.bloco("pt: 1\npt: 2\npt: 3\npt: 4").count("pt:") == 3
assert novidades.bloco("# só notas\n") == ""
a, b = "pt: Um.\nen: One.", "pt: Dois.\nen: Two."
um = novidades.saida(a, "")
assert "pt: Um." in um and novidades.saida("# nada", um) == ""
dois = novidades.saida(a, "Versão 2.6\r\n" + um.replace("\n", "\r\n"))   # as mesmas linhas: não se repetem
assert "Um." not in dois and "pt: Correções" in dois
assert "Um." not in novidades.saida(a, dois)   # nem à terceira
assert "pt: Dois." in novidades.saida(b, dois)   # linhas novas: aparecem
assert "Um." not in novidades.saida(a, novidades.bloco(a))   # releases de antes da marca
print("ok")
