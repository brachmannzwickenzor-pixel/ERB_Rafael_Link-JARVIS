"""Botão "Conectar Telegram": a pessoa só cola o token e toca em Iniciar no bot."""
import json
import secrets
import threading
import time
import urllib.parse
import urllib.request
import webbrowser

import customtkinter as ctk

import config
import servicos


def api(token, metodo, **dados):
    url = f"https://api.telegram.org/bot{token}/{metodo}"
    with urllib.request.urlopen(url, urllib.parse.urlencode(dados).encode(), timeout=20) as resposta:
        return json.load(resposta)["result"]


def parear(token, app):
    """Descobre o chat_id sozinho; o código impede que um estranho se conecte."""
    avisar = lambda texto: app.eventos.put(("log", texto))
    try:
        nome = api(token, "getMe")["username"]
        codigo = str(secrets.randbelow(900000) + 100000)
        link = f"https://t.me/{nome}?start={codigo}"
        avisar(f"Toque em Iniciar no Telegram. Se não abrir, envie ao @{nome}: {codigo}")
        webbrowser.open(link)
        fim, offset = time.time() + 120, 0
        while time.time() < fim:
            for item in api(token, "getUpdates", offset=offset, timeout=10):
                offset = item["update_id"] + 1
                msg = item.get("message", {})
                if msg.get("text") in (codigo, f"/start {codigo}"):
                    chat = str(msg["chat"]["id"])
                    api(token, "getUpdates", offset=offset)  # marca como lida
                    config.salvar({"telegram_ativo": True, "telegram_token": token,
                                   "telegram_chat_id": chat})
                    api(token, "sendMessage", chat_id=chat, text="PC conectado.")
                    threading.Thread(target=servicos.telegram, args=(token, chat), daemon=True).start()
                    avisar("Telegram conectado.")
                    return
        avisar("Tempo esgotado. Clique em Conectar Telegram de novo.")
    except Exception as erro:
        # a mensagem não inclui a URL, para o token não aparecer na tela
        avisar(f"Não foi possível conectar ao Telegram ({type(erro).__name__}). Confira o token.")


def abrir(app):
    if config.carregar().get("telegram_ativo"):
        config.salvar({"telegram_ativo": False})
        app.registrar("Telegram desligado. Feche e abra o app para conectar de novo.")
        return
    token = ctk.CTkInputDialog(title="Conectar Telegram",
                               text="Cole o token que o @BotFather enviou:").get_input()
    if token and token.strip():
        threading.Thread(target=parear, args=(token.strip(), app), daemon=True).start()
