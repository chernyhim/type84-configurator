"""
Plain-language explanations for every setting, shown as "?" tooltips and as the
one-line description under each tab. Texts are English source strings; Russian
versions live in i18n_ru.RU like every other UI string.
"""

from __future__ import annotations

import tkinter as tk
from typing import Any, Callable, Optional

import customtkinter as ctk

from keyboard_re.ui.i18n import t

HELP = {
    "actuation": (
        "Actuation point: how deep the key must go down before the press counts. "
        "Lower = faster and lighter, but easier to trigger by accident. "
        "1.2–2.0 mm is comfortable for typing, 0.2–0.6 mm for games."
    ),
    "rt_enable": (
        "Rapid Trigger: the key releases as soon as it starts moving up and presses again "
        "as soon as it starts moving down, wherever it is in its travel. "
        "Lets you repeat taps very fast (rhythm games, strafing). The actuation point still sets the first press."
    ),
    "rt_press": (
        "Press sensitivity: how far the key has to move down (after rising) to count as pressed again. "
        "Smaller = more responsive, but jittery fingers may cause extra presses."
    ),
    "rt_release": (
        "Release sensitivity: how far the key has to rise to count as released. "
        "Smaller = the key releases sooner when you lift your finger."
    ),
    "dks_points": (
        "Dynamic Keystroke (DKS) points: four depths at which actions can fire — "
        "two while pressing down (start of press, bottom) and two while releasing (start of release, fully up)."
    ),
    "dks_matrix": (
        "Choose up to four keys this switch should send, then click a cell to say what each key does at each depth: "
        "TAP = a short press, HOLD = keep it held until the next point, OFF = nothing."
    ),
    "remap_layer": (
        "Base layer (L1) is what keys do normally. Fn layer (L2) is what they do while Fn is held. "
        "The keyboard picture shows the binding of the layer selected here."
    ),
    "remap_disable": (
        "Disable makes the key send nothing. Reset returns the factory key. "
        "Fn cannot be remapped, otherwise you could lose access to the Fn layer."
    ),
    "rgb_effect": "Lighting effect for the whole keyboard. Custom (per-key) uses the colours from the Per-Key RGB tab.",
    "rgb_color_mode": (
        "Single colour uses the colour you pick below; Rainbow cycles through all colours. "
        "Some effects (e.g. Ripple Spread) always run in rainbow on this keyboard."
    ),
    "rgb_brightness": "Backlight brightness, 0 = off, 5 = maximum.",
    "rgb_speed": "How fast the effect animates, 1 = slow, 5 = fast.",
    "per_key": (
        "Paint keys individually: select keys on the picture (click, drag a box, Shift to add) and pick a colour. "
        "Applies only when the lighting effect is Custom."
    ),
    "polling_rate": (
        "How often the keyboard reports to the computer. Higher = lower input delay but more CPU use. "
        "1000 Hz is plenty for typing; 8000 Hz for competitive games."
    ),
    "stability": "Stability mode filters magnetic sensor noise. Keep it on unless keys feel slow to react.",
    "auto_calibration": "Auto calibration lets the keyboard re-measure key travel over time so depths stay accurate.",
    "game_mode": "Game mode locks the Windows key so it cannot open the Start menu mid-game.",
    "fn_switch": "Fn switch swaps the default layer: keys F1–F12 send media functions without holding Fn, and vice versa.",
    "sleep": "Backlight turns off after this many minutes without typing.",
    "debounce": "Extra delay before a press is reported. Leave at 0 unless a key double-types.",
    "deadzones": (
        "Dead zones ignore the very top and very bottom of key travel, "
        "so resting fingers or bottoming out do not cause false presses or releases."
    ),
    "os_mode": "Windows or Mac layout for modifier keys (Win/Alt vs Cmd/Option).",
    "macros": (
        "A macro is a recorded sequence of key presses and pauses. Create it here, "
        "then assign it to a key on the Key Remap tab."
    ),
}

