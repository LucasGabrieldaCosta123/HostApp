import tkinter as tk
from tkinter import messagebox


def montar_tela(container):
    container.configure(bg="#101827")

    principal = tk.Frame(container, bg="#101827")
    principal.pack(fill="both", expand=True)

    tk.Label(
        principal,
        text="HostApp",
        font=("Segoe UI", 25, "bold"),
        fg="#ffffff",
        bg="#101827"
    ).pack(pady=(42, 8))

    tk.Label(
        principal,
        text="ATUALIZAÇÃO DE TESTE INSTALADA",
        font=("Segoe UI", 11, "bold"),
        fg="#70e1b5",
        bg="#101827"
    ).pack(pady=4)

    tk.Label(
        principal,
        text="Se você está vendo esta tela, o atualizador conseguiu\nbaixar e substituir o arquivo tela.py.",
        font=("Segoe UI", 11),
        fg="#d5deeb",
        bg="#101827",
        justify="center"
    ).pack(pady=18)

    tk.Label(
        principal,
        text="Versão de interface: 1.0.1",
        font=("Segoe UI", 10),
        fg="#91a4bd",
        bg="#101827"
    ).pack(pady=4)

    def confirmar():
        messagebox.showinfo(
            "Teste concluído",
            "A nova interface foi carregada com sucesso!",
            parent=container.winfo_toplevel()
        )

    tk.Button(
        principal,
        text="Testar interface",
        command=confirmar,
        font=("Segoe UI", 10, "bold"),
        bg="#2563eb",
        fg="white",
        activebackground="#1d4ed8",
        activeforeground="white",
        relief="flat",
        padx=20,
        pady=10,
        cursor="hand2"
    ).pack(pady=20)
