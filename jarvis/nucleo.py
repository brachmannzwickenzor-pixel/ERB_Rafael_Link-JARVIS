"""Núcleo do Jarvis: comando direto não gasta LLM; o resto vai para o Ollama local."""
import json
import sys
import unicodedata
import urllib.request
from pathlib import Path

if not getattr(sys, "frozen", False):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "app"))

import apps  # noqa: E402
import comandos  # noqa: E402
import config  # noqa: E402

# Frases exatas: "como desligar o computador?" é pergunta, não ordem
APELIDOS = {
    "desligar": "desligar computador", "desligar o computador": "desligar computador",
    "reiniciar": "reiniciar computador", "reiniciar o computador": "reiniciar computador",
    "bloquear": "bloquear tela", "bloquear a tela": "bloquear tela",
    "pausar": "pausar musica", "pausar midia": "pausar musica", "pausar a musica": "pausar musica",
    "aumentar o volume": "aumentar volume", "diminuir o volume": "diminuir volume",
    "silenciar": "mutar",
}


def normalizar(texto):
    sem_acento = unicodedata.normalize("NFKD", texto.lower()).encode("ascii", "ignore").decode()
    return " ".join(sem_acento.strip(" .!").split())


def responder(texto, historico=None):
    frase = normalizar(texto)
    comando = APELIDOS.get(frase, frase)
    if comando in comandos.ACOES:
        return comandos.executar(comando)
    if frase.startswith("abrir "):
        return apps.abrir(frase[6:])
    cfg = config.carregar()
    sistema = ("Você é o Jarvis. Responda em português do Brasil, de forma curta. "
               "Você não executa ações no computador.")
    mensagens = [{"role": "system", "content": sistema}]
    mensagens += (historico or [])[-20:]  # as últimas mensagens da mesma conversa
    mensagens.append({"role": "user", "content": texto})
    corpo = {"model": cfg.get("modelo", "llama3.2"), "messages": mensagens, "stream": False}
    pedido = urllib.request.Request(
        cfg.get("ollama_url", "http://127.0.0.1:11434") + "/api/chat",
        data=json.dumps(corpo).encode(), headers={"Content-Type": "application/json"})
    try:
        abrir = urllib.request.build_opener(urllib.request.ProxyHandler({})).open  # sem proxy
        with abrir(pedido, timeout=180) as resposta:
            return json.load(resposta)["message"]["content"].strip()
    except Exception as erro:
        return f"Ollama indisponível ({erro}). Verifique se está aberto e se o modelo foi baixado."
