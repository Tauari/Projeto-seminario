"""Testes sem chave e sem internet: o Jev falso só procura palavras.   python test_slides.py"""
import json
import re
import threading
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

import app
import perguntas
import regras

MD = """# Capa
subtítulo da capa

# Problema
- trocar slide parando a fala
- esquecer um ponto

# Biblioteca
- cliente oficial em Python

# Fim
obrigado
"""


def _palavras(texto: str) -> set[str]:
    return {p for p in re.findall(r"\w+", texto.lower()) if len(p) > 4}


def jev_falso(state: dict, questions: dict) -> tuple[dict, dict]:
    """Tópico falado se a fala tem uma palavra dele; assunto novo se o fim da fala cita o próximo título;
    pedido se o fim da fala diz "próximo slide"."""
    notas = {}
    for k, q in questions.items():
        aspas = re.findall(r'"([^"]+)"', q.instructions)
        if k == "assunto":
            notas[k] = 0.9 if _palavras(aspas[0]) & _palavras(state["fim_da_fala"]) else 0.1
        elif k == "pedido":
            notas[k] = 0.9 if "próximo slide" in state["fim_da_fala"] else 0.05
        else:
            notas[k] = 3.0 if _palavras(aspas[-1]) & _palavras(state["fala_neste_slide"]) else 0.2
    return notas, {"ms": 1, "tokens": 100, "modelo": "jev-falso"}


def test_ler_slides():
    s = app.ler_slides(MD)
    assert [x["titulo"] for x in s] == ["Capa", "Problema", "Biblioteca", "Fim"]
    assert s[0] == {"titulo": "Capa", "subtitulo": "subtítulo da capa", "topicos": []}
    assert s[1]["topicos"] == ["trocar slide parando a fala", "esquecer um ponto"]
    # dentro do bloco ``` nada vira título ou tópico, e a indentação fica
    assert app.ler_slides("# Código\n```python\n# comentário\n- lista\n    recuo\n```\n- tópico") == [
        {"titulo": "Código", "subtitulo": "", "topicos": ["tópico"], "codigo": ["# comentário", "- lista", "    recuo"]}]


def test_montar_pergunta_so_o_que_falta():
    s = app.ler_slides(MD)
    state, qs = perguntas.montar(s[1], s[2], {0}, " ".join(f"p{i}" for i in range(60)))
    assert set(qs) == {"t1", "assunto", "pedido"}
    assert len(state["fim_da_fala"].split()) == perguntas.PALAVRAS_FIM
    state, qs = perguntas.montar(s[0], s[1], set(), "bom dia")
    assert set(qs) == {"assunto", "pedido"} and set(state) == {"transcricao", "fim_da_fala"}  # capa sem tópicos
    state, qs = perguntas.montar(s[2], None, set(), "bom dia")
    assert set(qs) == {"t0"} and set(state) == {"transcricao", "fala_neste_slide"}  # o último slide não troca


def test_aplicar():
    e = app.novo_estado(MD)
    e["palavras"] = "um dois três".split()
    regras.ir_para(e, 1, 0)
    regras.aplicar(e, {"t0": 2.0, "t1": 1.4, "assunto": 0.69, "pedido": 0.1}, 3)
    assert e["feitos"][1] == {0} and e["atual"] == 1
    regras.aplicar(e, {"assunto": 0.7}, 3)
    assert e["atual"] == 2 and e["inicio"] == 0  # o trecho que provocou a troca vai junto
    regras.aplicar(e, {"pedido": 0.9}, 7)  # 4 palavras do pedido ainda estão chegando do Chrome
    assert e["atual"] == 3 and e["inicio"] == 7  # o slide novo não ouve o pedido
    regras.aplicar(e, {"assunto": 0.99, "pedido": 0.99}, 9)
    assert e["atual"] == 3  # não passa do último
    regras.ir_para(e, 1)
    assert e["atual"] == 1 and e["inicio"] == 3 and e["feitos"][1] == {0}  # na mão: ouve a partir de agora


def test_servidor_com_jev_falso():
    app.estado.update(app.novo_estado(MD))
    app.perguntar = jev_falso
    srv = ThreadingHTTPServer(("127.0.0.1", 0), app.Rotas)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"

    def post(caminho, corpo):
        req = urllib.request.Request(base + caminho, json.dumps(corpo).encode(), {"Content-Type": "application/json"})
        with urllib.request.urlopen(req) as r:
            return json.load(r)

    def quebrado(*_):
        raise RuntimeError("fora do ar")

    try:
        assert post("/api/fala", {"finais": ["bom dia pessoal"], "provisoria": ""})["atual"] == 0
        e = post("/api/fala", {"finais": [], "provisoria": "o problema é trocar slide sem parar"})
        assert e["atual"] == 1 and e["raio_x"]["itens"][0]["rotulo"].startswith("Já está no assunto")
        e = post("/api/fala", {"finais": ["o problema é trocar slide sem parar"], "provisoria": ""})
        assert e["atual"] == 1 and e["feitos"][1] == [0]
        # pedido por voz: troca uma vez só, mesmo quando a frase do pedido termina de chegar como final
        assert post("/api/fala", {"finais": [], "provisoria": "agora vamos para o próximo slide"})["atual"] == 2
        e = post("/api/fala", {"finais": ["agora vamos para o próximo slide"], "provisoria": ""})
        assert e["atual"] == 2 and e["fala"] == ""
        app.perguntar = quebrado
        e = post("/api/fala", {"finais": ["cliente oficial"], "provisoria": ""})
        assert e["erro"] and e["feitos"][2] == []  # falha da API não vira resposta
        assert post("/api/ir", {"slide": 0})["atual"] == 0
        try:
            post("/api/fala", {"finais": "não é lista"})
            raise AssertionError("aceitou fala inválida")
        except urllib.error.HTTPError as err:
            assert err.code == 400
        with urllib.request.urlopen(base + "/") as r:
            assert "Slides que escutam" in r.read().decode()
    finally:
        srv.shutdown()


if __name__ == "__main__":
    for nome, teste in list(globals().items()):
        if nome.startswith("test_"):
            teste()
            print("ok", nome)
