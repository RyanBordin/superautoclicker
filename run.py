#!/usr/bin/env python3
"""Atalho para rodar o autoclicker direto do clone, sem precisar instalar o pacote.

Uso:
    python3 run.py            # abre a interface gráfica
    python3 run.py cli --help # modo headless
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from autoclicker.__main__ import run  # noqa: E402

if __name__ == "__main__":
    run()
