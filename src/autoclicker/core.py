"""Motor de cliques: definições de configurações e a thread que executa os cliques."""
from __future__ import annotations

import random
import threading
import time
from dataclasses import dataclass, field
from typing import Callable, List, Tuple

from pynput import mouse

BUTTON_MAP = {
    "Esquerdo": mouse.Button.left,
    "Direito": mouse.Button.right,
    "Meio": mouse.Button.middle,
}

CLICK_TYPE_MAP = {
    "Simples": 1,
    "Duplo": 2,
    "Triplo": 3,
}

POSITION_MODES = ("current", "fixed", "sequence")


@dataclass
class ClickSettings:
    """Configuração completa e imutável para uma execução do worker."""

    interval: float = 0.1
    randomize: bool = False
    variation: float = 0.0
    button: mouse.Button = mouse.Button.left
    click_count: int = 1
    infinite: bool = True
    repeat_count: int = 10
    position_mode: str = "current"
    x: int = 0
    y: int = 0
    sequence: List[Tuple[int, int]] = field(default_factory=list)
    duration: float = 0.0  # 0 = sem limite de tempo total

    def resolved_interval(self) -> float:
        interval = self.interval
        if self.randomize and self.variation > 0:
            interval += random.uniform(-self.variation, self.variation)
        return max(0.001, interval)


class ClickWorker(threading.Thread):
    """Executa cliques em background respeitando um ClickSettings dinâmico."""

    def __init__(
        self,
        get_settings: Callable[[], ClickSettings],
        on_tick: Callable[[int], None] = lambda count: None,
        on_finish: Callable[[], None] = lambda: None,
    ):
        super().__init__(daemon=True)
        self._stop_event = threading.Event()
        self._get_settings = get_settings
        self._on_tick = on_tick
        self._on_finish = on_finish
        self._controller = mouse.Controller()

    def stop(self):
        self._stop_event.set()

    def run(self):
        settings = self._get_settings()
        count = 0
        seq_index = 0
        start_time = time.perf_counter()
        next_time = time.perf_counter()

        while not self._stop_event.is_set():
            settings = self._get_settings()

            if settings.position_mode == "fixed":
                self._controller.position = (settings.x, settings.y)
            elif settings.position_mode == "sequence" and settings.sequence:
                point = settings.sequence[seq_index % len(settings.sequence)]
                self._controller.position = point
                seq_index += 1

            self._controller.click(settings.button, settings.click_count)
            count += 1
            self._on_tick(count)

            if not settings.infinite and count >= settings.repeat_count:
                break
            if settings.duration > 0 and (time.perf_counter() - start_time) >= settings.duration:
                break

            interval = settings.resolved_interval()
            next_time += interval
            delay = next_time - time.perf_counter()
            if delay > 0:
                self._stop_event.wait(delay)
            else:
                next_time = time.perf_counter()

        self._on_finish()
