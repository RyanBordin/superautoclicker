#!/usr/bin/env bash
# Instala as dependencias do autoclicker no Fedora.
set -e

echo "Instalando pacotes do sistema (tkinter + pip)..."
sudo dnf install -y python3-tkinter python3-pip

echo "Instalando pynput via pip (usuario)..."
python3 -m pip install --user pynput

echo "Pronto. Rode com: python3 $(dirname "$0")/autoclicker.py"
