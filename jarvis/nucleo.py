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


ESTILOS = {
    "calmo": "Fale com calma e paciência.",
    "divertido": "Fale de forma leve e bem-humorada.",
    "direto": "Vá direto ao ponto, sem enrolação.",
}


def instrucoes(cfg, programador):
    partes = [
        "Você é o Jarvis. Responda em português do Brasil. Você não executa ações no computador.",
        ESTILOS.get(cfg.get("personalidade"), ESTILOS["calmo"]),
        "Acompanhe o tom e o jeito de escrever da pessoa. Se ela se contradisser, siga a ideia mais "
        "recente com gentileza, sem acusar. Não concorde com informação errada ou arriscada: avise com jeito.",
    ]
    if cfg.get("sobre_mim"):
        partes.append(f"Como a pessoa gosta de ser tratada: {cfg['sobre_mim'][:300]}")
    partes.append(
        "Você está no modo Jarvis Code, de programação. Ajude a criar apps e sites. Entregue código completo em blocos "
        "com três crases, diga o nome de cada arquivo e como rodar." if programador else "Seja breve.")
    return " ".join(partes)


def responder(texto, historico=None, programador=False):
    frase = normalizar(texto)
    comando = APELIDOS.get(frase, frase)
    if comando in comandos.ACOES:
        return comandos.executar(comando)
    if frase.startswith("abrir "):
        return apps.abrir(frase[6:])
    cfg = config.carregar()
    mensagens = [{"role": "system", "content": instrucoes(cfg, programador)}]
    mensagens += (historico or [])[-20:]  # as últimas mensagens da mesma conversa
    mensagens.append({"role": "user", "content": texto})
    modelo = (cfg.get("modelo_codigo", "qwen2.5-coder:7b") if programador
              else cfg.get("modelo", "llama3.2"))
    corpo = {"model": modelo, "messages": mensagens, "stream": False}
    pedido = urllib.request.Request(
        cfg.get("ollama_url", "http://127.0.0.1:11434") + "/api/chat",
        data=json.dumps(corpo).encode(), headers={"Content-Type": "application/json"})
    try:
        abrir = urllib.request.build_opener(urllib.request.ProxyHandler({})).open  # sem proxy
        with abrir(pedido, timeout=600) as resposta:
            return json.load(resposta)["message"]["content"].strip()
    except Exception as erro:
        return f"Ollama indisponível ({erro}). Abra o Ollama e rode: ollama pull {modelo}"
