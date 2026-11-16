import json
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import requests
from typesafe_sdk import Choice, Noul, Score, TypeSafeClient

PORTA = 8787
GROQ = "https://api.groq.com/openai/v1/chat/completions"
MODELO_TEXTO = "qwen/qwen3.8-27b"
PRECO_JEV = 0.042 / 1e6
MAX_CHAMADAS = 5000
TIPOS = {"noul": Noul, "choice": Choice, "score": Score}

cliente = TypeSafeClient()
chamadas, custo, trava = 0, 0.0, threading.Lock()


def decidir(body: dict) -> dict:
    global chamadas, custo
    with trava:
        if chamadas >= MAX_CHAMADAS:
            raise PermissionError("Teto de chamadas desta execução atingido. Reinicie o gateway para continuar.")
        chamadas += 1
    perguntas = {k: TIPOS[q["type"]](**q) for k, q in body["questions"].items()}
    t0 = time.perf_counter()
    resp = cliente.system_one(state=body["state"], questions=perguntas)
    ms = round((time.perf_counter() - t0) * 1000)
    gasto = resp.usage.input_tokens * PRECO_JEV
    with trava:
        custo += gasto
    return {"ok": True, "cached": False, "model": resp.model, "latency_ms": ms, "cost": gasto,
            "usage": resp.usage.model_dump(mode="json"),
            "answers": {k: a.model_dump(mode="json") for k, a in resp.answers.items()}}


class Rotas(BaseHTTPRequestHandler):
    def _json(self, status: int, obj: dict) -> None:
        dados = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(dados)))
        self.end_headers()
        self.wfile.write(dados)

    def do_GET(self):
        if self.path == "/v1/models":
            return self._json(200 if "GROQ_API_KEY" in os.environ else 503, {"data": []})
        if self.path in ("/healthz", "/v1/stats"):
            return self._json(200, {"ok": True, "calls": chamadas, "cost": round(custo, 6)})
        self._json(404, {"ok": False})

    def do_POST(self):
        try:
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
        except ValueError:
            return self._json(400, {"ok": False, "error": {"code": "bad_request", "message": "JSON inválido"}})
        if self.path == "/v1/decide":
            try:
                return self._json(200, decidir(body))
            except PermissionError as err:
                return self._json(429, {"ok": False, "error": {"code": "budget_exhausted", "message": str(err)}})
            except (KeyError, TypeError, ValueError) as err:
                return self._json(400, {"ok": False, "error": {"code": "bad_request", "message": f"pedido inválido: {err}"[:200]}})
            except Exception as err:
                print("[gateway] erro no Jev:", type(err).__name__, str(err)[:200])
                return self._json(502, {"ok": False, "error": {"code": "upstream_error", "message": "O Jev não respondeu desta vez. Tente de novo."}})
        if self.path == "/v1/chat/completions" and "GROQ_API_KEY" in os.environ:
            try:
                r = requests.post(GROQ, json={**body, "model": MODELO_TEXTO}, stream=True, timeout=120,
                                  headers={"Authorization": f"Bearer {os.environ['GROQ_API_KEY']}"})
            except requests.RequestException as err:
                return self._json(502, {"error": {"message": f"Groq indisponível: {type(err).__name__}"}})
            self.send_response(r.status_code)
            self.send_header("Content-Type", r.headers.get("Content-Type", "text/event-stream"))
            self.end_headers()
            for pedaco in r.iter_content(None):
                self.wfile.write(pedaco)
                self.wfile.flush()
            return None
        self._json(404, {"ok": False})

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    print(f"[gateway] Jev pelo typesafe-sdk em http://127.0.0.1:{PORTA} | textos pela Groq: {'sim' if 'GROQ_API_KEY' in os.environ else 'não (sem GROQ_API_KEY)'}")
    ThreadingHTTPServer(("127.0.0.1", PORTA), Rotas).serve_forever()
