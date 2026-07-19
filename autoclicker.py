#!/usr/bin/env python3
"""Autoclicker para Linux (X11) com GUI Tkinter e controle global via pynput."""
import json
import random
import threading
import time
from pathlib import Path

import tkinter as tk
from tkinter import ttk, messagebox

from pynput import keyboard, mouse

CONFIG_PATH = Path.home() / ".config" / "autoclicker" / "config.json"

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

HOTKEY_OPTIONS = [f"F{i}" for i in range(1, 13)]


class ClickWorker(threading.Thread):
    def __init__(self, get_settings, on_tick, on_finish):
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
        target = settings["repeat_count"]
        next_time = time.perf_counter()

        while not self._stop_event.is_set():
            settings = self._get_settings()

            if settings["position_mode"] == "fixed":
                self._controller.position = (settings["x"], settings["y"])

            self._controller.click(settings["button"], settings["click_count"])
            count += 1
            self._on_tick(count)

            if not settings["infinite"] and count >= target:
                break

            interval = settings["interval"]
            if settings["randomize"] and settings["variation"] > 0:
                interval += random.uniform(-settings["variation"], settings["variation"])
                interval = max(0.001, interval)

            next_time += interval
            delay = next_time - time.perf_counter()
            if delay > 0:
                self._stop_event.wait(delay)
            else:
                next_time = time.perf_counter()

        self._on_finish()


class AutoClickerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Autoclicker")
        self.root.resizable(False, False)

        self.worker = None
        self.picking = False
        self.pick_after_id = None

        self.hours = tk.StringVar(value="0")
        self.minutes = tk.StringVar(value="0")
        self.seconds = tk.StringVar(value="0")
        self.millis = tk.StringVar(value="100")

        self.randomize = tk.BooleanVar(value=False)
        self.variation_ms = tk.StringVar(value="20")

        self.button_choice = tk.StringVar(value="Esquerdo")
        self.click_type_choice = tk.StringVar(value="Simples")

        self.repeat_mode = tk.StringVar(value="infinite")
        self.repeat_count = tk.StringVar(value="10")

        self.position_mode = tk.StringVar(value="current")
        self.pos_x = tk.StringVar(value="0")
        self.pos_y = tk.StringVar(value="0")

        self.hotkey_choice = tk.StringVar(value="F6")

        self.status_text = tk.StringVar(value="Parado")
        self.count_text = tk.StringVar(value="Cliques: 0")

        self._load_config()
        self._build_ui()
        self._update_mouse_position_loop()
        self._register_hotkey()

        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    # ---------- UI ----------
    def _build_ui(self):
        pad = {"padx": 8, "pady": 4}

        interval_frame = ttk.LabelFrame(self.root, text="Intervalo entre cliques")
        interval_frame.grid(row=0, column=0, sticky="ew", **pad)

        for i, (label, var) in enumerate(
            [("Horas", self.hours), ("Min", self.minutes), ("Seg", self.seconds), ("Ms", self.millis)]
        ):
            ttk.Label(interval_frame, text=label).grid(row=0, column=i * 2, padx=(6, 2), pady=4)
            ttk.Spinbox(interval_frame, from_=0, to=999999, width=6, textvariable=var).grid(
                row=0, column=i * 2 + 1, padx=(0, 6), pady=4
            )

        rnd_check = ttk.Checkbutton(
            interval_frame, text="Variação aleatória de ±", variable=self.randomize
        )
        rnd_check.grid(row=1, column=0, columnspan=4, sticky="w", padx=6)
        ttk.Spinbox(interval_frame, from_=0, to=60000, width=6, textvariable=self.variation_ms).grid(
            row=1, column=4, sticky="w"
        )
        ttk.Label(interval_frame, text="ms").grid(row=1, column=5, sticky="w")

        click_frame = ttk.LabelFrame(self.root, text="Detalhes do clique")
        click_frame.grid(row=1, column=0, sticky="ew", **pad)

        ttk.Label(click_frame, text="Botão do mouse").grid(row=0, column=0, sticky="w", padx=6, pady=4)
        ttk.Combobox(
            click_frame, values=list(BUTTON_MAP.keys()), textvariable=self.button_choice,
            state="readonly", width=12,
        ).grid(row=0, column=1, padx=6, pady=4)

        ttk.Label(click_frame, text="Tipo de clique").grid(row=0, column=2, sticky="w", padx=6, pady=4)
        ttk.Combobox(
            click_frame, values=list(CLICK_TYPE_MAP.keys()), textvariable=self.click_type_choice,
            state="readonly", width=12,
        ).grid(row=0, column=3, padx=6, pady=4)

        repeat_frame = ttk.LabelFrame(self.root, text="Repetição")
        repeat_frame.grid(row=2, column=0, sticky="ew", **pad)

        ttk.Radiobutton(
            repeat_frame, text="Repetir até parar", value="infinite", variable=self.repeat_mode
        ).grid(row=0, column=0, sticky="w", padx=6, pady=4)
        ttk.Radiobutton(
            repeat_frame, text="Repetir", value="count", variable=self.repeat_mode
        ).grid(row=1, column=0, sticky="w", padx=6)
        ttk.Spinbox(repeat_frame, from_=1, to=9999999, width=8, textvariable=self.repeat_count).grid(
            row=1, column=1, padx=6
        )
        ttk.Label(repeat_frame, text="vezes").grid(row=1, column=2, sticky="w")

        pos_frame = ttk.LabelFrame(self.root, text="Local do clique")
        pos_frame.grid(row=3, column=0, sticky="ew", **pad)

        ttk.Radiobutton(
            pos_frame, text="Posição atual do cursor", value="current", variable=self.position_mode
        ).grid(row=0, column=0, columnspan=4, sticky="w", padx=6, pady=4)
        ttk.Radiobutton(
            pos_frame, text="Posição fixa", value="fixed", variable=self.position_mode
        ).grid(row=1, column=0, sticky="w", padx=6)

        ttk.Label(pos_frame, text="X").grid(row=1, column=1, sticky="e")
        ttk.Entry(pos_frame, width=6, textvariable=self.pos_x).grid(row=1, column=2, padx=(2, 6))
        ttk.Label(pos_frame, text="Y").grid(row=1, column=3, sticky="e")
        ttk.Entry(pos_frame, width=6, textvariable=self.pos_y).grid(row=1, column=4, padx=(2, 6))

        self.pick_button = ttk.Button(pos_frame, text="Capturar posição (3s)", command=self._start_pick)
        self.pick_button.grid(row=1, column=5, padx=6)

        self.mouse_pos_label = ttk.Label(pos_frame, text="Cursor: (0, 0)")
        self.mouse_pos_label.grid(row=2, column=0, columnspan=4, sticky="w", padx=6, pady=(0, 4))

        hotkey_frame = ttk.LabelFrame(self.root, text="Atalho global (inicia/para mesmo sem foco na janela)")
        hotkey_frame.grid(row=4, column=0, sticky="ew", **pad)
        ttk.Combobox(
            hotkey_frame, values=HOTKEY_OPTIONS, textvariable=self.hotkey_choice,
            state="readonly", width=6,
        ).grid(row=0, column=0, padx=6, pady=4)
        ttk.Button(hotkey_frame, text="Aplicar atalho", command=self._register_hotkey).grid(
            row=0, column=1, padx=6
        )

        control_frame = ttk.Frame(self.root)
        control_frame.grid(row=5, column=0, sticky="ew", **pad)

        self.start_button = ttk.Button(control_frame, text="Iniciar", command=self.start_clicking)
        self.start_button.grid(row=0, column=0, padx=6, pady=6)
        self.stop_button = ttk.Button(
            control_frame, text="Parar", command=self.stop_clicking, state="disabled"
        )
        self.stop_button.grid(row=0, column=1, padx=6, pady=6)

        ttk.Label(control_frame, textvariable=self.status_text).grid(row=0, column=2, padx=12)
        ttk.Label(control_frame, textvariable=self.count_text).grid(row=0, column=3, padx=12)

    # ---------- Posição do mouse em tempo real ----------
    def _update_mouse_position_loop(self):
        try:
            x, y = mouse.Controller().position
            self.mouse_pos_label.config(text=f"Cursor: ({x}, {y})")
        except Exception:
            pass
        self.root.after(150, self._update_mouse_position_loop)

    def _start_pick(self):
        if self.picking:
            return
        self.picking = True
        self._pick_countdown(3)

    def _pick_countdown(self, n):
        if n <= 0:
            x, y = mouse.Controller().position
            self.pos_x.set(str(x))
            self.pos_y.set(str(y))
            self.position_mode.set("fixed")
            self.pick_button.config(text="Capturar posição (3s)")
            self.picking = False
            return
        self.pick_button.config(text=f"Mova o mouse... {n}")
        self.pick_after_id = self.root.after(1000, lambda: self._pick_countdown(n - 1))

    # ---------- Configurações efetivas ----------
    def _get_settings(self):
        def to_float(var, default=0.0):
            try:
                return float(var.get())
            except ValueError:
                return default

        def to_int(var, default=0):
            try:
                return int(float(var.get()))
            except ValueError:
                return default

        interval = (
            to_float(self.hours) * 3600
            + to_float(self.minutes) * 60
            + to_float(self.seconds)
            + to_float(self.millis) / 1000.0
        )
        interval = max(0.001, interval)

        return {
            "interval": interval,
            "randomize": self.randomize.get(),
            "variation": to_float(self.variation_ms) / 1000.0,
            "button": BUTTON_MAP[self.button_choice.get()],
            "click_count": CLICK_TYPE_MAP[self.click_type_choice.get()],
            "infinite": self.repeat_mode.get() == "infinite",
            "repeat_count": to_int(self.repeat_count, 1),
            "position_mode": self.position_mode.get(),
            "x": to_int(self.pos_x),
            "y": to_int(self.pos_y),
        }

    # ---------- Controle de início/parada ----------
    def start_clicking(self):
        if self.worker is not None:
            return
        settings = self._get_settings()
        if settings["interval"] <= 0:
            messagebox.showerror("Erro", "Intervalo inválido.")
            return

        self.status_text.set("Rodando")
        self.count_text.set("Cliques: 0")
        self.start_button.config(state="disabled")
        self.stop_button.config(state="normal")

        self.worker = ClickWorker(self._get_settings, self._on_tick, self._on_worker_finish)
        self.worker.start()

    def stop_clicking(self):
        if self.worker is None:
            return
        self.worker.stop()

    def _on_tick(self, count):
        self.root.after(0, lambda: self.count_text.set(f"Cliques: {count}"))

    def _on_worker_finish(self):
        def done():
            self.worker = None
            self.status_text.set("Parado")
            self.start_button.config(state="normal")
            self.stop_button.config(state="disabled")

        self.root.after(0, done)

    def toggle_clicking(self):
        if self.worker is None:
            self.start_clicking()
        else:
            self.stop_clicking()

    # ---------- Atalho global ----------
    def _register_hotkey(self):
        if getattr(self, "_kb_listener", None) is not None:
            self._kb_listener.stop()

        key_name = f"<{self.hotkey_choice.get().lower()}>"
        self._kb_listener = keyboard.GlobalHotKeys({key_name: self.toggle_clicking})
        self._kb_listener.start()

    # ---------- Persistência de configurações ----------
    def _load_config(self):
        if not CONFIG_PATH.exists():
            return
        try:
            data = json.loads(CONFIG_PATH.read_text())
        except (json.JSONDecodeError, OSError):
            return

        self.hours.set(data.get("hours", "0"))
        self.minutes.set(data.get("minutes", "0"))
        self.seconds.set(data.get("seconds", "0"))
        self.millis.set(data.get("millis", "100"))
        self.randomize.set(data.get("randomize", False))
        self.variation_ms.set(data.get("variation_ms", "20"))
        self.button_choice.set(data.get("button_choice", "Esquerdo"))
        self.click_type_choice.set(data.get("click_type_choice", "Simples"))
        self.repeat_mode.set(data.get("repeat_mode", "infinite"))
        self.repeat_count.set(data.get("repeat_count", "10"))
        self.position_mode.set(data.get("position_mode", "current"))
        self.pos_x.set(data.get("pos_x", "0"))
        self.pos_y.set(data.get("pos_y", "0"))
        self.hotkey_choice.set(data.get("hotkey_choice", "F6"))

    def _save_config(self):
        data = {
            "hours": self.hours.get(),
            "minutes": self.minutes.get(),
            "seconds": self.seconds.get(),
            "millis": self.millis.get(),
            "randomize": self.randomize.get(),
            "variation_ms": self.variation_ms.get(),
            "button_choice": self.button_choice.get(),
            "click_type_choice": self.click_type_choice.get(),
            "repeat_mode": self.repeat_mode.get(),
            "repeat_count": self.repeat_count.get(),
            "position_mode": self.position_mode.get(),
            "pos_x": self.pos_x.get(),
            "pos_y": self.pos_y.get(),
            "hotkey_choice": self.hotkey_choice.get(),
        }
        CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
        CONFIG_PATH.write_text(json.dumps(data, indent=2))

    def _on_close(self):
        if self.worker is not None:
            self.worker.stop()
        if getattr(self, "_kb_listener", None) is not None:
            self._kb_listener.stop()
        self._save_config()
        self.root.destroy()


def main():
    root = tk.Tk()
    AutoClickerApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
