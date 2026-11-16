import json
import os
import subprocess
import tempfile
import threading
import time
from http.server import ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace as NS

import requests
from typesafe_sdk import Choice, Noul

import gateway

SHOWCASE = Path(os.environ.get("JEV_SHOWCASE", Path.home() / "Documentos/Jev Showcase · 4 apps · prompts e código-fonte (24-09-2026)/2 · Código-fonte (para devs)/jev-showcase"))
vistas = []


class Resp:
    def __init__(self, obj):
        self.obj = obj

    def model_dump(self, mode):
        return self.obj


def falso(state, questions):
    out = {}
    for k, q in questions.items():
        vistas.append(q)
        if isinstance(q, Noul):
            out[k] = Resp({"type": "noul", "noul": 0.8})
        elif isinstance(q, Choice):
            ops = list(q.criteria)
            out[k] = Resp({"type": "choice", "choice": ops[0], "confidence": 0.5,
                           "probabilities": {o: (0.6 if i == 0 else 0.4 / (len(ops) - 1)) for i, o in enumerate(ops)}})
        else:
            n = len(q.criteria)
            out[k] = Resp({"type": "score", "score": 1.0, "confidence": 0.5, "legend": {str(i): str(c) for i, c in enumerate(q.criteria)},
                           "probabilities": {str(i): 1 / n for i in range(n)}})
    return NS(model="jev-teste", usage=NS(input_tokens=1000, model_dump=lambda mode: {"input_tokens": 1000}), answers=out)


gateway.cliente = NS(system_one=falso)
srv = ThreadingHTTPServer(("127.0.0.1", 8799), gateway.Rotas)
threading.Thread(target=srv.serve_forever, daemon=True).start()

r = requests.post("http://127.0.0.1:8799/v1/decide", json={"state": "x", "questions": {"q": {"type": "box"}}})
assert r.status_code == 400 and r.json()["ok"] is False
gateway.cliente = NS(system_one=lambda **k: 1 / 0)
r = requests.post("http://127.0.0.1:8799/v1/decide", json={"state": "x", "questions": {"q": {"type": "noul", "instructions": "ok?"}}})
assert r.status_code == 502 and r.json()["ok"] is False, "erro do Jev tem de chegar ao app como erro"
gateway.cliente = NS(system_one=falso)

env = {**os.environ, "JEV_GATEWAY_URL": "http://127.0.0.1:8799", "LOCAL_LLM_URL": "http://127.0.0.1:8799/v1", "PORT": "4199",
       "DATA_DIR": tempfile.mkdtemp()}
env.pop("GROQ_API_KEY", None)
node = subprocess.Popen(["node", str(SHOWCASE / "apps/estudio/server.mjs")], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
try:
    for _ in range(50):
        try:
            requests.get("http://127.0.0.1:4199/healthz", timeout=1)
            break
        except requests.RequestException:
            time.sleep(0.1)
    total = requests.get("http://127.0.0.1:4199/api/config").json()["total"]
    sse = requests.post("http://127.0.0.1:4199/api/decidir", json={"texto": "tenho uma hamburgueria chamada Brasa Rock, clima rock and roll"}).text
    eventos = [l.split(": ", 1)[1] for l in sse.splitlines() if l.startswith("event: ")]
    fim = json.loads([l for l in sse.splitlines() if l.startswith("data: ")][-1][6:])
    assert eventos.count("grupo") == 6 and "falha" not in eventos, eventos
    assert fim["n"] == total == len(vistas) and fim["erros"] == 0 and fim["custo"] > 0, fim
    assert requests.get("http://127.0.0.1:4199/api/local").json()["pronto"] is False
    print(f"TODOS OS TESTES PASSARAM: {total} perguntas do app convertidas para o typesafe-sdk, 6 grupos entregues")
finally:
    node.terminate()
