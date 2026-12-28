"""Abre programas instalados. Só abre o que está na lista do Menu Iniciar do Windows."""
import difflib
import json
import subprocess
import unicodedata

IGNORAR = ("uninstall", "desinstal", "readme", "leia me", "help", "ajuda")


def normalizar(texto):
    sem_acento = unicodedata.normalize("NFKD", texto.lower()).encode("ascii", "ignore").decode()
    return " ".join("".join(c if c.isalnum() else " " for c in sem_acento).split())


def listar():
    """Devolve {nome: id} de todos os apps, inclusive os da Microsoft Store."""
    script = "[Console]::OutputEncoding=[Text.Encoding]::UTF8; Get-StartApps | ConvertTo-Json"
    saida = subprocess.run(["powershell", "-NoProfile", "-Command", script], capture_output=True,
                           timeout=30, check=True,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout
    dados = json.loads(saida.decode("utf-8-sig"))
    dados = dados if isinstance(dados, list) else [dados]
    return {d["Name"]: d["AppID"] for d in dados
            if not any(p in normalizar(d["Name"]) for p in IGNORAR)}


def procurar(pedido, nomes):
    """Acha o nome mais parecido com o que foi falado, ou None."""
    alvo = normalizar(pedido)
    palavras = alvo.split()
    if palavras and palavras[0] in ("o", "a"):
        alvo, palavras = " ".join(palavras[1:]), palavras[1:]
    if not alvo:
        return None
    mapa = {normalizar(n): n for n in nomes}
    if alvo in mapa:
        return mapa[alvo]
    # "chrome" encontra "Google Chrome"; entre vários, o nome mais curto
    contem = [n for n in mapa if all(p in n.split() for p in palavras)]
    if contem:
        return mapa[min(contem, key=len)]
    parecido = difflib.get_close_matches(alvo, mapa, n=1, cutoff=0.75)
    return mapa[parecido[0]] if parecido else None


def abrir(pedido):
    try:
        lista = listar()
        nome = procurar(pedido, lista)
        if not nome:
            return f"Não encontrei o programa: {pedido}"
        subprocess.Popen(["explorer.exe", "shell:AppsFolder\\" + lista[nome]])
        return f"Abrindo {nome}"
    except Exception as erro:
        return f"Erro ao abrir {pedido}: {erro}"
