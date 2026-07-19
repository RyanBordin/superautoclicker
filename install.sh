#!/usr/bin/env bash
# Instala as dependências do autoclicker em qualquer distro Linux comum.
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "Instalando pacotes do sistema (Python/Tk)..."
if command -v apt-get >/dev/null 2>&1; then
    sudo apt-get update
    sudo apt-get install -y python3-tk python3-pip python3-venv
elif command -v dnf >/dev/null 2>&1; then
    sudo dnf install -y python3-tkinter python3-pip
elif command -v pacman >/dev/null 2>&1; then
    sudo pacman -Sy --needed --noconfirm tk python-pip
elif command -v zypper >/dev/null 2>&1; then
    sudo zypper install -y python3-tk python3-pip
elif command -v apk >/dev/null 2>&1; then
    sudo apk add --no-cache python3 py3-tkinter py3-pip
else
    echo "Gerenciador de pacotes não reconhecido."
    echo "Instale manualmente o pacote 'Tkinter' para Python 3 da sua distro"
    echo "(ex: python3-tk / python3-tkinter) e rode este script novamente,"
    echo "ou apenas rode: python3 -m pip install --user -r requirements.txt"
    exit 1
fi

echo "Instalando dependências Python (pynput) via pip (usuário)..."
python3 -m pip install --user -r "$SCRIPT_DIR/requirements.txt"

echo
echo "Pronto! Rode com:"
echo "  python3 $SCRIPT_DIR/run.py"
echo "ou instale o pacote (recomendado para usar em outros projetos):"
echo "  python3 -m pip install --user -e \"$SCRIPT_DIR\""
echo "  autoclicker"
