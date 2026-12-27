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


def executar(comando):
    """Executa o comando e devolve uma mensagem para o log."""
    acao = ACOES.get(comando)
    if not acao:
        return f"Comando ignorado (desconhecido): {comando}"
    try:
        acao()
        return f"Executado: {comando}"
    except Exception as erro:
        return f"Erro em '{comando}': {erro}"
