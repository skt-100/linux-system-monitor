"""lsmon • simulated CPU dashboard. Run with Python 3.10+ and Textual 8.2.8."""

import argparse
from collections import deque
from dataclasses import dataclass
from datetime import datetime, timedelta
from random import randint, uniform
from time import monotonic
from typing import ClassVar, NamedTuple

from rich.text import Text
from textual.app import App, ComposeResult
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.widgets import OptionList, Static


class Palette(NamedTuple):
    green: str
    blue: str
    gold: str
    purple: str
    cyan: str
    red: str
    dim: str
    text: str
    line: str
    grid: str
    empty: str
    first: str
    stripe: str
    bars: tuple[str, str, str]


DARK = Palette(
    "#69d4a7",
    "#80baf0",
    "#e5bd70",
    "#c1a1f0",
    "#70d7d7",
    "#d57986",
    "#89949f",
    "#d1d9df",
    "#35404a",
    "#242c34",
    "#29353f",
    "#19302e",
    "#171e26",
    ("#56b88d", "#578cba", "#dfaf57"),
)
LIGHT = Palette(
    "#006548",
    "#15548b",
    "#874d00",
    "#68419a",
    "#00616c",
    "#a82638",
    "#465562",
    "#182a38",
    "#9babb6",
    "#dae3ea",
    "#d9e3ea",
    "#d7f2e8",
    "#eff4f8",
    ("#24845f", "#336ba2", "#bc7611"),
)


BLOCKS = " ▁▂▃▄▅▆▇█"
PIDS = (4821, 2134, 1098, 3291, 872, 7210)
NAMES = ("python3", "firefox", "gnome-shell", "code", "Xorg", "lsmon")
CPUS = (0, 5, 6, 0, 3, 4)
BASE = (70.4, 45.1, 39.9, 26.4, 15.8, 5.2)


# Extra simulated tasks keep the process list scrollable on tall terminals.
WORKERS = (
    "kworker",
    "renderer",
    "dbus-daemon",
    "pipewire",
    "tracker",
    "gjs",
    "bash",
    "wireplumber",
    "systemd",
    "pulseaudio",
    "sshd",
    "gnome-terminal",
)
EXTRA = range(96)
PIDS += tuple(8000 + i for i in EXTRA)
NAMES += tuple(WORKERS[i % len(WORKERS)] for i in EXTRA)
CPUS += tuple(i % 8 for i in EXTRA)
BASE += tuple(3.4 / (1 + i * 0.12) for i in EXTRA)


def row(*parts):
    line = Text(no_wrap=True, overflow="crop")
    for part in parts:
        if isinstance(part, tuple):
            line.append(*part)
        else:
            line.append(part)
    return line


def spread(width, *parts):
    gap, extra = divmod(max(0, width - sum(p.cell_len for p in parts)), len(parts) - 1)
    result = row(parts[0])
    for i, part in enumerate(parts[1:]):
        result.append(" " * (gap + (i < extra)))
        result.append_text(part)
    return result


@dataclass
class Alert:
    time: datetime
    critical: bool
    message: str
    hint: str
    seen: bool = False


