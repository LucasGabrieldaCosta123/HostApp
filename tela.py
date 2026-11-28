
import tkinter as tk
from tkinter import messagebox

import hashlib
import json
import os
import subprocess
import sys
import tempfile
import shutil

from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import quote


# ==========================================
# CONFIGURAÇÕES
# ==========================================

GITHUB = (
    "https://raw.githubusercontent.com/"
    "LucasGabrieldaCosta123/HostApp/main"
)

VERSAO_INICIAL = "1.0.0"

PASTA_APP = (
    Path(sys.executable).resolve().parent
    if getattr(sys, "frozen", False)
    else Path(__file__).resolve().parent
)

ARQUIVO_VERSAO = PASTA_APP / "versao.json"


# ==========================================
# DOWNLOAD
# ==========================================

def baixar(url):

    requisicao = Request(
        url,
        headers={"User-Agent": "HostApp-Updater"}
    )

    with urlopen(requisicao, timeout=20) as resposta:
        return resposta.read()


# ==========================================
# CONTROLE DE VERSÃO
# ==========================================

def comparar_versoes(atual, nova):

    try:

        def converter(versao):
            partes = versao.split(".")

            if not all(p.isdigit() for p in partes):
                raise ValueError("Versão inválida")

            return tuple(map(int, partes))

        return converter(nova) > converter(atual)

    except (ValueError, AttributeError):
        raise ValueError("Formato de versão inválido.")


def obter_versao_local():

    if not ARQUIVO_VERSAO.exists():

        ARQUIVO_VERSAO.write_text(
            json.dumps(
                {"version": VERSAO_INICIAL},
                indent=4
            ),
            encoding="utf-8"
        )

        return VERSAO_INICIAL

    dados = json.loads(
        ARQUIVO_VERSAO.read_text(encoding="utf-8")
    )

    return dados["version"]


def salvar_versao(versao):

    ARQUIVO_VERSAO.write_text(
        json.dumps(
            {"version": versao},
            indent=4
        ),
        encoding="utf-8"
    )


# ==========================================
# JANELA DE CONFIRMAÇÃO
# ==========================================

def perguntar_atualizacao(parent, atual, nova):

    janela = tk.Toplevel(parent)

    janela.title("Atualização disponível")
    janela.geometry("370x205")
    janela.resizable(False, False)
    janela.configure(bg="#1c1c1c")

    janela.transient(parent)
    janela.grab_set()

    resultado = {"aceitou": False}

    def cancelar():

        resultado["aceitou"] = False
        janela.destroy()

    def instalar():

        resultado["aceitou"] = True
        janela.destroy()

    janela.protocol("WM_DELETE_WINDOW", cancelar)

    tk.Label(
        janela,
        text="Nova atualização encontrada!",
        bg="#1c1c1c",
        fg="#ffffff",
        font=("Segoe UI", 13, "bold")
    ).pack(pady=(22, 12))

    tk.Label(
        janela,
        text=f"Versão instalada: {atual}\nNova versão: {nova}",
        bg="#1c1c1c",
        fg="#bdbdbd",
        font=("Segoe UI", 10),
        justify="center"
    ).pack(pady=5)

    botoes = tk.Frame(
        janela,
        bg="#1c1c1c"
    )

    botoes.pack(pady=20)

    tk.Button(
        botoes,
        text="Instalar",
        command=instalar,
        bg="#238636",
        fg="white",
        activebackground="#2ea043",
        activeforeground="white",
        relief="flat",
        padx=25,
        pady=8,
        cursor="hand2"
    ).pack(side="left", padx=7)

    tk.Button(
        botoes,
        text="Cancelar",
        command=cancelar,
        bg="#333333",
        fg="white",
        activebackground="#444444",
        activeforeground="white",
        relief="flat",
        padx=25,
        pady=8,
        cursor="hand2"
    ).pack(side="left", padx=7)

    janela.update_idletasks()

    x = parent.winfo_rootx() + (
        parent.winfo_width() - janela.winfo_width()
    ) // 2

    y = parent.winfo_rooty() + (
        parent.winfo_height() - janela.winfo_height()
    ) // 2

    janela.geometry(f"+{x}+{y}")

    janela.wait_window()

    return resultado["aceitou"]


# ==========================================
# INSTALAR ATUALIZAÇÃO
# ==========================================

