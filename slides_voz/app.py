"""Slides que escutam: o Chrome transcreve a fala, o Jev julga pelo typesafe-sdk e o código decide.

    export TYPESAFE_API_KEY=...   # GROQ_API_KEY é opcional: plano B se o reconhecimento do Chrome falhar
    python app.py                 # e abra http://localhost:4120 no Chrome
"""
import json
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import requests
from typesafe_sdk import TypeSafeClient

import perguntas
import regras

AQUI = Path(__file__).parent
PORTA = 4120
PRECO_JEV = 0.042 / 1e6  # US$ por token de entrada; a saída é grátis
GROQ = "https://api.groq.com/openai/v1/audio/transcriptions"

cliente = None
trava = threading.Lock()


def ler_slides(md: str) -> list[dict]:
    """`# título` abre um slide, `- texto` é um tópico, um bloco entre ``` é código e qualquer outra linha vira o subtítulo."""
    slides, dentro = [], False
    for bruta in md.splitlines():
        linha = bruta.strip()
        if slides and linha.startswith("```"):
            dentro = not dentro  # abre ou fecha um bloco de código
        elif dentro:
            slides[-1].setdefault("codigo", []).append(bruta.rstrip())  # a linha vai como está, com a indentação
        elif linha.startswith("# "):
            slides.append({"titulo": linha[2:].strip(), "subtitulo": "", "topicos": []})
        elif slides and linha.startswith("- "):
            slides[-1]["topicos"].append(linha[2:].strip())
        elif slides and linha:
            slides[-1]["subtitulo"] = f'{slides[-1]["subtitulo"]} {linha}'.strip()
    return slides


def novo_estado(md: str) -> dict:
    slides = ler_slides(md)
    return {"slides": slides, "atual": 0, "feitos": [set() for _ in slides], "palavras": [], "inicio": 0,
            "raio_x": None, "erro": None, "chamadas": 0, "custo": 0.0}


estado = novo_estado((AQUI / "slides.md").read_text(encoding="utf-8"))


def perguntar(state: dict, questions: dict) -> tuple[dict, dict]:
    """Uma chamada ao Jev. Devolve {pergunta: número} e os dados da chamada."""
    global cliente
    cliente = cliente or TypeSafeClient()  # lê a TYPESAFE_API_KEY do ambiente
    t0 = time.perf_counter()
    resp = cliente.system_one(state=state, questions=questions)
    notas = {k: a.score for k, a in resp.scores.items()} | {k: a.noul for k, a in resp.nouls.items()}
    return notas, {"ms": round((time.perf_counter() - t0) * 1000), "tokens": resp.usage.input_tokens or 0,
                   "modelo": resp.model}


def ouvir(finais: list[str], provisoria: str) -> None:
    """Junta a fala nova, pergunta ao Jev sobre o slide atual e aplica as regras."""
    with trava:
        for frase in finais:
            estado["palavras"] += frase.split()
        ditas = estado["palavras"] + provisoria.split()
        n, slides = estado["atual"], estado["slides"]
        slide, proximo = slides[n], (slides[n + 1] if n + 1 < len(slides) else None)
        fala = " ".join(ditas[estado["inicio"]:])
        state, questions = perguntas.montar(slide, proximo, estado["feitos"][n], fala)
        if not fala or not questions:
            return
        try:
            notas, meta = perguntar(state, questions)
        except Exception as err:  # falha da API vira aviso na tela, nunca um "não"
            estado["erro"] = f"O Jev não respondeu agora ({type(err).__name__}). Continue falando ou use as setas."
            return
        custo = meta["tokens"] * PRECO_JEV
        estado.update(erro=None, chamadas=estado["chamadas"] + 1, custo=estado["custo"] + custo)
        itens = []
        for k, v in notas.items():
            topico = k.startswith("t")
            rotulo = (slide["topicos"][int(k[1:])] if topico else
                      f'Já está no assunto de "{proximo["titulo"]}"?' if k == "assunto" else "Pediu para passar o slide?")
            itens.append({"rotulo": rotulo, "valor": v, "maximo": 4 if topico else 1,
                          "limiar": perguntas.LIMIAR_TOPICO if topico else perguntas.LIMIAR_AVANCO})
        estado["raio_x"] = {**meta, "custo": custo, "slide": slide["titulo"], "itens": itens}
        regras.aplicar(estado, notas, len(ditas))