class Simulation:
    def __init__(self):
        self.start = monotonic()
        self.cores = [31, 45, 51, 13, 33, 35, 24, 24]
        self.freq = [2.07, 2.50, 2.68, 1.49, 2.11, 2.17, 1.84, 1.86]
        self.history = deque(
            ((uniform(19, 33), uniform(5, 11), uniform(1, 4)) for _ in range(59)),
            maxlen=60,
        )
        self.history.append((24.6, 7.3, 1.6))
        self.temp, self.load, self.ctx = 50, 2.76, 11966
        self.processes = [
            deque([value * uniform(0.78, 1.14) for _ in range(11)] + [value], maxlen=12)
            for value in BASE
        ]
        self.waiting = 0
        self.step = 0
        self.alerts = deque(maxlen=100)
        self.levels = {}
        # Simulated history preceding this session.
        for age, critical, message, hint in [
            (295, False, "cpu2 reached 83%", "Inspect tasks on cpu2"),
            (236, False, "I/O wait reached 14%", "Check disk activity"),
            (203, True, "CPU temperature 96°C", "Check load and cooling"),
            (164, False, "6 tasks waiting", "Inspect the run queue"),
            (112, True, "firefox  PID 2134  98%", "Review active tabs"),
            (78, False, "cpu5 reached 84%", "Inspect tasks on cpu5"),
        ]:
            self.alerts.appendleft(
                Alert(datetime.now() - timedelta(seconds=age), critical, message, hint)
            )

    def check_alerts(self):
        busy = max(range(8), key=self.cores.__getitem__)
        checks = [
            (
                "cpu",
                self.cores[busy],
                80,
                95,
                f"cpu{busy} reached {self.cores[busy]}%",
                f"Inspect tasks on cpu{busy}",
            ),
            (
                "process",
                self.processes[0][-1],
                80,
                95,
                f"python3  PID 4821  {self.processes[0][-1]:.1f}%",
                "Inspect PID 4821 threads",
            ),
            (
                "queue",
                self.waiting,
                5,
                9,
                f"{self.waiting} tasks waiting",
                "Review queued tasks",
            ),
            (
                "heat",
                self.temp,
                80,
                95,
                f"CPU temperature {self.temp}°C",
                "Check load and cooling",
            ),
        ]
        changed = False
        for key, value, warning, critical, message, hint in checks:
            level = 2 if value >= critical else int(value >= warning)
            if level > self.levels.get(key, 0):
                self.alerts.appendleft(Alert(datetime.now(), level == 2, message, hint))
                changed = True
            self.levels[key] = level
        return changed

    def sample(self):
        self.cores = [
            max(3, min(98, round(0.8 * v + 0.2 * 32 + randint(-13, 13))))
            for v in self.cores
        ]
        self.step += 1
        # Brief simulated spikes exercise both alert levels.
        if self.step % 48 in (24, 25, 26):
            self.cores[2] = 97
        self.freq = [1.1 + v * 0.031 + uniform(-0.06, 0.06) for v in self.cores]
        usage = sum(self.cores) / 8
        system = usage * uniform(0.18, 0.29)
        self.history.append((usage - system, system, uniform(1, 4)))
        self.temp = round(39 + usage / 3 + uniform(-2, 2))
        self.load = 0.94 * self.load + 0.06 * usage * 0.08
        self.ctx = randint(10500, 15700)
        self.waiting = max(0, randint(-4, 3))
        for history, base in zip(self.processes, BASE):
            history.append(base * uniform(0.81, 1.12))
        if self.step % 48 in (10, 11, 12):
            self.processes[0][-1] = 87.2
        if self.step % 48 in (38, 39):
            self.waiting = 6
        return self.check_alerts()


def chart_samples(history, width):
    """Interpolate adjacent samples across the entire plot, including both ends."""
    data = list(history)
    for x in range(width):
        position = x * (len(data) - 1) / max(1, width - 1)
        left = int(position)
        fraction = position - left
        before = data[left]
        after = data[min(left + 1, len(data) - 1)]
        yield tuple(a + (b - a) * fraction for a, b in zip(before, after))


def chart(width, history, height, axis, p):
    """Stack three series with eighth-cell resolution at the top edge."""
    n = width - 5
    bars = []
    for a, b, c in chart_samples(history, n):
        bars.append([round(v * height * 8 / 100) for v in (a, a + b, a + b + c)])

    colors = p.bars
    for y in reversed(range(height)):
        grid = height <= 4 or (height - 1 - y) % 2 == 0
        label = f"{(y + 1) * 100 // height:3}%" if grid else "    "
        line = row((label + " ", p.dim))
        for bar in bars:
            if bar[2] <= y * 8:
                line.append("─" if grid else " ", p.grid)
                continue
            bottom = next(i for i, v in enumerate(bar) if v > y * 8)
            fill = min(8, bar[bottom] - y * 8)
            style = colors[bottom]
            if fill < 8 and bar[-1] >= (y + 1) * 8:
                style += " on " + colors[bottom + 1]
            elif fill < 8 and bar[-1] > bar[bottom]:
                fill = bar[-1] - y * 8
                style = colors[-1] if bottom == 1 else colors[bottom]
            # Paint the whole cell, including the spacing around the glyph.
            if fill == 8:
                style = f"{style} on {style}"
            line.append(BLOCKS[fill], style)
        yield line
    if not axis:
        return
    yield row(
        ("  0% ", p.dim),
        spread(n, *[row((s, p.dim)) for s in ("60s ago", "45s", "30s", "15s", "now")]),
    )