TAB_DESCRIPTIONS = {
    "rgb_global": "Backlight effect, colour, brightness and speed for the whole keyboard.",
    "per_key_rgb": "Give each key its own colour. Select keys on the picture above, then pick a colour.",
    "remap": "Change what a key types. The picture shows the current binding of every key: big = what it sends, small = factory key.",
    "hall": "How deep each key must be pressed (actuation) and Rapid Trigger. The picture shows the actuation depth of every key.",
    "dks": "Dynamic Keystroke: one key sends different keys depending on how deep it is pressed.",
    "macros": "Record sequences of key presses to bind to a key.",
    "settings": "Keyboard-wide settings: polling rate, Windows key lock, sleep timer and sensor options.",
    "visualizer": "Play an image, GIF or video on the keyboard backlight.",
}


def tab_description(tab_id: str) -> str:
    return t(TAB_DESCRIPTIONS[tab_id])


class Tooltip:
    """Small hover popup for any Tk widget."""

    def __init__(self, widget: tk.Misc, text_fn: Callable[[], str], wraplength: int = 360) -> None:
        self.widget = widget
        self.text_fn = text_fn
        self.wraplength = wraplength
        self._tip: Optional[tk.Toplevel] = None
        widget.bind("<Enter>", self._show, add="+")
        widget.bind("<Leave>", self._hide, add="+")
        widget.bind("<ButtonPress>", self._hide, add="+")

    def _show(self, _event: Any = None) -> None:
        if self._tip is not None:
            return
        x = self.widget.winfo_rootx() + 18
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + 4
        tip = tk.Toplevel(self.widget)
        tip.wm_overrideredirect(True)
        tip.wm_geometry(f"+{x}+{y}")
        try:
            tip.attributes("-topmost", True)
        except tk.TclError:
            pass
        tk.Label(
            tip,
            text=self.text_fn(),
            justify="left",
            wraplength=self.wraplength,
            background="#27272a",
            foreground="#f4f4f5",
            relief="solid",
            borderwidth=1,
            font=("Segoe UI", 10),
            padx=8,
            pady=6,
        ).pack()
        self._tip = tip

    def _hide(self, _event: Any = None) -> None:
        if self._tip is not None:
            self._tip.destroy()
            self._tip = None


def help_icon(parent: Any, topic: str) -> ctk.CTkLabel:
    """A round "?" badge that explains `topic` on hover."""
    text = HELP[topic]
    icon = ctk.CTkLabel(
        parent,
        text="?",
        width=18,
        height=18,
        corner_radius=9,
        fg_color=("#d4d4d8", "#3f3f46"),
        text_color=("#18181b", "#e4e4e7"),
        font=ctk.CTkFont(size=11, weight="bold"),
        cursor="question_arrow",
    )
    Tooltip(icon, lambda: t(text))
    return icon


