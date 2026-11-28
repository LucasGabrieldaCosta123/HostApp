
# ==========================================
# HOSTAPP - ATUALIZADOR AUTOMÁTICO
# ==========================================

import hashlib
import json
import os
import subprocess
import sys
import tempfile

from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import quote


GITHUB = (
    "https://raw.githubusercontent.com/"
    "LucasGabrieldaCosta123/HostApp/main"
)

PASTA_APP = (
    Path(sys.executable).resolve().parent
    if getattr(sys, "frozen", False)
    else Path(__file__).resolve().parent
)


def baixar(url):

    requisicao = Request(
        url,
        headers={"User-Agent": "HostApp-Updater"}
    )

    with urlopen(requisicao, timeout=20) as resposta:
        return resposta.read()


def verificar_atualizacoes():

    temporarios = []
    preparados = []
    backups = {}

    try:

        # 1. Baixar manifesto
        dados = baixar(f"{GITHUB}/updates.json")

        manifesto = json.loads(dados.decode("utf-8"))

        arquivos = manifesto.get("files", {})

        if not isinstance(arquivos, dict):
            raise ValueError("Manifesto inválido.")

        # 2. Baixar e verificar todos os arquivos
        for caminho, hash_esperado in arquivos.items():

            relativo = Path(caminho)

            if (
                relativo.is_absolute()
                or ".." in relativo.parts
                or relativo.suffix.lower() != ".py"
                or "\\" in caminho
                or not isinstance(hash_esperado, str)
                or len(hash_esperado) != 64
            ):
                raise ValueError(f"Arquivo inválido: {caminho}")

            destino = (PASTA_APP / relativo).resolve()

            if PASTA_APP.resolve() not in destino.parents:
                raise ValueError("Caminho fora da pasta do aplicativo.")

            url = f"{GITHUB}/{quote(caminho, safe='/')}"

            conteudo = baixar(url)

            hash_baixado = hashlib.sha256(
                conteudo
            ).hexdigest()

            if hash_baixado.lower() != hash_esperado.lower():
                raise ValueError(f"Hash incorreto: {caminho}")

            if destino.exists() and destino.read_bytes() == conteudo:
                continue

            destino.parent.mkdir(parents=True, exist_ok=True)

            with tempfile.NamedTemporaryFile(
                mode="wb",
                delete=False,
                dir=destino.parent,
                suffix=".tmp"
            ) as arquivo:

                arquivo.write(conteudo)
                temporario = Path(arquivo.name)

            temporarios.append(temporario)
            preparados.append((temporario, destino))

        # 3. Criar backups
        for temporario, destino in preparados:

            backups[destino] = (
                destino.read_bytes() if destino.exists() else None
            )

        # 4. Instalar atualizações
        for temporario, destino in preparados:

            os.replace(temporario, destino)
            temporarios.remove(temporario)

        # 5. Limpar caches Python
        for cache in PASTA_APP.rglob("__pycache__"):

            try:
                import shutil
                shutil.rmtree(cache, ignore_errors=True)
            except OSError:
                pass

        return bool(preparados)

    except Exception as erro:

        print(f"[HostApp Updater] {erro}")

        # Tentar restaurar os arquivos anteriores
        for destino, conteudo in backups.items():

            try:
                if conteudo is None:
                    destino.unlink(missing_ok=True)
                else:
                    destino.write_bytes(conteudo)
            except OSError:
                pass

        return False

    finally:

        for temporario in temporarios:

            try:
                temporario.unlink(missing_ok=True)
            except OSError:
                pass



def reiniciar_aplicativo():

    print("[HostApp] Reiniciando aplicativo...")

    if getattr(sys, "frozen", False):

        comando = [
            sys.executable,
            *sys.argv[1:]
        ]

    else:

        comando = [
            sys.executable,
            *sys.argv
        ]

    # Copiar variáveis de ambiente
    ambiente = os.environ.copy()

    # Remover variáveis internas do PyInstaller
    # para iniciar uma instância independente.
    for chave in list(ambiente.keys()):

        if chave.startswith("_PYI_"):
            ambiente.pop(chave, None)

    # Iniciar nova instância
    subprocess.Popen(
        comando,
        cwd=PASTA_APP,
        env=ambiente,
        close_fds=True
    )

    # Encerrar o processo atual normalmente
    raise SystemExit(0)


# Verificação automática ao iniciar
if verificar_atualizacoes():

    print("[HostApp] Atualização instalada!")

    reiniciar_aplicativo()


# ==========================================
# HOSTAPP - INTERFACE
# ==========================================

import tkinter as tk


def montar_tela(container: tk.Frame) -> None:

    container.configure(bg="#121212")

    # Cartão principal
    card = tk.Frame(
        container,
        bg="#1c1c1c",
        padx=20,
        pady=20
    )

    card.pack(
        fill="both",
        expand=True,
        padx=16,
        pady=16
    )

    # Título
    titulo = tk.Label(
        card,
        text="Interface vinda de tela.py",
        bg="#1c1c1c",
        fg="#f5f5f5",
        font=("Segoe UI", 14, "bold")
    )

    titulo.pack(anchor="w")

    # Campo de entrada
    entrada = tk.Entry(
        card,
        bg="#121212",
        fg="#ededed",
        insertbackground="#ededed",
        relief="flat",
        font=("Segoe UI", 11)
    )

    entrada.pack(
        fill="x",
        pady=(14, 10),
        ipady=6
    )

    # Resultado
    resultado = tk.Label(
        card,
        text="",
        bg="#1c1c1c",
        fg="#9e9e9e",
        font=("Segoe UI", 10)
    )

    resultado.pack(
        anchor="w",
        pady=(8, 0)
    )

    # Ação do botão
    def acao_clique():

        texto = entrada.get().strip()

        resultado.config(
            text=(
                f"Você digitou: {texto}"
                if texto
                else "Digite algo acima."
            )
        )

    # Botão
    botao = tk.Button(
        card,
        text="Executar ação",
        command=acao_clique,
        bg="#2a2a2a",
        fg="#ffffff",
        activebackground="#383838",
        activeforeground="#ffffff",
        relief="flat",
        padx=14,
        pady=6,
        cursor="hand2"
    )

    botao.pack(anchor="w")
