"""Histórico de conversas, salvo só neste computador."""
import json
import time

import config

ARQUIVO = config.PASTA / "conversas.json"


def carregar():
    try:
        return json.loads(ARQUIVO.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []


def salvar(lista):
    config.PASTA.mkdir(parents=True, exist_ok=True)
    ARQUIVO.write_text(json.dumps(lista, ensure_ascii=False), encoding="utf-8")


def nova():
    return {"id": time.time_ns(), "titulo": "Nova conversa", "mensagens": []}
