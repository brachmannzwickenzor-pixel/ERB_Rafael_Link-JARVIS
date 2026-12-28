"""Configuração do app.

Fica em %APPDATA%\\ERBRafaelLink\\config.json (a loja não deixa gravar na pasta do programa).
Para levar no HD, crie um arquivo vazio chamado "modo-portatil.txt" ao lado do programa:
então o config.json passa a ficar ao lado dele. Senha e token ficam no cofre do Windows
(no modo portátil continuam no arquivo, porque o cofre não viaja entre PCs).
"""
import json
import os
import sys
from pathlib import Path

PASTA_PROGRAMA = Path(sys.executable if getattr(sys, "frozen", False) else __file__).resolve().parent
PORTATIL = (PASTA_PROGRAMA / "modo-portatil.txt").exists()
PASTA = PASTA_PROGRAMA if PORTATIL else Path(os.environ.get("APPDATA", PASTA_PROGRAMA)) / "ERBRafaelLink"
ARQUIVO = PASTA / "config.json"

# Dados que vão para o cofre do Windows em vez do arquivo
SEGREDOS = ("pin", "telegram_token")
SERVICO = "ERBRafaelLink"


def _cofre():
    """Devolve o módulo keyring, ou None se o cofre não estiver disponível."""
    if PORTATIL:
        return None
    try:
        import keyring
        return keyring
    except Exception:
        return None


def _ler_arquivo():
    try:
        return json.loads(ARQUIVO.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return {}


def carregar():
    dados = _ler_arquivo()
    cofre = _cofre()
    if cofre:
        for chave in SEGREDOS:
            try:
                valor = cofre.get_password(SERVICO, chave)
            except Exception:
                valor = None
            if valor:
                dados[chave] = valor
    return dados


def salvar(novos):
    """Atualiza só as chaves informadas. Segredos vão para o cofre quando possível."""
    dados = _ler_arquivo()
    cofre = _cofre()
    for chave, valor in novos.items():
        if cofre and chave in SEGREDOS:
            try:
                if valor:
                    cofre.set_password(SERVICO, chave, str(valor))
                else:
                    cofre.delete_password(SERVICO, chave)
                dados.pop(chave, None)  # não deixa cópia em texto no arquivo
                continue
            except Exception:
                pass  # cofre falhou: cai para o arquivo
        dados[chave] = valor
    PASTA.mkdir(parents=True, exist_ok=True)
    ARQUIVO.write_text(json.dumps(dados, indent=2), encoding="utf-8")
