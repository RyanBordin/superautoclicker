"""Modo headless (sem interface gráfica) para scripts e automações."""
from __future__ import annotations

import argparse
import sys
import time
from typing import List, Optional, Tuple

from . import config
from .core import BUTTON_MAP, ClickSettings, ClickWorker

CLI_BUTTON_MAP = {"left": "Esquerdo", "right": "Direito", "middle": "Meio"}


def _parse_sequence(raw: List[str]) -> List[Tuple[int, int]]:
    points = []
    for item in raw:
        try:
            x_str, y_str = item.split(",")
            points.append((int(x_str), int(y_str)))
        except ValueError as exc:
            raise argparse.ArgumentTypeError(
                f"Ponto inválido '{item}', use o formato X,Y (ex: 100,200)"
            ) from exc
    return points


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="autoclicker cli",
        description="Executa o autoclicker sem interface gráfica.",
    )
    parser.add_argument("--profile", help="Carrega configurações de um perfil salvo")
    parser.add_argument("--list-profiles", action="store_true", help="Lista perfis salvos e sai")
    parser.add_argument("--interval", type=float, help="Intervalo entre cliques, em segundos (ex: 0.1)")
    parser.add_argument("--button", choices=CLI_BUTTON_MAP.keys(), help="Botão do mouse")
    parser.add_argument("--clicks", type=int, choices=[1, 2, 3], help="1=simples, 2=duplo, 3=triplo")
    parser.add_argument("--count", type=int, help="Número total de cliques (padrão: infinito)")
    parser.add_argument("--duration", type=float, help="Duração máxima em segundos")
    parser.add_argument("--x", type=int, help="Posição X fixa")
    parser.add_argument("--y", type=int, help="Posição Y fixa")
    parser.add_argument(
        "--sequence",
        nargs="+",
        metavar="X,Y",
        help="Lista de pontos para clicar em sequência (ex: --sequence 100,200 300,400)",
    )
    parser.add_argument("--randomize", action="store_true", help="Ativa variação aleatória no intervalo")
    parser.add_argument("--variation", type=float, help="Variação máxima em segundos quando --randomize")
    parser.add_argument("--quiet", action="store_true", help="Não imprime a contagem de cliques")
    return parser


def _settings_from_args(args: argparse.Namespace) -> ClickSettings:
    if args.profile:
        raw = config.load_profile(args.profile)
    else:
        raw = dict(config.DEFAULT_SETTINGS)

    interval = args.interval if args.interval is not None else (
        float(raw["hours"]) * 3600
        + float(raw["minutes"]) * 60
        + float(raw["seconds"])
        + float(raw["millis"]) / 1000.0
    )

    button_name = CLI_BUTTON_MAP[args.button] if args.button else raw["button_choice"]
    click_count = args.clicks if args.clicks is not None else {"Simples": 1, "Duplo": 2, "Triplo": 3}[
        raw["click_type_choice"]
    ]

    sequence = _parse_sequence(args.sequence) if args.sequence else [
        tuple(point) for point in raw.get("sequence", [])
    ]

    if args.sequence:
        position_mode = "sequence"
    elif args.x is not None and args.y is not None:
        position_mode = "fixed"
    else:
        position_mode = raw.get("position_mode", "current")
        if position_mode == "sequence" and not sequence:
            position_mode = "current"

    return ClickSettings(
        interval=max(0.001, interval),
        randomize=args.randomize or raw.get("randomize", False),
        variation=(args.variation if args.variation is not None else float(raw.get("variation_ms", 20)) / 1000.0),
        button=BUTTON_MAP[button_name],
        click_count=click_count,
        infinite=args.count is None,
        repeat_count=args.count or 1,
        position_mode=position_mode,
        x=args.x if args.x is not None else int(raw.get("pos_x", 0)),
        y=args.y if args.y is not None else int(raw.get("pos_y", 0)),
        sequence=sequence,
        duration=args.duration or 0.0,
    )


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.list_profiles:
        profiles = config.list_profiles()
        if not profiles:
            print("Nenhum perfil salvo.")
        else:
            for name in profiles:
                print(name)
        return 0

    try:
        settings = _settings_from_args(args)
    except (argparse.ArgumentTypeError, ValueError, OSError) as exc:
        parser.error(str(exc))
        return 2

    def on_tick(count: int) -> None:
        if not args.quiet:
            print(f"\rCliques: {count}", end="", flush=True)

    worker = ClickWorker(lambda: settings, on_tick=on_tick)
    worker.start()

    try:
        while worker.is_alive():
            time.sleep(0.1)
    except KeyboardInterrupt:
        worker.stop()
        worker.join()

    if not args.quiet:
        print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
