"""Voz local: reconhecimento com Vosk (offline) e fala com a voz do Windows."""
import json
import os
import queue
import subprocess
import sys
import time

# No .exe sem console não existe stderr, e o download do modelo precisa dele
if sys.stderr is None:
    sys.stderr = open(os.devnull, "w")

_modelo = None


def _modelo_baixado():
    """O vosk guarda os modelos em ~/.cache/vosk."""
    pasta = os.path.join(os.path.expanduser("~"), ".cache", "vosk")
    return os.path.isdir(pasta) and any(n.startswith("vosk-model") for n in os.listdir(pasta))


def _confirmar_download():
    """Avisa que vai baixar um arquivo da internet antes de fazer isso."""
    import ctypes
    texto = ("Para entender sua voz, o Jarvis precisa baixar um modelo de voz em português "
             "(cerca de 50 MB). Isso acontece só uma vez e o áudio nunca sai do seu computador.\n\nBaixar agora?")
    return ctypes.windll.user32.MessageBoxW(0, texto, "Rafael Link", 0x04 | 0x40) == 6


def ouvir(limite=10):
    """Grava uma frase pelo microfone padrão e devolve o texto."""
    global _modelo
    import sounddevice
    import vosk

    if _modelo is None:
        if not _modelo_baixado() and not _confirmar_download():
            raise RuntimeError("Download do modelo de voz cancelado.")
        _modelo = vosk.Model(lang="pt")  # baixa o modelo na primeira vez (precisa de internet)
    audio = queue.Queue()
    reconhecedor = vosk.KaldiRecognizer(_modelo, 16000)
    with sounddevice.RawInputStream(samplerate=16000, blocksize=4000, dtype="int16", channels=1,
                                    callback=lambda dados, *_: audio.put(bytes(dados))):
        fim = time.time() + limite
        while time.time() < fim:
            if reconhecedor.AcceptWaveform(audio.get(timeout=3)):
                texto = json.loads(reconhecedor.Result())["text"]
                if texto:
                    return texto
    return json.loads(reconhecedor.FinalResult())["text"]


def falar(texto):
    """Lê o texto em voz alta (o texto vai pela entrada padrão, nunca como comando)."""
    script = ("[Console]::InputEncoding=[Text.Encoding]::UTF8;"
              "Add-Type -AssemblyName System.Speech;"
              "$s=New-Object System.Speech.Synthesis.SpeechSynthesizer;"
              "$s.SelectVoiceByHints('NotSet','NotSet',0,[Globalization.CultureInfo]'pt-BR');"
              "$s.Speak([Console]::In.ReadToEnd())")
    subprocess.run(["powershell", "-NoProfile", "-Command", script], input=texto.encode("utf-8"),
                   creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