def foto() -> dict:
    return {k: v for k, v in estado.items() if k != "palavras"} | {
        "feitos": [sorted(f) for f in estado["feitos"]],
        "fala": " ".join(estado["palavras"][estado["inicio"]:])[-400:],
        "groq": bool(os.environ.get("GROQ_API_KEY"))}


def transcrever(audio: bytes, tipo: str) -> str:
    """Plano B: o trecho gravado pelo navegador vai para o Whisper da Groq."""
    n = estado["atual"]
    # o texto do slide atual e do próximo ensina ao Whisper como se escrevem os termos em inglês (Noul, Choice, Score...)
    vocabulario = " ".join(f'{s["titulo"]}. {" ".join(s["topicos"])}' for s in estado["slides"][n:n + 2])[:600]
    r = requests.post(GROQ, headers={"Authorization": f"Bearer {os.environ['GROQ_API_KEY']}"}, timeout=30,
                      files={"file": ("fala.webm", audio, tipo)},
                      data={"model": "whisper-large-v3-turbo", "language": "pt", "prompt": vocabulario})
    r.raise_for_status()
    return r.json()["text"].strip()


class Rotas(BaseHTTPRequestHandler):
    def _responder(self, status: int, corpo: bytes, tipo: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    def _json(self, status: int, obj: dict) -> None:
        self._responder(status, json.dumps(obj, ensure_ascii=False).encode(), "application/json; charset=utf-8")

    def do_GET(self):
        if self.path == "/":
            return self._responder(200, (AQUI / "index.html").read_bytes(), "text/html; charset=utf-8")
        if self.path == "/api/estado":
            return self._json(200, foto())
        self._json(404, {"erro": "não encontrado"})

    def do_POST(self):
        tamanho = int(self.headers.get("Content-Length") or 0)
        if tamanho > 10_000_000:
            return self._json(413, {"erro": "pedido grande demais"})
        corpo = self.rfile.read(tamanho)
        if self.path == "/api/transcrever":
            if not os.environ.get("GROQ_API_KEY"):
                return self._json(503, {"erro": "sem GROQ_API_KEY no terminal do servidor"})
            try:
                return self._json(200, {"texto": transcrever(corpo, self.headers.get("Content-Type", "audio/webm"))})
            except (requests.RequestException, KeyError, ValueError) as err:
                return self._json(502, {"erro": f"a Groq não transcreveu ({type(err).__name__})"})
        try:
            dados = json.loads(corpo or b"{}")
        except ValueError:
            dados = None
        if not isinstance(dados, dict):
            return self._json(400, {"erro": "JSON inválido"})
        if self.path == "/api/fala":
            finais, provisoria = dados.get("finais", []), dados.get("provisoria", "")
            if not (isinstance(finais, list) and all(isinstance(f, str) for f in finais) and isinstance(provisoria, str)):
                return self._json(400, {"erro": "fala inválida"})
            ouvir([f[:2000] for f in finais], provisoria[:2000])
        elif self.path == "/api/ir" and isinstance(dados.get("slide"), int):
            with trava:
                regras.ir_para(estado, dados["slide"])
        elif self.path == "/api/reiniciar":  # relê o slides.md, então dá para editar os slides sem reiniciar o servidor
            with trava:
                estado.update(novo_estado((AQUI / "slides.md").read_text(encoding="utf-8")))
        else:
            return self._json(404, {"erro": "não encontrado"})
        self._json(200, foto())

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    if not os.environ.get("TYPESAFE_API_KEY"):
        raise SystemExit("Falta no terminal: export TYPESAFE_API_KEY=...")
    print(f"Slides que escutam em http://localhost:{PORTA} (abra no Chrome). Plano B pela Groq: "
          + ("ligado" if os.environ.get("GROQ_API_KEY") else "desligado, sem GROQ_API_KEY"))
    ThreadingHTTPServer(("127.0.0.1", PORTA), Rotas).serve_forever()
