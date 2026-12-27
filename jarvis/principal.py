"""Aplicativo completo: cliente Rafael Link + painel do Jarvis."""
import json
import threading
from pathlib import Path

import customtkinter as ctk

import nucleo  # também coloca a pasta app no caminho de importação
import servicos
import conectar_telegram
import config
import voz
from app import App


def preparar_config():
    """Na primeira execução, completa o config.json com os padrões do Jarvis."""
    base = Path(__file__).resolve().parent / "config.example.json"
    atual = config.carregar()
    padrao = json.loads(base.read_text(encoding="utf-8"))
    config.salvar({k: v for k, v in padrao.items() if k not in atual})


def main():
    preparar_config()
    janela = ctk.CTk()
    app = App(janela)
    janela.title("ERB Rafael Link + Jarvis")
    app.ao_perguntar = nucleo.responder  # perguntas vindas da Alexa

    barra = ctk.CTkFrame(janela, fg_color="transparent")
    barra.pack(fill="x", padx=24, pady=(0, 16), before=app.log)
    entrada = ctk.CTkEntry(barra, placeholder_text="Pergunte ao Jarvis", height=40)
    entrada.pack(side="left", fill="x", expand=True)

    def atender(texto, em_voz):
        if not texto:
            return
        app.eventos.put(("log", f"Você: {texto}"))
        resposta = nucleo.responder(texto)
        app.eventos.put(("log", f"Jarvis: {resposta}"))
        if em_voz:
            voz.falar(resposta)

    def digitado(_evento):
        texto = entrada.get().strip()
        entrada.delete(0, "end")
        threading.Thread(target=atender, args=(texto, False), daemon=True).start()

    def ouvindo():
        try:
            app.eventos.put(("log", "Ouvindo... fale agora."))
            texto = voz.ouvir()
            if texto:
                atender(texto, True)
            else:
                app.eventos.put(("log", "Não ouvi nada. Tente de novo."))
        except Exception as erro:
            app.eventos.put(("log", f"Erro de voz: {erro}"))
        finally:
            app.eventos.put(("livre", None))

    def falar_com_jarvis():
        botao.configure(state="disabled", text="Ouvindo")
        threading.Thread(target=ouvindo, daemon=True).start()

    botao = ctk.CTkButton(barra, text="🎤 Falar", width=100, height=40, command=falar_com_jarvis)
    botao.pack(side="left", padx=(8, 0))
    app.ao_liberar = lambda: botao.configure(state="normal", text="🎤 Falar")
    entrada.bind("<Return>", digitado)
    ctk.CTkButton(janela, text="Conectar ou desligar Telegram", height=36,
                  command=lambda: conectar_telegram.abrir(app)).pack(
        fill="x", padx=24, pady=(0, 12), before=app.log)
    servicos.iniciar(app.registrar)
    janela.mainloop()


if __name__ == "__main__":
    main()
