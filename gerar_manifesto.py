
import hashlib
import json
from pathlib import Path

PASTA = Path(__file__).resolve().parent

VERSAO = "1.0.0"

IGNORAR = {
    ".git",
    ".venv",
    "venv",
    "__pycache__",
    "build",
    "dist"
}

arquivos = {}

for arquivo in PASTA.rglob("*.py"):

    relativo = arquivo.relative_to(PASTA)

    if any(p in IGNORAR for p in relativo.parts):
        continue

    if relativo.name in {
        "host.py",
        "gerar_manifesto.py"
    }:
        continue

    hash_sha256 = hashlib.sha256(
        arquivo.read_bytes()
    ).hexdigest()

    arquivos[relativo.as_posix()] = hash_sha256

manifesto = {
    "version": VERSAO,
    "files": arquivos
}

destino = PASTA / "updates.json"

destino.write_text(
    json.dumps(manifesto, indent=4),
    encoding="utf-8"
)

print("Manifesto gerado com sucesso!")
print(f"Versão: {VERSAO}")
print(f"Arquivos: {len(arquivos)}")
print(f"Destino: {destino}")
