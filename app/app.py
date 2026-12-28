"""ERB Rafael Link - cliente Windows com interface moderna."""
import json
import queue
import sys
import threading
import time
import urllib.request
from pathlib import Path

import customtkinter as ctk
from PIL import Image

import apps
import comandos
import config

# Dentro do .exe, o logo fica na pasta temporária do PyInstaller
RECURSOS = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))


def logo(tamanho):
    imagem = Image.open(RECURSOS / "logo.png")
    return ctk.CTkImage(imagem, imagem, size=(tamanho, tamanho))


def icone(janela):
    """Ícone da janela. O atraso evita que o customtkinter o troque pelo dele."""
    def aplicar():
        try:
            janela.iconbitmap(str(RECURSOS / "logo.ico"))
        except Exception:
            pass
    janela.after(300, aplicar)

INTERVALO = 2.5  # segundos entre consultas
FUNDO, CARTAO, TEXTO, SUAVE = "#101A2B", "#1A2840", "#E8EEF7", "#8FA1BD"
AMBAR, OK, ERRO = "#FFB547", "#4ED6A8", "#FF6B6B"


def fonte(tamanho, peso="normal"):
    return ctk.CTkFont("Segoe UI", tamanho, peso)


class App:
    def __init__(self, raiz):
        self.raiz = raiz
        self.eventos = queue.Queue()
        self.parar = threading.Event()
        self.ao_perguntar = None  # preenchido pela versão Jarvis
        self.ultimo_erro = None
        ctk.set_appearance_mode("dark")
        raiz.title("ERB Rafael Link")
        raiz.geometry("520x900")
        raiz.configure(fg_color=FUNDO)
        cfg = config.carregar()

        icone(raiz)
        ctk.CTkLabel(raiz, text="  Rafael Link", image=logo(52), compound="left", font=fonte(28, "bold"),
                     text_color=TEXTO).pack(anchor="w", padx=24, pady=(20, 0))
        self.status = ctk.CTkLabel(raiz, text="●  Desconectado", font=fonte(15, "bold"), text_color=ERRO)
        self.status.pack(anchor="w", padx=24)
        self.checagem = ctk.CTkLabel(raiz, text="Ainda sem checagem", font=fonte(12), text_color=SUAVE)
        self.checagem.pack(anchor="w", padx=24)

        cartao = ctk.CTkFrame(raiz, fg_color=CARTAO, corner_radius=14)
        cartao.pack(fill="x", padx=24, pady=12)
        self.url = self.campo(cartao, "URL do servidor", "https://seu-servico.onrender.com", cfg.get("url"))
        self.pin = self.campo(cartao, "Crie sua senha de voz", "4 números, sem começar com zero",
                              cfg.get("pin"), show="•")
        ctk.CTkLabel(cartao, text="A Alexa vai pedir essa senha antes de obedecer. Diga os 4 números. "
                     "Use a mesma senha cadastrada como PIN no servidor.", font=fonte(12),
                     text_color=SUAVE, wraplength=400, justify="left").pack(anchor="w", padx=16, pady=(4, 0))
        self.nome = self.campo(cartao, "Nome deste computador", "ex.: quarto ou cozinha", cfg.get("nome"))
        ctk.CTkLabel(cartao, text="Cada computador precisa de um nome diferente, só com letras e números. "
                     "Ele serve para a Alexa saber qual PC obedecer.", font=fonte(12),
                     text_color=SUAVE, wraplength=400, justify="left").pack(anchor="w", padx=16, pady=(4, 0))
        ctk.CTkButton(cartao, text="Salvar e Conectar", command=self.conectar, height=40,
                      fg_color=AMBAR, hover_color="#E59D30", text_color=FUNDO,
                      font=fonte(14, "bold")).pack(fill="x", padx=16, pady=(14, 6))
        ctk.CTkButton(cartao, text="Ligar uma Alexa a este PC", command=self.pedir_codigo, height=36,
                      fg_color=FUNDO, hover_color="#223454", text_color=TEXTO,
                      font=fonte(13)).pack(fill="x", padx=16, pady=(0, 14))

        self.log = ctk.CTkTextbox(raiz, height=180, fg_color=CARTAO, text_color=TEXTO,
                                  font=fonte(13), corner_radius=14, wrap="word", state="disabled")
        self.log.pack(fill="both", expand=True, padx=24, pady=(0, 16))

        raiz.after(200, self.atualizar)
        if cfg.get("url") and cfg.get("pin"):
            self.conectar()

    def campo(self, pai, rotulo, dica, valor, **opcoes):
        ctk.CTkLabel(pai, text=rotulo, font=fonte(12), text_color=SUAVE).pack(anchor="w", padx=16, pady=(8, 0))
        entrada = ctk.CTkEntry(pai, placeholder_text=dica, height=36, fg_color=FUNDO,
                               border_width=0, text_color=TEXTO, **opcoes)
        entrada.pack(fill="x", padx=16)
        if valor:
            entrada.insert(0, valor)
        return entrada

    def conectar(self):
        url = self.url.get().strip().rstrip("/").removesuffix("/alexa")
        pin = self.pin.get().strip()
        local = url.startswith(("http://localhost", "http://127.0.0.1"))
        if not (url.startswith("https://") or local) or not (len(pin) == 4 and pin.isdigit()):
            self.registrar("Informe uma URL https:// e uma senha de 4 números.")
            return
        nome = "".join(c for c in self.nome.get().lower() if c.isalnum() and c.isascii())[:20]
        if not nome:
            self.registrar("Dê um nome ao computador, só com letras e números. Ex.: quarto.")
            return
        config.salvar({"url": url, "pin": pin, "nome": nome})
        self.parar.set()
        self.parar = threading.Event()
        threading.Thread(target=self.consultar, args=(url, pin, self.parar), daemon=True).start()
        self.registrar(f"Conectando como computador \"{nome}\"...")

    def pedir(self, url, pin, dados=None, metodo=None):
        pedido = urllib.request.Request(
            url, data=json.dumps(dados).encode() if dados is not None else None, method=metodo,
            headers={"X-Pin": pin, "X-Computador": config.carregar().get("nome", "principal"),
                     "Content-Type": "application/json"})
        with urllib.request.urlopen(pedido, timeout=10) as resposta:
            return json.load(resposta)

    def pedir_codigo(self):
        """Mostra um código de 6 números para ligar uma Alexa a este PC."""
        cfg = config.carregar()
        if not (cfg.get("url") and cfg.get("pin") and cfg.get("nome")):
            self.registrar("Clique em Salvar e Conectar primeiro.")
            return

        def buscar():
            try:
                dados = self.pedir(f"{cfg['url']}/codigo", cfg["pin"], {}, "POST")
                self.eventos.put(("log", f"Código: {dados['codigo']}. Diga à Alexa do cômodo: "
                                         f"conectar novo PC, código {dados['codigo']}. Vale por {dados['minutos']} minutos."))
            except Exception as erro:
                self.eventos.put(("log", f"Não foi possível pedir o código: {erro}"))
        threading.Thread(target=buscar, daemon=True).start()

    def responder_alexa(self, url, pin, item):
        try:
            texto = self.ao_perguntar(item["pergunta"])
            self.eventos.put(("log", f"Jarvis: {texto}"))
            self.pedir(f"{url}/respostas", pin, {"id": item["id"], "texto": texto})
        except Exception as erro:
            self.eventos.put(("log", f"Falha ao responder a Alexa: {erro}"))

    def consultar(self, url, pin, parar):
        while not parar.is_set():
            try:
                dados = self.pedir(f"{url}/comandos/pendentes", pin)
                if parar.is_set():
                    break
                self.eventos.put(("status", True))
                for item in dados["comandos"]:
                    if item.get("tipo") == "abrir":
                        self.eventos.put(("log", apps.abrir(item["programa"])))
                    elif item.get("tipo") != "pergunta":
                        self.eventos.put(("log", comandos.executar(item["comando"])))
                    elif self.ao_perguntar:
                        self.eventos.put(("log", f"Alexa perguntou: {item['pergunta']}"))
                        threading.Thread(target=self.responder_alexa, args=(url, pin, item), daemon=True).start()
            except Exception as erro:
                self.eventos.put(("status", False))
                self.eventos.put(("erro", str(erro)))
                parar.wait(5)
            parar.wait(INTERVALO)

    def atualizar(self):
        while not self.eventos.empty():
            tipo, valor = self.eventos.get()
            if tipo == "status":
                self.status.configure(text="●  Conectado" if valor else "●  Desconectado",
                                      text_color=OK if valor else ERRO)
                self.checagem.configure(text=f"Última checagem: {time.strftime('%H:%M:%S')}")
                if valor:
                    self.ultimo_erro = None
            elif tipo == "erro":
                if valor != self.ultimo_erro:
                    self.registrar(f"Falha na conexão: {valor}")
                    self.ultimo_erro = valor
            elif tipo == "livre":
                self.ao_liberar()
            else:
                self.registrar(valor)
        self.raiz.after(200, self.atualizar)

    def registrar(self, texto):
        self.log.configure(state="normal")
        self.log.insert("end", f"{time.strftime('%H:%M')}  {texto}\n\n")
        self.log.see("end")
        self.log.configure(state="disabled")


if __name__ == "__main__":
    janela = ctk.CTk()
    App(janela)
    janela.mainloop()