class Panel(Static):
    def __init__(self, key, title):
        super().__init__(id=key)
        self.border_title = title

    def render(self):
        w = max(26, self.content_size.width)
        lines = getattr(self, self.id)(w, self.app.sim)
        return Text("\n").join(lines)

    def details(self, w, sim):
        p = self.app.palette
        busy = max(range(8), key=sim.cores.__getitem__)
        peak = max(a + b for a, b, _ in sim.history)
        entries = [
            ("Model", "Intel Core i7-1165G7", p.text),
            ("Cores / threads", "4 / 8", p.blue),
            ("Busiest CPU", f"cpu{busy}   {sim.cores[busy]}%", p.green),
            ("Architecture", "x86_64", p.text),
            ("L3 cache", "12 MiB", p.text),
            ("Base/turbo", "2.80 / 4.70 GHz", p.blue),
            ("Governor", "schedutil", p.cyan),
            ("Online CPUs", "8 / 8", p.green),
            ("Peak usage · 60s", f"{peak:.1f}%", p.gold),
            ("I/O wait", f"{sim.history[-1][2]:.1f}%", p.gold),
        ]
        for key, value, color in entries[: self.content_size.height]:
            yield spread(w, row((key, p.dim)), row((value, color)))

    def overview(self, w, sim):
        p = self.app.palette
        user, system, wait = sim.history[-1]
        usage = user + system
        metrics = [
            ("CPU USAGE", f"{usage:.1f}%", p.green),
            ("FREQUENCY", f"{sum(sim.freq) / 8:.2f} GHz", p.blue),
            ("TEMPERATURE", f"{sim.temp}°C", p.green),
            ("LOAD AVG · 1m", f"{sim.load:.2f}", p.purple),
            ("CTX / SEC", f"{sim.ctx:,}", p.cyan),
        ]
        h = self.content_size.height
        compact = h <= 5
        if w < 66:
            values = [row((v, c)) for _, v, c in metrics]
            if not compact:
                yield spread(
                    w,
                    *[
                        row((label, p.dim))
                        for label in ("CPU", "GHz", "TEMP", "LOAD", "CTX/s")
                    ],
                )
            values[1] = row((metrics[1][1].split()[0] + "G", p.blue))
            yield spread(w, *values)
        elif compact:
            yield spread(
                w,
                *[
                    row((label + " ", p.dim), (m[1], m[2]))
                    for label, m in zip(
                        ("CPU", "Freq", "Temp", "Load", "Ctx/s"), metrics
                    )
                ],
            )
        elif w >= 78:
            size = (w - 12) // 5
            for k in (0, 1):
                yield row((" │ ", p.line)).join(
                    row((m[k].ljust(size), p.dim if k == 0 else "bold " + m[2]))
                    for m in metrics
                )
        else:
            for group in (metrics[:3], metrics[3:]):
                yield spread(
                    w, *[row((m[0], p.dim), (" " + m[1], m[2])) for m in group]
                )
        axis = h >= 6
        plot_height = h - (1 if compact else 2) - 1 - int(axis)
        if plot_height == 1:
            yield row(
                ("60s ", p.dim),
                (
                    "".join(
                        BLOCKS[min(8, max(1, round(sum(s) * 0.08)))]
                        for s in chart_samples(sim.history, w - 8)
                    ),
                    p.green,
                ),
                (" now", p.dim),
            )
        else:
            yield from chart(w, sim.history, max(2, plot_height), axis, p)
        legend = row(
            (f"■ User {user:.1f}%   ", p.green),
            (f"■ System {system:.1f}%   ", p.blue),
            (f"■ I/O Wait {wait:.1f}%   ", p.gold),
            (f"■ Idle {100 - usage - wait:.1f}%", p.dim),
        )
        if legend.cell_len > w:
            legend = spread(
                w,
                *[
                    row((f"{name} {v:.0f}%", color))
                    for name, v, color in (
                        ("Usr", user, p.green),
                        ("Sys", system, p.blue),
                        ("IO", wait, p.gold),
                        ("Idle", 100 - usage - wait, p.dim),
                    )
                ],
            )
        yield row(" " * max(0, (w - legend.cell_len) // 2), legend)

    def cores(self, w, sim):
        p = self.app.palette
        yield spread(
            w, row(("CORE", p.dim)), row(("UTILIZATION", p.dim)), row(("GHz", p.dim))
        )
        n = w - 19
        for i, (value, ghz) in enumerate(zip(sim.cores, sim.freq)):
            filled = round(n * value / 100)
            bar = row(("■" * filled, p.green), ("■" * (n - filled), p.empty))
            yield row(
                (f"cpu{i}   ", p.blue),
                bar,
                (f"{value:5}%", p.green),
                (f"{ghz:6.2f}", p.dim),
            )
        yield spread(
            w,
            row(("Min ", p.dim), (f"{min(sim.cores)}%", p.green)),
            row(("Avg ", p.dim), (f"{sum(sim.cores) / 8:.0f}%", p.blue)),
            row(("Max ", p.dim), (f"{max(sim.cores)}%", p.gold)),
        )

    def scheduler(self, w, sim):
        p = self.app.palette
        yield spread(
            w, row(("RUN QUEUE", p.dim)), row((f"{sim.waiting} waiting", p.green))
        )
        size = (w - 4) // 5
        for edge in ("┊┊",):
            slots = []
            for i in range(5):
                active = i < sim.waiting
                middle = str(6100 + i) if active else "·"
                content = middle.center(size - 2) if edge == "┊┊" else "┄" * (size - 2)
                slots.append(
                    row((edge[0] + content + edge[1], p.gold if active else p.line))
                )
            yield spread(w, *slots)
        yield spread(w, row(("PROCESS DISPATCH", p.dim)), row(("PID → CPU", p.dim)))
        elapsed = monotonic() - sim.start
        for i, color in enumerate((p.green, p.purple, p.gold, p.green, p.dim, p.dim)):
            n = w - 19
            track = row()
            pos = int(
                ((elapsed / (4 + i * 0.53) + (0.3, 0.36, 0.98, 0.01, 0, 0)[i]) % 1) * n
            )
            for j in range(n):
                if i < 4 and j == pos:
                    track.append("●", color)
                elif i < 4 and j == pos - 2:
                    track.append("━", color)
                else:
                    track.append("─" if j % 2 == 0 else " ", p.line)
            pid = f"PID {PIDS[i]}" if i < 4 else "—"
            yield row(
                (pid.ljust(10), p.text if i < 4 else p.dim),
                track,
                (f" [ cpu{CPUS[i]} ]", p.green if i == 2 else p.blue),
            )
        yield spread(
            w,
            row(("Running ", p.dim), ("3", p.green)),
            row(("Waiting ", p.dim), (str(sim.waiting), p.gold)),
            row(("Blocked ", p.dim), ("2", p.red)),
        )


class ProcessText(Static):
    def render(self):
        return Text("\n").join(
            self.lines_for_width(self.content_size.width, self.app.sim)
        )

    def lines_for_width(self, w, sim):
        p = self.app.palette
        w = max(40, w)
        sizes = [int((w - 2) * f) for f in (0.115, 0.24, 0.115, 0.115, 0.125)]
        if w < 65:
            sizes = [5, min(16, w - 30), 6, 5, 3]
        sizes.append(w - 2 - sum(sizes))

        def columns(values, colors):
            if w < 65:
                values[1] = values[1][: sizes[1] - 1]
                values[4] = values[4][:1]
                values[5] = values[5][-sizes[5] :]

            return row(
                " ", *((v.ljust(s), c) for v, s, c in zip(values, sizes, colors)), " "
            )

        if self.id == "heading":
            yield columns(
                ["PID", "PROCESS", "CPU%", "CORE", "STATE", "HISTORY"], [p.dim] * 6
            )
            return
        for rank, i in enumerate(
            sorted(range(len(PIDS)), key=lambda j: -sim.processes[j][-1])
        ):
            history = sim.processes[i]
            value = history[-1]
            spark = "".join(BLOCKS[max(1, min(8, round(v * 0.08)))] for v in history)
            line = columns(
                [
                    str(PIDS[i]),
                    NAMES[i],
                    f"{value:.1f}",
                    f"cpu{CPUS[i]}",
                    "R" if i < 3 else "S",
                    spark,
                ],
                [
                    p.dim,
                    p.text,
                    p.gold if value >= 60 else p.green,
                    p.blue,
                    p.green if i < 3 else p.dim,
                    p.green,
                ],
            )
            if rank == 0 or rank % 2:
                line.stylize_before("on " + (p.first if rank == 0 else p.stripe))
            yield line


class Monitor(App):
    CSS = """
    Screen { background: #0e1116; color: #d1d9df; padding: 0 1; overflow: hidden; }

    Screen.day { background: #ffffff; color: #182a38; }
    #title { height: 1; }
    Panel, #processes, #alerts {
        background: transparent;
        border: round #485667;
        border-title-color: #96bfe7;
        border-title-style: bold;
        padding: 0 1;
    }
    .day Panel, .day #processes, .day #alerts {
        border: round #91a5b4;
        border-title-color: #184f7e;
    }
    .day #list, .day #events {
        scrollbar-color: #608d83; scrollbar-background: #e3ecef;
        scrollbar-color-hover: #23745d; scrollbar-color-active: #15548b;
    }
    #overview, #processes {width: 2fr; margin-right: 1;}
    #overview, #details {height: 100%;}
    #alerts, #details {width: 1fr; min-width: 32;}
    #bottom, #alerts {height: 1fr;}
    #events, #events:focus {background: transparent; border: none; padding: 0;}
    #events > .option-list--option {padding: 0;}
    #events > .option-list--option-highlighted, #events > .option-list--option-hover {background: #1b2b36; color: #d1d9df;}
    .day #events > .option-list--option-highlighted, .day #events > .option-list--option-hover {background: #e4eef4; color: #182a38;}
    #counts {height: 1;}
    #heading {height: 1; margin-right: 1;}
    #list, #events {height: 1fr; overflow-x: hidden; overflow-y: auto;
        scrollbar-size: 1 1; scrollbar-gutter: stable;
        scrollbar-color: #527267; scrollbar-background: #1b2429;
        scrollbar-color-hover: #69d4a7; scrollbar-color-active: #80baf0;}
    #rows {height: auto; width: 100%;}
    .short Panel {border-bottom: none;}
    .short #processes, .short #alerts {border-bottom: none;}
    .short #middle, .short #scheduler, .short #cores {height: 11;}
    Horizontal {height: 12;}
    #cores {height: 12; width: 1fr; margin-right: 1;}
    #scheduler {height: 12; width: 1fr;}

    """
    palette = DARK
    BOXES = ("overview", "details", "cores", "scheduler", "processes", "alerts")
    BINDINGS: ClassVar = [
        *((str(i), f"toggle_box({i})", name) for i, name in enumerate(BOXES, 1)),
        ("0", "show_all", "Show all"),
        ("b", "boxes", "Side panels"),
        ("q", "quit", "Quit"),
        ("t", "toggle_palette", "Light / Dark"),
    ]

    def action_toggle_box(self, number):
        box = self.query_one("#" + self.BOXES[number - 1])
        box.display = not box.display
        self.layout_boxes()
        if box.id in ("alerts", "processes"):
            if box.display:
                self.query_one("#events" if box.id == "alerts" else "#list").focus()
            else:
                self.action_boxes()

    def action_show_all(self):
        for name in self.BOXES:
            self.query_one("#" + name).display = True
        self.layout_boxes()
        self.query_one("#list").focus()

    def action_boxes(self):
        events = self.query_one("#events")
        if self.query_one("#alerts").display and not events.has_focus:
            events.focus()
        elif self.query_one("#processes").display:
            self.query_one("#list").focus()

    def layout_boxes(self, height=None):
        for group in ("top", "middle", "bottom"):
            container = self.query_one("#" + group)
            left, right = container.children
            container.display = left.display or right.display
            left.styles.margin = (0, int(right.display), 0, 0)

        if self.query_one("#scheduler").display:
            self.animation.resume()
        else:
            self.animation.pause()

        h = height or self.size.height
        short = h < 29
        self.screen.set_class(short, "short")
        middle = (11 if short else 12) if self.query_one("#middle").display else 0
        space = h - 1 - middle
        if self.query_one("#bottom").display:
            space = min(12, space - (8 if short else 9))
        self.query_one("#top").styles.height = max(4, space)
        for panel in self.query(Panel):
            if panel.display:
                panel.refresh()
        if self.query_one("#alerts").display:
            self.show_log()
        if self.query_one("#processes").display:
            self.query_one("#rows").refresh()
        self.call_after_refresh(self.update_title)

    def show_log(self):
        p = self.palette
        events = self.query_one("#events", OptionList)
        old_scroll = events.scroll_y
        selected = getattr(self, "displayed", [])
        index = events.highlighted or 0
        current = selected[index] if selected and index < len(selected) else None
        self.displayed = list(self.sim.alerts)
        warnings = criticals = 0
        options = []
        for alert in self.displayed:
            if not alert.seen:
                criticals += int(alert.critical)
                warnings += int(not alert.critical)
            severity = "CRITICAL" if alert.critical else "WARNING"
            color = p.red if alert.critical else p.gold
            options.append(
                row(
                    (alert.time.strftime("%H:%M:%S") + "  ", p.dim),
                    (severity, "bold " + color),
                    ("  ACK" if alert.seen else "", p.green),
                    ("\n" + alert.message, p.text),
                    ("\n→ " + alert.hint, p.dim),
                )
            )
        self.query_one("#counts", Static).update(
            row(
                (f"{criticals} CRIT  ", p.red),
                (f"{warnings} WARN", p.gold),
                ("  Enter: ACK", p.dim),
            )
        )
        events.set_options(options)
        if current and current in self.displayed and (events.has_focus or old_scroll):
            new_index = self.displayed.index(current)
            events.highlighted = new_index
            events.scroll_to(y=old_scroll + 3 * (new_index - index), animate=False)
        else:
            events.highlighted = 0
            events.scroll_home(animate=False)

    def on_option_list_option_selected(self, event):
        alert = self.displayed[event.option_index]
        alert.seen = True
        self.show_log()

    def action_toggle_palette(self):
        self.palette = LIGHT if self.palette is DARK else DARK
        self.apply_palette()

    def apply_palette(self):
        self.screen.set_class(self.palette is LIGHT, "day")
        self.update_title()
        self.show_log()
        for widget in self.query("Panel, ProcessText"):
            widget.refresh()

    def compose(self) -> ComposeResult:
        self.sim = Simulation()
        yield Static(id="title")
        with Horizontal(id="top"):
            yield Panel("overview", "CPU OVERVIEW ── 8 LOGICAL CPUs")
            yield Panel("details", "CPU INFO · SIM")
        with Horizontal(id="middle"):
            yield Panel("cores", "PER-CORE UTILIZATION")
            yield Panel("scheduler", "CPU SCHEDULER")
        with Horizontal(id="bottom"):
            with Vertical(id="processes"):
                yield ProcessText(id="heading")
                with VerticalScroll(id="list"):
                    yield ProcessText(id="rows")
            with Vertical(id="alerts"):
                yield Static(id="counts")
                yield OptionList(id="events", markup=False)

    def on_mount(self):
        self.query_one("#alerts").border_title = "ALERT LOG · SIM"
        self.query_one("#processes").border_title = "TOP PROCESSES"
        self.query_one("#list").focus()
        self.apply_palette()
        self.set_interval(1, self.tick)
        self.animation = self.set_interval(0.12, self.query_one("#scheduler").refresh)
        self.layout_boxes()

    def on_resize(self, event):
        if hasattr(self, "animation"):
            self.layout_boxes(event.size.height)

    def update_title(self):
        p = self.palette
        title = self.query_one("#title", Static)
        title.update(
            spread(
                title.content_size.width,
                row(
                    ("lsmon", "bold " + p.green),
                    (" │ ", p.dim),
                    ("CPU Monitor ", p.text),
                    ("v0.2.1", p.dim),
                    (
                        "  B · Alerts",
                        p.blue,
                    ),
                ),
                row(
                    ("● LIVE SIM", p.green),
                    (" │ ", p.dim),
                    (datetime.now().strftime("%H:%M:%S"), p.text),
                ),
            )
        )

    def tick(self):
        if self.sim.sample() and self.query_one("#alerts").display:
            self.show_log()
        if self.query_one("#processes").display:
            self.query_one("#rows").refresh()
        self.update_title()
        for panel in self.query(Panel):
            if panel.display:
                panel.refresh()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Simulated CPU monitor. T toggles colors, Q quits."
    )
    parser.add_argument("--theme", choices=("light", "dark"), default="dark")
    mode = parser.parse_args().theme
    monitor = Monitor(ansi_color=False)
    if mode == "light":
        monitor.palette = LIGHT
    monitor.run()
