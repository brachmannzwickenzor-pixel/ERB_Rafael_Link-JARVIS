"""Aplicativo completo: cliente Rafael Link + painel do Jarvis."""
import json
import queue
import threading
from pathlib import Path

import customtkinter as ctk

import nucleo  # também coloca a pasta app no caminho de importação
import servicos
import conectar_telegram
import conversas
import config
import voz
from app import App, icone, logo


def preparar_config():
    """Na primeira execução, completa o config.json com os padrões do Jarvis."""
    base = Path(__file__).resolve().parent / "config.example.json"
    atual = config.carregar()
    padrao = json.loads(base.read_text(encoding="utf-8"))
    config.salvar({k: v for k, v in padrao.items() if k not in atual})


FUNDO, LATERAL, CARTAO = "#0B1A2E", "#08121F", "#14283F"
CIANO, TEXTO, SUAVE = "#22C3E6", "#E8EEF7", "#8FA1BD"


class Jarvis:
    def __init__(self, janela):
        self.janela = janela
        self.fila = queue.Queue()  # só a thread principal mexe na tela
        self.ocupado = False
        self.lista = conversas.carregar() or [conversas.nova()]
        self.atual = self.lista[0]

        janela.title("ERB Rafael Link + Jarvis")
        janela.geometry("1100x720")
        janela.minsize(820, 560)
        janela.configure(fg_color=FUNDO)
        icone(janela)

        # Janela de conexão: a mesma tela do app simples, aberta pelo menu lateral
        self.conexao = ctk.CTkToplevel(janela)
        self.app = App(self.conexao)
        self.app.ao_perguntar = nucleo.responder  # perguntas vindas da Alexa
        self.conexao.protocol("WM_DELETE_WINDOW", self.conexao.withdraw)
        if config.carregar().get("url"):
            self.conexao.withdraw()

        lado = ctk.CTkFrame(janela, width=270, corner_radius=0, fg_color=LATERAL)
        lado.pack(side="left", fill="y")
        lado.pack_propagate(False)
        ctk.CTkLabel(lado, text="  Jarvis", image=logo(44), compound="left", text_color=TEXTO,
                     font=ctk.CTkFont("Segoe UI", 24, "bold")).pack(anchor="w", padx=16, pady=(18, 14))
        self.botao(lado, "+  Nova conversa", self.nova, CARTAO).pack(fill="x", padx=12)
        ctk.CTkLabel(lado, text="Conversas", text_color=SUAVE).pack(anchor="w", padx=18, pady=(14, 0))
        self.botao(lado, "Apagar esta conversa", self.apagar).pack(side="bottom", fill="x", padx=12, pady=(0, 12))
        self.botao(lado, "Telegram", lambda: conectar_telegram.abrir(self.app)).pack(side="bottom", fill="x", padx=12)
        self.botao(lado, "Conexão e Alexa", self.abrir_conexao).pack(side="bottom", fill="x", padx=12)
        self.menu = ctk.CTkScrollableFrame(lado, fg_color="transparent")
        self.menu.pack(fill="both", expand=True, padx=4)

        barra = ctk.CTkFrame(janela, fg_color="transparent")
        barra.pack(side="bottom", fill="x", padx=24, pady=18)
        self.entrada = ctk.CTkEntry(barra, placeholder_text="Pergunte ao Jarvis", height=48,
                                    corner_radius=24, fg_color=CARTAO, border_width=0)
        self.entrada.pack(side="left", fill="x", expand=True)
        self.entrada.bind("<Return>", lambda _e: self.enviar())
        self.falar_botao = ctk.CTkButton(barra, text="🎤 Falar", width=110, height=48, corner_radius=24,
                                         fg_color=CIANO, text_color=LATERAL, command=self.ouvir)
        self.falar_botao.pack(side="left", padx=(10, 0))
        self.chat = ctk.CTkScrollableFrame(janela, fg_color="transparent")
        self.chat.pack(fill="both", expand=True, padx=12, pady=(12, 0))

        self.desenhar_menu()
        self.desenhar_chat()
        servicos.iniciar(self.app.registrar)
        janela.after(100, self.atualizar)

    def botao(self, pai, texto, acao, cor="transparent"):
        return ctk.CTkButton(pai, text=texto, command=acao, fg_color=cor, hover_color=CARTAO,
                             text_color=TEXTO, anchor="w", height=36)

    def abrir_conexao(self):
        self.conexao.deiconify()
        self.conexao.lift()
        self.conexao.focus()

    def desenhar_menu(self):
        for item in self.menu.winfo_children():
            item.destroy()
        for conversa in self.lista:
            cor = CARTAO if conversa is self.atual else "transparent"
            self.botao(self.menu, conversa["titulo"], lambda c=conversa: self.abrir(c), cor).pack(fill="x", pady=1)

    def balao(self, mensagem):
        meu = mensagem["role"] == "user"
        ctk.CTkLabel(self.chat, text=mensagem["content"], wraplength=520, justify="left",
                     fg_color=CARTAO if meu else "transparent", corner_radius=16, text_color=TEXTO,
                     font=ctk.CTkFont("Segoe UI", 15)).pack(anchor="e" if meu else "w", padx=14, pady=6, ipady=8, ipadx=8)
        self.janela.after(60, lambda: self.chat._parent_canvas.yview_moveto(1.0))

    def desenhar_chat(self):
        for item in self.chat.winfo_children():
            item.destroy()
        if not self.atual["mensagens"]:
            ctk.CTkLabel(self.chat, text="", image=logo(110)).pack(pady=(90, 12))
            ctk.CTkLabel(self.chat, text="Como posso ajudar?", text_color=TEXTO,
                         font=ctk.CTkFont("Segoe UI", 26, "bold")).pack()
        for mensagem in self.atual["mensagens"]:
            self.balao(mensagem)

    def abrir(self, conversa):
        self.atual = conversa
        self.desenhar_menu()
        self.desenhar_chat()

    def nova(self):
        if self.atual["mensagens"]:
            self.lista.insert(0, conversas.nova())
        self.abrir(self.lista[0])

    def apagar(self):
        if self.ocupado:
            return
        self.lista.remove(self.atual)
        self.lista = self.lista or [conversas.nova()]
        conversas.salvar(self.lista)
        self.abrir(self.lista[0])

    def enviar(self, texto=None, em_voz=False):
        texto = (texto or self.entrada.get()).strip()
        if not texto or self.ocupado:
            return
        self.entrada.delete(0, "end")
        conversa = self.atual
        historico = list(conversa["mensagens"])
        if not historico:
            conversa["titulo"] = texto[:28]
            self.desenhar_menu()
        conversa["mensagens"].append({"role": "user", "content": texto})
        self.desenhar_chat()
        self.ocupado = True

        def pensar():
            resposta = nucleo.responder(texto, historico)
            self.fila.put(("resposta", conversa, resposta, em_voz))
        threading.Thread(target=pensar, daemon=True).start()

    def ouvir(self):
        if self.ocupado:
            return
        self.falar_botao.configure(state="disabled", text="Ouvindo")

        def gravar():
            try:
                self.fila.put(("ouvido", voz.ouvir()))
            except Exception as erro:
                self.fila.put(("erro", str(erro)))
        threading.Thread(target=gravar, daemon=True).start()

    def atualizar(self):
        while not self.fila.empty():
            tipo, *dados = self.fila.get()
            if tipo == "resposta":
                conversa, resposta, em_voz = dados
                self.ocupado = False
                conversa["mensagens"].append({"role": "assistant", "content": resposta})
                conversas.salvar(self.lista)
                if conversa is self.atual:
                    self.balao(conversa["mensagens"][-1])
                if em_voz:
                    threading.Thread(target=voz.falar, args=(resposta,), daemon=True).start()
            else:
                self.falar_botao.configure(state="normal", text="🎤 Falar")
                if tipo == "ouvido" and dados[0]:
                    self.enviar(dados[0], em_voz=True)
                elif tipo == "erro":
                    self.balao({"role": "assistant", "content": f"Erro de voz: {dados[0]}"})
        self.janela.after(100, self.atualizar)


def main():
    preparar_config()
    ctk.set_appearance_mode("dark")
    janela = ctk.CTk()
    Jarvis(janela)
    janela.mainloop()


if __name__ == "__main__":
    main()
