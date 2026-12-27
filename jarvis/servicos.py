"""Rota local do Jarvis e Telegram opcional (desligado por padrão)."""
import json
import threading
import time
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import config
import nucleo


class Rota(BaseHTTPRequestHandler):
    """POST /jarvis {"texto": "..."} - aceita apenas este computador."""

    def do_POST(self):
        host = (self.headers.get("Host") or "").split(":")[0]
        # Host e Content-Type impedem que sites abertos no navegador acionem a rota
        if (self.path != "/jarvis" or host not in ("127.0.0.1", "localhost")
                or self.headers.get("Content-Type", "").split(";")[0] != "application/json"):
            return self.send_error(403)
        try:
            tamanho = min(int(self.headers.get("Content-Length", 0)), 10_000)
            texto = json.loads(self.rfile.read(tamanho))["texto"]
            saida = json.dumps({"resposta": nucleo.responder(texto)}).encode()
        except (ValueError, KeyError, TypeError, AttributeError):
            return self.send_error(400)
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(saida)

    def log_message(self, *args):
        pass  # sem console no .exe


def telegram(token, chat_id):
    """Só responde ao chat_id autorizado."""
    base = f"https://api.telegram.org/bot{token}"
    inicio, offset = time.time(), 0
    while True:
        try:
            with urllib.request.urlopen(f"{base}/getUpdates?timeout=30&offset={offset}", timeout=40) as r:
                novidades = json.load(r)["result"]
            for item in novidades:
                offset = item["update_id"] + 1
                msg = item.get("message", {})
                # ignora mensagens antigas e de outras pessoas
                if (str(msg.get("chat", {}).get("id")) == chat_id
                        and msg.get("date", 0) >= inicio and msg.get("text")):
                    dados = urllib.parse.urlencode(
                        {"chat_id": chat_id, "text": nucleo.responder(msg["text"])[:4000]}).encode()
                    urllib.request.urlopen(f"{base}/sendMessage", data=dados, timeout=15).close()
        except Exception:
            time.sleep(10)


def iniciar(avisar):
    cfg = config.carregar()
    porta = int(cfg.get("porta_local", 5005))
    try:
        servidor = ThreadingHTTPServer(("127.0.0.1", porta), Rota)
        threading.Thread(target=servidor.serve_forever, daemon=True).start()
        avisar(f"Jarvis local em http://127.0.0.1:{porta}/jarvis")
    except OSError as erro:
        avisar(f"Rota local não iniciou: {erro}")
    if cfg.get("telegram_ativo") and cfg.get("telegram_token") and cfg.get("telegram_chat_id"):
        threading.Thread(target=telegram, daemon=True,
                         args=(cfg["telegram_token"], str(cfg["telegram_chat_id"]))).start()
        avisar("Telegram ativado")
