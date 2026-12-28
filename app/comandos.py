"""Comandos locais do Windows. Só o que está nesta lista pode ser executado."""
import ctypes
import subprocess


def _tecla(codigo, vezes=1):
    """Simula uma tecla multimídia do teclado."""
    for _ in range(vezes):
        ctypes.windll.user32.keybd_event(codigo, 0, 0, 0)
        ctypes.windll.user32.keybd_event(codigo, 0, 2, 0)  # 2 = soltar tecla


ACOES = {
    # 15 s de espera: dá para cancelar com "shutdown /a"
    "desligar computador": lambda: subprocess.run(["shutdown", "/s", "/t", "15"], check=True),
    "reiniciar computador": lambda: subprocess.run(["shutdown", "/r", "/t", "15"], check=True),
    "bloquear tela": lambda: ctypes.windll.user32.LockWorkStation(),
    "pausar musica": lambda: _tecla(0xB3),  # alterna tocar/pausar
    "aumentar volume": lambda: _tecla(0xAF, 5),
    "diminuir volume": lambda: _tecla(0xAE, 5),
    "mutar": lambda: _tecla(0xAD),  # alterna mudo
}


# Comandos que derrubam o PC: o app pergunta antes (a menos que o usuário desligue o aviso)
PERIGOSOS = {"desligar computador", "reiniciar computador"}


def confirmar(comando):
    """Mostra uma janela de Sim/Não. Sem resposta em 20 s, cancela."""
    if comando not in PERIGOSOS:
        return True
    texto = f"A Alexa pediu: {comando}.\nO computador vai agir em 15 segundos. Permitir?"
    try:
        # MB_YESNO | MB_ICONWARNING | MB_TOPMOST pela API direta, com tempo limite
        import ctypes
        import threading
        resposta = {"v": 7}  # 7 = Não

        def perguntar():
            resposta["v"] = ctypes.windll.user32.MessageBoxW(0, texto, "Rafael Link", 0x04 | 0x30 | 0x40000)
        fio = threading.Thread(target=perguntar, daemon=True)
        fio.start()
        fio.join(20)
        if fio.is_alive():  # ninguém respondeu: fecha a janela e cancela
            janela = ctypes.windll.user32.FindWindowW(None, "Rafael Link")
            ctypes.windll.user32.PostMessageW(janela, 0x0010, 0, 0)  # WM_CLOSE
            return False
        return resposta["v"] == 6  # 6 = Sim
    except Exception:
        return False


def executar(comando):
    """Executa o comando e devolve uma mensagem para o log."""
    acao = ACOES.get(comando)
    if not acao:
        return f"Comando ignorado (desconhecido): {comando}"
    if not confirmar(comando):
        return f"Cancelado pelo usuário: {comando}"
    try:
        acao()
        return f"Executado: {comando}"
    except Exception as erro:
        return f"Erro em '{comando}': {erro}"
