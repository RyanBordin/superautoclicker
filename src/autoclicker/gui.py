"""Interface gráfica (Tkinter) do autoclicker."""
from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from pynput import keyboard, mouse

from . import config
from .core import BUTTON_MAP, CLICK_TYPE_MAP, ClickSettings, ClickWorker

HOTKEY_OPTIONS = [f"F{i}" for i in range(1, 13)]


class AutoClickerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Autoclicker")
        self.root.resizable(False, False)

        self.worker = None
        self.picking = False
        self.pick_after_id = None
        self.pick_target = "fixed"  # "fixed" ou "sequence"
        self.sequence_points = []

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
        self.duration_seconds = tk.StringVar(value="0")

        self.position_mode = tk.StringVar(value="current")
        self.pos_x = tk.StringVar(value="0")
        self.pos_y = tk.StringVar(value="0")

        self.hotkey_choice = tk.StringVar(value="F6")

        self.profile_choice = tk.StringVar(value="")
        self.profile_name_entry = tk.StringVar(value="")

        self.status_text = tk.StringVar(value="Parado")
        self.count_text = tk.StringVar(value="Cliques: 0")

        self._load_last_settings()
        self._build_ui()
        self._refresh_profiles()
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

        ttk.Label(repeat_frame, text="Parar após (segundos, 0 = sem limite)").grid(
            row=2, column=0, columnspan=2, sticky="w", padx=6, pady=(4, 4)
        )
        ttk.Spinbox(repeat_frame, from_=0, to=999999, width=8, textvariable=self.duration_seconds).grid(
            row=2, column=2, padx=6
        )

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
        self.pick_button = ttk.Button(
            pos_frame, text="Capturar posição (3s)", command=lambda: self._start_pick("fixed")
        )
        self.pick_button.grid(row=1, column=5, padx=6)

        self.mouse_pos_label = ttk.Label(pos_frame, text="Cursor: (0, 0)")
        self.mouse_pos_label.grid(row=2, column=0, columnspan=4, sticky="w", padx=6, pady=(0, 4))

        ttk.Radiobutton(
            pos_frame, text="Sequência de pontos (macro)", value="sequence", variable=self.position_mode
        ).grid(row=3, column=0, columnspan=4, sticky="w", padx=6, pady=(6, 0))

        seq_frame = ttk.Frame(pos_frame)
        seq_frame.grid(row=4, column=0, columnspan=6, sticky="ew", padx=6, pady=4)

        self.sequence_listbox = tk.Listbox(seq_frame, height=4, width=20)
        self.sequence_listbox.grid(row=0, column=0, rowspan=3, sticky="w")
        for point in self.sequence_points:
            self.sequence_listbox.insert(tk.END, f"{point[0]}, {point[1]}")

        self.seq_pick_button = ttk.Button(
            seq_frame, text="Adicionar posição atual (3s)", command=lambda: self._start_pick("sequence")
        )
        self.seq_pick_button.grid(row=0, column=1, padx=6, sticky="w")
        ttk.Button(seq_frame, text="Remover selecionado", command=self._remove_sequence_point).grid(
            row=1, column=1, padx=6, sticky="w"
        )
        ttk.Button(seq_frame, text="Limpar tudo", command=self._clear_sequence_points).grid(
            row=2, column=1, padx=6, sticky="w"
        )

        hotkey_frame = ttk.LabelFrame(self.root, text="Atalho global (inicia/para mesmo sem foco na janela)")
        hotkey_frame.grid(row=4, column=0, sticky="ew", **pad)
        ttk.Combobox(
            hotkey_frame, values=HOTKEY_OPTIONS, textvariable=self.hotkey_choice,
            state="readonly", width=6,
        ).grid(row=0, column=0, padx=6, pady=4)
        ttk.Button(hotkey_frame, text="Aplicar atalho", command=self._register_hotkey).grid(
            row=0, column=1, padx=6
        )

        profile_frame = ttk.LabelFrame(self.root, text="Perfis salvos")
        profile_frame.grid(row=5, column=0, sticky="ew", **pad)

        self.profile_combo = ttk.Combobox(
            profile_frame, values=[], textvariable=self.profile_choice, state="readonly", width=18
        )
        self.profile_combo.grid(row=0, column=0, padx=6, pady=4)
        ttk.Button(profile_frame, text="Carregar", command=self._load_selected_profile).grid(
            row=0, column=1, padx=4
        )
        ttk.Button(profile_frame, text="Excluir", command=self._delete_selected_profile).grid(
            row=0, column=2, padx=4
        )
        ttk.Entry(profile_frame, width=18, textvariable=self.profile_name_entry).grid(
            row=0, column=3, padx=(12, 4)
        )
        ttk.Button(profile_frame, text="Salvar como...", command=self._save_profile).grid(
            row=0, column=4, padx=4
        )

        control_frame = ttk.Frame(self.root)
        control_frame.grid(row=6, column=0, sticky="ew", **pad)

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

    def _start_pick(self, target):
        if self.picking:
            return
        self.picking = True
        self.pick_target = target
        self._pick_countdown(3)

    def _pick_countdown(self, n):
        button = self.pick_button if self.pick_target == "fixed" else self.seq_pick_button
        default_text = "Capturar posição (3s)" if self.pick_target == "fixed" else "Adicionar posição atual (3s)"
        if n <= 0:
            x, y = mouse.Controller().position
            if self.pick_target == "fixed":
                self.pos_x.set(str(x))
                self.pos_y.set(str(y))
                self.position_mode.set("fixed")
            else:
                self.sequence_points.append((x, y))
                self.sequence_listbox.insert(tk.END, f"{x}, {y}")
                self.position_mode.set("sequence")
            button.config(text=default_text)
            self.picking = False
            return
        button.config(text=f"Mova o mouse... {n}")
        self.pick_after_id = self.root.after(1000, lambda: self._pick_countdown(n - 1))

    def _remove_sequence_point(self):
        selection = self.sequence_listbox.curselection()
        if not selection:
            return
        index = selection[0]
        self.sequence_listbox.delete(index)
        del self.sequence_points[index]

    def _clear_sequence_points(self):
        self.sequence_listbox.delete(0, tk.END)
        self.sequence_points.clear()

    # ---------- Configurações efetivas ----------
    def _get_settings(self) -> ClickSettings:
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

        return ClickSettings(
            interval=interval,
            randomize=self.randomize.get(),
            variation=to_float(self.variation_ms) / 1000.0,
            button=BUTTON_MAP[self.button_choice.get()],
            click_count=CLICK_TYPE_MAP[self.click_type_choice.get()],
            infinite=self.repeat_mode.get() == "infinite",
            repeat_count=to_int(self.repeat_count, 1),
            position_mode=self.position_mode.get(),
            x=to_int(self.pos_x),
            y=to_int(self.pos_y),
            sequence=list(self.sequence_points),
            duration=to_float(self.duration_seconds),
        )

    def _settings_as_dict(self):
        return {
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
            "sequence": [list(point) for point in self.sequence_points],
            "duration_seconds": self.duration_seconds.get(),
            "hotkey_choice": self.hotkey_choice.get(),
        }

    def _apply_settings_dict(self, data):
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
        self.duration_seconds.set(data.get("duration_seconds", "0"))
        self.hotkey_choice.set(data.get("hotkey_choice", "F6"))

        self.sequence_points = [tuple(point) for point in data.get("sequence", [])]
        if hasattr(self, "sequence_listbox"):
            self.sequence_listbox.delete(0, tk.END)
            for point in self.sequence_points:
                self.sequence_listbox.insert(tk.END, f"{point[0]}, {point[1]}")

    # ---------- Controle de início/parada ----------
    def start_clicking(self):
        if self.worker is not None:
            return
        settings = self._get_settings()
        if settings.interval <= 0:
            messagebox.showerror("Erro", "Intervalo inválido.")
            return
        if settings.position_mode == "sequence" and not settings.sequence:
            messagebox.showerror("Erro", "Adicione ao menos um ponto na sequência.")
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

    # ---------- Perfis ----------
    def _refresh_profiles(self):
        profiles = config.list_profiles()
        self.profile_combo.config(values=profiles)
        if profiles and self.profile_choice.get() not in profiles:
            self.profile_choice.set(profiles[0])

    def _save_profile(self):
        name = self.profile_name_entry.get().strip()
        if not name:
            messagebox.showerror("Erro", "Digite um nome para o perfil.")
            return
        try:
            saved_name = config.save_profile(name, self._settings_as_dict())
        except ValueError as exc:
            messagebox.showerror("Erro", str(exc))
            return
        self.profile_name_entry.set("")
        self._refresh_profiles()
        self.profile_choice.set(saved_name)
        messagebox.showinfo("Perfil salvo", f"Perfil '{saved_name}' salvo com sucesso.")

    def _load_selected_profile(self):
        name = self.profile_choice.get()
        if not name:
            return
        data = config.load_profile(name)
        self._apply_settings_dict(data)

    def _delete_selected_profile(self):
        name = self.profile_choice.get()
        if not name:
            return
        if not messagebox.askyesno("Excluir perfil", f"Excluir o perfil '{name}'?"):
            return
        config.delete_profile(name)
        self._refresh_profiles()

    # ---------- Persistência de configurações ----------
    def _load_last_settings(self):
        data = config.load_last_settings()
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
        self.duration_seconds.set(data.get("duration_seconds", "0"))
        self.hotkey_choice.set(data.get("hotkey_choice", "F6"))
        self.sequence_points = [tuple(point) for point in data.get("sequence", [])]

    def _on_close(self):
        if self.worker is not None:
            self.worker.stop()
        if getattr(self, "_kb_listener", None) is not None:
            self._kb_listener.stop()
        config.save_last_settings(self._settings_as_dict())
        self.root.destroy()


def main():
    root = tk.Tk()
    AutoClickerApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