HELP_RU = {
    "actuation": (
        "Точка срабатывания: на какую глубину нужно нажать клавишу, чтобы нажатие засчиталось. "
        "Меньше — быстрее и легче, но проще нажать случайно. "
        "1.2–2.0 мм удобно для печати, 0.2–0.6 мм — для игр."
    ),
    "rt_enable": (
        "Rapid Trigger: клавиша отпускается, как только начинает подниматься, и снова нажимается, "
        "как только начинает опускаться — в любой точке хода. "
        "Позволяет очень быстро повторять нажатия (ритм-игры, стрейфы). Первое нажатие по-прежнему задаёт точка срабатывания."
    ),
    "rt_press": (
        "Чувствительность нажатия: насколько клавиша должна опуститься (после подъёма), чтобы снова считаться нажатой. "
        "Меньше — отзывчивее, но дрожание пальца может давать лишние нажатия."
    ),
    "rt_release": (
        "Чувствительность отпускания: насколько клавиша должна подняться, чтобы считаться отпущенной. "
        "Меньше — клавиша отпускается раньше, когда вы убираете палец."
    ),
    "dks_points": (
        "Точки DKS (динамическое нажатие): четыре глубины, на которых могут срабатывать действия — "
        "две при нажатии (начало нажатия, до упора) и две при отпускании (начало подъёма, полностью отпущена)."
    ),
    "dks_matrix": (
        "Выберите до четырёх клавиш, которые будет отправлять этот переключатель, и кликайте по ячейкам, "
        "чтобы задать действие на каждой глубине: TAP — короткое нажатие, HOLD — держать до следующей точки, OFF — ничего."
    ),
    "remap_layer": (
        "Основной слой (L1) — что клавиши делают обычно. Слой Fn (L2) — что они делают, пока зажат Fn. "
        "На картинке клавиатуры показаны назначения выбранного здесь слоя."
    ),
    "remap_disable": (
        "«Отключить» — клавиша ничего не отправляет. «Сбросить» — вернуть заводскую клавишу. "
        "Fn переназначить нельзя, иначе можно потерять доступ к слою Fn."
    ),
    "rgb_effect": "Эффект подсветки всей клавиатуры. «Custom» (поклавишный) берёт цвета со вкладки «Цвет клавиш».",
    "rgb_color_mode": (
        "«Один цвет» — выбранный ниже цвет; «Радуга» — перебор всех цветов. "
        "Некоторые эффекты (например, Ripple Spread) на этой клавиатуре всегда работают в режиме радуги."
    ),
    "rgb_brightness": "Яркость подсветки: 0 — выключена, 5 — максимум.",
    "rgb_speed": "Скорость анимации эффекта: 1 — медленно, 5 — быстро.",
    "per_key": (
        "Раскрашивание отдельных клавиш: выделите клавиши на картинке (клик, рамка мышью, Shift — добавить) и выберите цвет. "
        "Работает, только когда эффект подсветки — Custom."
    ),
    "polling_rate": (
        "Как часто клавиатура отправляет данные компьютеру. Выше — меньше задержка, но больше нагрузка на процессор. "
        "Для печати хватает 1000 Гц, 8000 Гц — для соревновательных игр."
    ),
    "stability": "Режим стабильности фильтрует шум магнитных датчиков. Держите включённым, если клавиши не кажутся медленными.",
    "auto_calibration": "Автокалибровка позволяет клавиатуре со временем заново измерять ход клавиш, чтобы глубины оставались точными.",
    "game_mode": "Игровой режим блокирует клавишу Windows, чтобы она не открывала меню «Пуск» посреди игры.",
    "fn_switch": "Переключатель Fn меняет слои местами: F1–F12 отправляют медиафункции без зажатого Fn, и наоборот.",
    "sleep": "Подсветка выключается через столько минут без нажатий.",
    "debounce": "Дополнительная задержка перед отправкой нажатия. Оставьте 0, если клавиша не печатает дважды.",
    "deadzones": (
        "Мёртвые зоны игнорируют самый верх и самый низ хода клавиши, "
        "чтобы лежащие пальцы или нажатие до упора не давали ложных нажатий и отпусканий."
    ),
    "os_mode": "Раскладка модификаторов для Windows или Mac (Win/Alt или Cmd/Option).",
    "macros": (
        "Макрос — записанная последовательность нажатий и пауз. Создайте его здесь, "
        "затем назначьте на клавишу во вкладке «Переназначение»."
    ),
}

