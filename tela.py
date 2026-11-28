
import tkinter as tk

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile

from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import quote


# ==================================================
# HOSTAPP - CONFIGURAÇÕES DO ATUALIZADOR
# ==================================================

GITHUB_USUARIO = "LucasGabrieldaCosta123"
GITHUB_REPOSITORIO = "HostApp"
GITHUB_BRANCH = "main"

GITHUB = (
    f"https://raw.githubusercontent.com/"
    f"{GITHUB_USUARIO}/{GITHUB_REPOSITORIO}/{GITHUB_BRANCH}"
)

MANIFESTO_URL = f"{GITHUB}/updates.json"

PASTA_APP = (
    Path(sys.executable).resolve().parent
    if getattr(sys, "frozen", False)
    else Path(__file__).resolve().parent
)


# ==================================================
# HOSTAPP - DOWNLOAD DE ARQUIVOS
# ==================================================

def baixar_arquivo(url: str) -> bytes:

    requisicao = Request(
        url,
        headers={
            "User-Agent": "HostApp-Updater"
        }
    )

    with urlopen(requisicao, timeout=20) as resposta:
        return resposta.read()


# ==================================================
# HOSTAPP - VERIFICAR ATUALIZAÇÕES
# ==================================================

def verificar_atualizacoes() -> bool:

    temporarios = []
    preparados = []
    backups = {}

    try:

        print("[HostApp] Procurando atualizações...")

        # Baixa o manifesto do GitHub
        dados = baixar_arquivo(MANIFESTO_URL)

        manifesto = json.loads(
            dados.decode("utf-8")
        )

        arquivos = manifesto.get("files", {})

        if not isinstance(arquivos, dict):
            raise ValueError("Manifesto inválido.")

        print(
            f"[HostApp] Versão disponível: "
            f"{manifesto.get('version', 'desconhecida')}"
        )

        # Baixa e verifica os arquivos
        for caminho, hash_esperado in arquivos.items():

            relativo = Path(caminho)

            # Segurança: aceitar somente arquivos Python
            if (
                relativo.is_absolute()
                or ".." in relativo.parts
                or relativo.suffix.lower() != ".py"
                or "\\" in caminho
                or not isinstance(hash_esperado, str)
                or len(hash_esperado) != 64
            ):
                raise ValueError(
                    f"Caminho ou hash inválido: {caminho}"
                )

            destino = (
                PASTA_APP / relativo
            ).resolve()

            if PASTA_APP.resolve() not in destino.parents:
                raise ValueError(
                    f"Caminho fora da pasta do aplicativo: {caminho}"
                )

            # Endereço do arquivo no GitHub
            url = (
                f"{GITHUB}/"
                f"{quote(caminho, safe='/')}"
            )

            print(f"[HostApp] Verificando: {caminho}")

            # Download
            conteudo = baixar_arquivo(url)

            # Conferir SHA-256
            hash_baixado = hashlib.sha256(
                conteudo
            ).hexdigest()

            if hash_baixado.lower() != hash_esperado.lower():
                raise ValueError(
                    f"Hash incorreto: {caminho}"
                )

            # Não baixar novamente se já estiver atualizado
            if destino.exists():

                if destino.read_bytes() == conteudo:
                    continue

            # Criar diretórios necessários
            destino.parent.mkdir(
                parents=True,
                exist_ok=True
            )

            # Preparar arquivo temporário
            with tempfile.NamedTemporaryFile(
                mode="wb",
                delete=False,
                dir=destino.parent,
                suffix=".tmp"
            ) as arquivo:

                arquivo.write(conteudo)

                temporario = Path(arquivo.name)

            temporarios.append(temporario)

            preparados.append(
                (temporario, destino)
            )

        # Guardar cópias dos arquivos antigos
        for temporario, destino in preparados:

            backups[destino] = (
                destino.read_bytes()
                if destino.exists()
                else None
            )

        # Instalar arquivos atualizados
        for temporario, destino in preparados:

            os.replace(
                temporario,
                destino
            )

            temporarios.remove(temporario)

        if preparados:

            print(
                f"[HostApp] {len(preparados)} "
                "arquivo(s) atualizado(s)!"
            )

            # Limpar caches antigos do Python
            for cache in PASTA_APP.rglob("__pycache__"):

                shutil.rmtree(
                    cache,
                    ignore_errors=True
                )

            return True

        print("[HostApp] Aplicativo já está atualizado.")

        return False

    except Exception as erro:

        print(
            f"[HostApp Updater] Erro: {erro}"
        )

        # Restaurar arquivos antigos se houver falha
        for destino, conteudo in backups.items():

            try:

                if conteudo is None:

                    destino.unlink(
                        missing_ok=True
                    )

                else:

                    with tempfile.NamedTemporaryFile(
                        mode="wb",
                        delete=False,
                        dir=destino.parent,
                        suffix=".rollback"
                    ) as arquivo:

                        arquivo.write(conteudo)
                        backup_temp = Path(arquivo.name)

                    os.replace(
                        backup_temp,
                        destino
                    )

            except OSError as erro_backup:

                print(
                    f"[HostApp] Falha no rollback: {erro_backup}"
                )

        return False

    finally:

        # Remover arquivos temporários restantes
        for temporario in temporarios:

            try:

                temporario.unlink(
                    missing_ok=True
                )

            except OSError:
                pass


# ==================================================
# HOSTAPP - REINICIAR APLICATIVO
# ==================================================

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

    subprocess.Popen(
        comando,
        cwd=PASTA_APP,
        close_fds=True
    )

    os._exit(0)


# ==================================================
# HOSTAPP - EXECUTAR ATUALIZADOR
# ==================================================

if verificar_atualizacoes():

    reiniciar_aplicativo()


# ==================================================
# HOSTAPP - CONSTRUIR INTERFACE
# ==================================================

def montar_tela(container: tk.Frame) -> None:

    container.configure(
        bg="#121212"
    )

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

    titulo.pack(
        anchor="w"
    )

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

    botao.pack(
        anchor="w"
    )
