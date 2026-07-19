"""Ponto de entrada: `autoclicker` (GUI) ou `autoclicker cli ...` (headless)."""
import sys


def run():
    if len(sys.argv) > 1 and sys.argv[1] == "cli":
        from .cli import main as cli_main

        sys.exit(cli_main(sys.argv[2:]))

    try:
        from .gui import main as gui_main
    except ImportError:
        sys.exit(
            "Erro: tkinter não está disponível neste Python.\n"
            "Instale o pacote de sistema (ex: 'sudo apt install python3-tk') "
            "ou use o modo headless com: autoclicker cli --help"
        )
    gui_main()


if __name__ == "__main__":
    run()