TAB_DESCRIPTIONS_RU = {
    "rgb_global": "Эффект подсветки, цвет, яркость и скорость для всей клавиатуры.",
    "per_key_rgb": "Свой цвет для каждой клавиши. Выделите клавиши на картинке выше и выберите цвет.",
    "remap": "Что печатает каждая клавиша. На картинке крупно — что клавиша отправляет сейчас, мелко — заводская клавиша.",
    "hall": "Насколько глубоко нажимать каждую клавишу (точка срабатывания) и Rapid Trigger. На картинке — глубина срабатывания каждой клавиши.",
    "dks": "Динамическое нажатие: одна клавиша отправляет разные клавиши в зависимости от глубины нажатия.",
    "macros": "Запись последовательностей нажатий, которые можно назначить на клавишу.",
    "settings": "Общие настройки клавиатуры: частота опроса, блокировка Windows, таймер сна и параметры датчиков.",
    "visualizer": "Показ картинки, GIF или видео на подсветке клавиатуры.",
}


def _register_translations() -> None:
    from keyboard_re.ui.i18n import RU

    for key, ru in HELP_RU.items():
        RU[HELP[key]] = ru
    for key, ru in TAB_DESCRIPTIONS_RU.items():
        RU[TAB_DESCRIPTIONS[key]] = ru


_register_translations()


# Which widget (found by its initial English text) gets which "?" in each tab.
HELP_ANCHORS = {
    "rgb_global": {
        "Lighting Effect:": "rgb_effect",
        "Brightness: 5": "rgb_brightness",
        "Speed: 5": "rgb_speed",
        "Color Mode:": "rgb_color_mode",
    },
    "per_key_rgb": {"Custom Per-Key RGB Matrix (Effect 0x80)": "per_key"},
    "remap": {
        "Assign New Binding (Catalog)": "remap_layer",
        "Selected Physical Key": "remap_disable",
    },
    "hall": {
        "Actuation Point (0.10 .. 4.00 mm)": "actuation",
        "Rapid Trigger": "rt_enable",
        "Press Sensitivity (0.10 .. 4.00 mm)": "rt_press",
        "Release Sensitivity (0.10 .. 4.00 mm)": "rt_release",
    },
    "dks": {
        "Analog Travel Thresholds (0.1 mm step)": "dks_points",
        "Action Binding Matrix": "dks_matrix",
    },
    "macros": {"Hardware Macro Editor (AA 15 / AA 25)": "macros"},
    "settings": {
        "Polling Rate (Report Rate):": "polling_rate",
        "Stability Mode (Hall Sensor Filter)": "stability",
        "Auto Calibration (Magnetic Self-Cal)": "auto_calibration",
        "Operating System Layout Mode:": "os_mode",
        "Game Mode (Lock Windows Key)": "game_mode",
        "Fn Switch (Swap Fn Default Layer)": "fn_switch",
        "Sleep Timeout: 1 min": "sleep",
        "Debounce Delay: 0 ms": "debounce",
        "Deadzones (Top / Bottom): 0.00 mm / 0.00 mm": "deadzones",
    },
}


def _text_prefix(s: str) -> str:
    return s.split(":")[0].split("(")[0].strip()


def _walk(widget):
    for child in widget.winfo_children():
        yield child
        yield from _walk(child)


def attach_help(view: Any, tab_id: str) -> list:
    """Put a "?" right of every anchor widget of `tab_id` inside `view`. Returns the icons."""
    anchors = HELP_ANCHORS.get(tab_id, {})
    wanted = {t(text): topic for text, topic in anchors.items()}
    prefixes = {_text_prefix(shown): topic for shown, topic in wanted.items()}
    icons, done = [], set()
    for widget in _walk(view):
        if not isinstance(widget, (ctk.CTkLabel, ctk.CTkSwitch, ctk.CTkButton)):
            continue
        try:
            text = widget.cget("text")
        except Exception:
            continue
        if not isinstance(text, str) or not text.strip():
            continue
        topic = wanted.get(text) or prefixes.get(_text_prefix(text))
        if topic is None or topic in done:
            continue
        done.add(topic)
        icon = help_icon(widget.master, topic)
        icon.place(in_=widget, relx=1.0, x=6, rely=0.5, anchor="w")
        Tooltip(widget, lambda topic=topic: t(HELP[topic]))
        icons.append(icon)
    return icons
