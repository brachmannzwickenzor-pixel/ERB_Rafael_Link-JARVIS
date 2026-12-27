"""Configuração portátil: config.json fica ao lado do programa (vai junto no HD)."""
import json
import sys
from pathlib import Path

PASTA = Path(sys.executable if getattr(sys, "frozen", False) else __file__).resolve().parent
ARQUIVO = PASTA / "config.json"


def carregar():
    try:
        return json.loads(ARQUIVO.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return {}


def salvar(novos):
    """Atualiza apenas as chaves informadas, preservando as demais."""
    ARQUIVO.write_text(json.dumps({**carregar(), **novos}, indent=2), encoding="utf-8")
