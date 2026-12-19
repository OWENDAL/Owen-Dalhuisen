from datetime import datetime
import os
import random
import sys
import time


def ease_in_out_cubic(t: float) -> float:
    if t < 0.5:
        return 4.0 * t * t * t
    return 1.0 - ((-2.0 * t + 2.0) ** 3) / 2.0


class ConsoleTextReveal:

    def __init__(self, width: int = 76, height: int = 17):
        self.width = width
        self.height = height
        self.cx = width // 2
        self.cy = height // 2
        self.ansi = self._supports_ansi()

    def _supports_ansi(self) -> bool:
        if not sys.stdout.isatty():
            return False
        if os.name == "nt":
            try:
                import ctypes

                kernel32 = ctypes.windll.kernel32
                handle = kernel32.GetStdHandle(-11)
                mode = ctypes.c_uint32()
                if kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
                    kernel32.SetConsoleMode(handle, mode.value | 0x0004)
                    return True
            except Exception:
                return False
        term = os.environ.get("TERM", "").lower()
        return term not in ("", "dumb")

    def _color(self, text: str, code: str) -> str:
        if not self.ansi:
            return text
        return f"\033[{code}m{text}\033[0m"

    def _center_line(self, line: str) -> str:
        inner_w = self.width - 2
        pad = max(2, (inner_w - len(line)) // 2)
        return (" " * pad + line)[:inner_w]

    def _build_frame(
        self,
        centered_lines: list[str],
        start_y: int,
        pct: int = 100,
        progress: float = 1.0,
        lock_times: list[list[float]] | None = None,
        last_glyph: list[list[str]] | None = None,
        scramble_pool: str = "",
        step: int = 0,
    ) -> str:
        inner_w = self.width - 2
        grid = [[" " for _ in range(self.width)] for _ in range(self.height)]
        top = "+" + "-" * inner_w + "+"
        bot = "+" + "-" * inner_w + "+"
        grid[0] = list(top)
        grid[self.height - 1] = list(bot)
        for y in range(1, self.height - 1):
            grid[y][0] = "|"
            grid[y][self.width - 1] = "|"

        title = " ШУТКА "
        t_start = max(2, self.cx - len(title) // 2)
        for i, ch in enumerate(title):
            if t_start + i < self.width - 1:
                grid[1][t_start + i] = self._color(ch, "96;1")

        for r_idx, s in enumerate(centered_lines):
            y = start_y + r_idx
            if not (1 <= y < self.height - 1):
                continue
            for c_idx, ch in enumerate(s):
                if ch == " ":
                    continue
                x = 1 + c_idx
                if not (1 <= x < self.width - 1):
                    continue

                if lock_times is None or last_glyph is None:
                    col = "96;1" if ch.isdigit() or ch == ":" else "97;1"
                    grid[y][x] = self._color(ch, col)
                else:
                    lock_at = lock_times[r_idx][c_idx]
                    if progress >= lock_at:
                        recently_locked = (progress - lock_at) < 0.065
                        col = "96;1" if recently_locked else "97;1"
                        grid[y][x] = self._color(ch, col)
                    else:
                        if step % 2 == 0:
                            last_glyph[r_idx][c_idx] = random.choice(scramble_pool)
                        glyph = last_glyph[r_idx][c_idx]
                        if progress > lock_at * 0.72:
                            col = "96"
                        elif progress > lock_at * 0.35:
                            col = "36"
                        else:
                            col = "34"
                        grid[y][x] = self._color(glyph, col)

        bar_len = 28
        blocks = [" ", "▏", "▎", "▍", "▌", "▋", "▊", "▉", "█"]
        exact_fill = (pct / 100.0) * bar_len
        full_blocks = int(exact_fill)
        rem = exact_fill - full_blocks
        frac_idx = min(len(blocks) - 1, int(rem * len(blocks)))

        bar = "█" * full_blocks
        if full_blocks < bar_len:
            bar += blocks[frac_idx]
            bar += "░" * max(0, bar_len - full_blocks - 1)

        status = f" [{bar}] {pct:3d}% "
        s_col = "92;1" if pct == 100 else "36"
        s_start = max(2, self.cx - len(status) // 2)
        for i, ch in enumerate(status):
            if s_start + i < self.width - 1:
                grid[self.height - 2][s_start + i] = self._color(ch, s_col)

        return "\n".join("".join(row) for row in grid)

    def run(
        self,
        prefix_lines: list[str],
        quote_template: str,
        steps: int = 110,
        fps: float = 40.0,
    ):
        scramble_pool = (
            "░▒▓█╬┼¤§#?*/+~0123456789"
            "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
            "αβγδεζηθλμξπσωφψΩ"
            "•◦∙▪▫◆◇◈✦✧✩✪✫"
            "╱╲╳═║╔╗╚╝╠╣╦╩╬"
        )
        delay = 1.0 / fps

        now_str = datetime.now().strftime("%H:%M:%S")
        raw_lines = prefix_lines + [quote_template.format(time=now_str)]
        centered_lines = [self._center_line(line) for line in raw_lines]

        non_space_count = sum(1 for s in centered_lines for ch in s if ch != " ")
        lock_times = []
        idx = 0
        for s in centered_lines:
            row_times = []
            for ch in s:
                if ch == " ":
                    row_times.append(0.0)
                else:
                    base = (idx / max(1, non_space_count)) * 0.86
                    jitter = random.uniform(-0.045, 0.045)
                    row_times.append(max(0.04, min(0.96, base + jitter)))
                    idx += 1
            lock_times.append(row_times)

        last_glyph = [
            [random.choice(scramble_pool) for _ in range(len(s))]
            for s in centered_lines
        ]

        if self.ansi:
            sys.stdout.write("\033[2J\033[?25l")
            sys.stdout.flush()

        start_y = max(3, self.cy - len(centered_lines) // 2)

        try:
            for step in range(steps + 1):
                raw_t = step / steps
                progress = ease_in_out_cubic(raw_t)
                pct = int(round(progress * 100))

                rendered = self._build_frame(
                    centered_lines=centered_lines,
                    start_y=start_y,
                    pct=pct,
                    progress=progress,
                    lock_times=lock_times,
                    last_glyph=last_glyph,
                    scramble_pool=scramble_pool,
                    step=step,
                )
                if self.ansi:
                    sys.stdout.write("\033[H" + rendered + "\n")
                    sys.stdout.flush()
                else:
                    print(rendered)

                time.sleep(delay)

            last_second = None
            while True:
                current_time = datetime.now().strftime("%H:%M:%S")
                if current_time != last_second:
                    last_second = current_time
                    live_lines = [
                        self._center_line(line)
                        for line in (prefix_lines + [quote_template.format(time=current_time)])
                    ]
                    rendered = self._build_frame(
                        centered_lines=live_lines,
                        start_y=start_y,
                        pct=100,
                    )
                    if self.ansi:
                        sys.stdout.write("\033[H" + rendered + "\n")
                        sys.stdout.flush()
                    else:
                        print(rendered)
                time.sleep(0.1)
        except KeyboardInterrupt:
            pass
        finally:
            if self.ansi:
                sys.stdout.write("\033[?25h\n")
                sys.stdout.flush()


if __name__ == "__main__":
    joke_prefix = [
        "Взял часы с кукушкой, где время узнаётся по кнопке.",
        "Нажимаю, открывается дверца, вылезает птичка,",
        "включает мой телефон и говорит: ",
    ]
    joke_quote = "— Ну, если верить телефону, сейчас {time}."
    ConsoleTextReveal().run(joke_prefix, joke_quote)