def instalar_atualizacao(manifesto):

    preparados = []
    temporarios = []
    backups = {}
    versao_anterior = (
        ARQUIVO_VERSAO.read_bytes()
        if ARQUIVO_VERSAO.exists()
        else None
    )

    try:

        arquivos = manifesto.get("files", {})

        if not isinstance(arquivos, dict) or not arquivos:
            raise ValueError("Manifesto sem arquivos válidos.")

        # Primeiro baixar e verificar TODOS os arquivos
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

            # Impedir que uma atualização remova a entrada principal
            if relativo.name == "tela.py":

                texto = conteudo.decode("utf-8-sig")

                if "montar_tela" not in texto:
                    raise ValueError(
                        "A nova tela.py não contém montar_tela."
                    )

            destino.parent.mkdir(
                parents=True,
                exist_ok=True
            )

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

        # Criar backups
        for temporario, destino in preparados:

            backups[destino] = (
                destino.read_bytes()
                if destino.exists()
                else None
            )

        # Substituir arquivos
        for temporario, destino in preparados:

            os.replace(temporario, destino)
            temporarios.remove(temporario)

        # Registrar nova versão
        salvar_versao(manifesto["version"])

        # Limpar caches
        for cache in PASTA_APP.rglob("__pycache__"):

            shutil.rmtree(cache, ignore_errors=True)

        return True

    except Exception as erro:

        # Restaurar arquivos anteriores
        for destino, conteudo in backups.items():

            try:

                if conteudo is None:
                    destino.unlink(missing_ok=True)

                else:

                    with tempfile.NamedTemporaryFile(
                        mode="wb",
                        delete=False,
                        dir=destino.parent,
                        suffix=".rollback"
                    ) as arquivo:

                        arquivo.write(conteudo)
                        backup = Path(arquivo.name)

                    os.replace(backup, destino)

            except OSError:
                pass

        # Restaurar versão anterior
        try:

            if versao_anterior is None:
                ARQUIVO_VERSAO.unlink(missing_ok=True)

            else:
                ARQUIVO_VERSAO.write_bytes(versao_anterior)

        except OSError:
            pass

        raise erro

    finally:

        for temporario in temporarios:

            try:
                temporario.unlink(missing_ok=True)
            except OSError:
                pass


# ==========================================
# REINICIAR APLICATIVO
# ==========================================

def reiniciar_aplicativo():

    if getattr(sys, "frozen", False):
        comando = [sys.executable, *sys.argv[1:]]
    else:
        comando = [sys.executable, *sys.argv]

    ambiente = os.environ.copy()

    for chave in list(ambiente):

        if chave.startswith("_PYI_"):
            ambiente.pop(chave, None)

    subprocess.Popen(
        comando,
        cwd=PASTA_APP,
        env=ambiente,
        close_fds=True
    )

    os._exit(0)


# ==========================================
# VERIFICAR ATUALIZAÇÕES
# ==========================================

def verificar_atualizacoes(parent):

    try:

        manifesto = json.loads(
            baixar(f"{GITHUB}/updates.json").decode("utf-8")
        )

        versao_atual = obter_versao_local()
        versao_nova = manifesto["version"]

        if not comparar_versoes(
            versao_atual,
            versao_nova
        ):
            return

        # Só começa a baixar os arquivos depois da confirmação
        aceitou = perguntar_atualizacao(
            parent,
            versao_atual,
            versao_nova
        )

        if not aceitou:
            print("[HostApp] Atualização cancelada.")
            return

        instalar_atualizacao(manifesto)

        messagebox.showinfo(
            "HostApp",
            "Atualização instalada com sucesso!",
            parent=parent
        )

        reiniciar_aplicativo()

    except Exception as erro:

        print(f"[HostApp Updater] {erro}")

        messagebox.showerror(
            "Erro na atualização",
            f"Não foi possível atualizar o HostApp:\n\n{erro}",
            parent=parent
        )


# ==========================================
# INTERFACE ORIGINAL
# ==========================================

def montar_tela(container: tk.Frame) -> None:

    # Verificar atualização antes de montar a interface
    verificar_atualizacoes(container.winfo_toplevel())

    container.configure(bg="#121212")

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

    titulo = tk.Label(
        card,
        text="Interface vinda de tela.py",
        bg="#1c1c1c",
        fg="#f5f5f5",
        font=("Segoe UI", 14, "bold")
    )

    titulo.pack(anchor="w")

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

    def acao_clique():

        texto = entrada.get().strip()

        resultado.config(
            text=(
                f"Você digitou: {texto}"
                if texto
                else "Digite algo acima."
            )
        )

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
