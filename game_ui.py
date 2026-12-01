import ctypes
import os
import sys
from pathlib import Path

import pygame

from auto_strategies import STRATEGIES
from board_view import draw_board


CANVAS_SIZE = (1080, 730)
MANUAL_SPEEDS = (0.5, 1.0, 2.0)
SPEED_OPTIONS = {"manual": MANUAL_SPEEDS, "ai": (*MANUAL_SPEEDS, 4.0, 8.0)}
BACKGROUND = (13, 22, 38)
PANEL = (23, 35, 55)
SURFACE = (30, 46, 69)
BORDER = (54, 74, 100)
TEXT = (238, 245, 252)
MUTED = (171, 190, 212)
MINT = (128, 234, 189)
MINT_DARK = (29, 63, 58)
INK = (17, 45, 37)
FONT_PATH = Path(__file__).resolve().parent / "assets" / "SnakeUISans.ttf"

PRIMARY_LABELS = {
    "ready": "开始游戏",
    "loading": "正在加载",
    "playing": "暂停",
    "paused": "继续游戏",
    "finished": "再来一局",
    "error": "重试",
}


def enable_high_dpi():
    if sys.platform != "win32":
        return
    os.environ.setdefault("SDL_WINDOWS_DPI_AWARENESS", "permonitorv2")
    user32 = ctypes.windll.user32
    try:
        user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
    except AttributeError:
        user32.SetProcessDPIAware()


def initial_window_size():
    desktop_width, desktop_height = pygame.display.get_desktop_sizes()[0]
    dpi_scale = 1.0
    if sys.platform == "win32":
        get_dpi = getattr(ctypes.windll.user32, "GetDpiForSystem", None)
        if get_dpi is not None:
            dpi_scale = max(1.0, get_dpi() / 96)
    width, height = CANVAS_SIZE
    scale = min(dpi_scale, max(1, desktop_width - 44) / width, max(1, desktop_height - 100) / height)
    return max(1, round(width * scale)), max(1, round(height * scale))


class GameInterface:
    def __init__(self):
        self.canvas = None
        self.scale = 1
        self.board = pygame.Rect(32, 112, 520, 520)
        self.controls = {
            "manual": pygame.Rect(595, 60, 213, 38),
            "ai": pygame.Rect(821, 60, 213, 38),
            "primary": pygame.Rect(595, 334, 264, 45),
            "restart": pygame.Rect(871, 334, 163, 45),
            "speed_0": pygame.Rect(696, 395, 104, 35),
            "speed_1": pygame.Rect(812, 395, 104, 35),
            "speed_2": pygame.Rect(928, 395, 106, 35),
            "auto_replay": pygame.Rect(595, 443, 439, 39),
        }
        for index, key in enumerate(STRATEGIES):
            self.controls[key] = pygame.Rect(595 + 226 * (index % 2), 141 + 43 * (index // 2), 213, 36)
        self._controls_by_mode = {
            "manual": {name: rect for name, rect in self.controls.items() if name != "auto_replay"},
            "ai": {
                **self.controls,
                **{f"speed_{index}": pygame.Rect(696 + 69 * index, 395, 62, 35)
                   for index in range(len(SPEED_OPTIONS["ai"]))},
            },
        }
        self.fonts = {}
        self.descriptions = {}
        self.hovered = None

    def _viewport(self, window):
        width, height = window.get_size()
        scale = min(width / CANVAS_SIZE[0], height / CANVAS_SIZE[1])
        rect = pygame.Rect(
            (0, 0),
            (max(1, round(CANVAS_SIZE[0] * scale)), max(1, round(CANVAS_SIZE[1] * scale))),
        )
        rect.center = window.get_rect().center
        return rect

    def canvas_point(self, point, window):
        viewport = self._viewport(window)
        if not viewport.collidepoint(point):
            return None
        return (
            (point[0] - viewport.left) * CANVAS_SIZE[0] // viewport.width,
            (point[1] - viewport.top) * CANVAS_SIZE[1] // viewport.height,
        )

    def controls_for(self, mode):
        return self._controls_by_mode[mode]

    def action_at(self, point, window, mode):
        point = self.canvas_point(point, window)
        if point is None:
            return None
        return next(
            (name for name, rect in self.controls_for(mode).items() if rect.collidepoint(point)),
            None,
        )

    def set_hover(self, action):
        changed = action != self.hovered
        self.hovered = action
        return changed

    def _prepare_canvas(self, size):
        if self.canvas is not None and self.canvas.get_size() == size:
            return
        self.canvas = pygame.Surface(size)
        self.scale = min(size[0] / CANVAS_SIZE[0], size[1] / CANVAS_SIZE[1])
        for key, (font_size, bold) in {
            "title": (41, True), "score": (30, True), "heading": (21, True),
            "control": (16, True), "small": (14, False),
        }.items():
            font = pygame.font.Font(str(FONT_PATH), max(1, round(font_size * self.scale)))
            font.set_bold(bold)
            self.fonts[key] = font
        self.descriptions.clear()

    def draw(self, window, game, board_game):
        viewport = self._viewport(window)
        self._prepare_canvas(viewport.size)
        self.canvas.fill(BACKGROUND)
        self._text("贪吃蛇", "title", midleft=(32, 62))
        stats = board_game.stats
        self._score_card(pygame.Rect(275, 27, 131, 67), "得分", stats.score)
        self._score_card(pygame.Rect(421, 27, 131, 67), "最高分", stats.high_score)

        frame = self.board.inflate(14, 14)
        self._panel(frame, SURFACE, 12)
        draw_board(board_game, self.canvas.subsurface(self._rect(self.board)))
        self._draw_overlay(game)

        shortcuts = "空格 播放 / 暂停   R 重开"
        if game.mode == "manual":
            shortcuts = "方向键 / WASD 移动   " + shortcuts
        self._text(shortcuts, "small", MUTED, topleft=(32, 657))

        self._panel(pygame.Rect(575, 22, 479, 688), PANEL, 16)
        self._text("游戏模式", "control", topleft=(595, 34))
        self._button("manual", "手动", selected=game.mode == "manual")
        self._button("ai", "自动", selected=game.mode == "ai")

        self._text("自动策略", "control", topleft=(595, 115))
        for key, strategy in STRATEGIES.items():
            self._button(
                key, f"{strategy.number}  {strategy.label}",
                selected=game.mode == "ai" and game.strategy == key, radio=True,
            )
        explanation = STRATEGIES[game.strategy].description if game.mode == "ai" else "选择一种策略即可切换到自动模式。"
        self._draw_description(explanation)

        self._button("primary", PRIMARY_LABELS[game.phase], primary=game.phase != "loading")
        self._button("restart", "重新开局")
        self._text("速度", "control", midleft=(595, 413))
        controls = self.controls_for(game.mode)
        for index, speed in enumerate(SPEED_OPTIONS[game.mode]):
            action = f"speed_{index}"
            self._button(action, f"{speed:g}×", selected=game.speed == speed, rect=controls[action])
        if game.mode == "ai":
            self._draw_auto_replay(game.auto_replay)
        self._draw_leaderboard(stats.high_scores)

        window.fill(BACKGROUND)
        window.blit(self.canvas, viewport.topleft)
        pygame.display.flip()

    def _point(self, coordinates):
        return tuple(round(value * self.scale) for value in coordinates)

    def _rect(self, rect):
        left, top = self._point(rect.topleft)
        right, bottom = self._point(rect.bottomright)
        return pygame.Rect(left, top, max(1, right - left), max(1, bottom - top))

    def _text(self, text, font, color=TEXT, **position):
        glyph = self.fonts[font].render(str(text), True, color)
        position = {anchor: self._point(value) for anchor, value in position.items()}
        self.canvas.blit(glyph, glyph.get_rect(**position))

    def _panel(self, rect, color, radius, border=BORDER):
        pixels = self._rect(rect)
        radius = round(radius * self.scale)
        pygame.draw.rect(self.canvas, color, pixels, border_radius=radius)
        pygame.draw.rect(self.canvas, border, pixels, max(1, round(self.scale)), border_radius=radius)

    def _button(self, action, text, *, selected=False, primary=False, radio=False, rect=None):
        if rect is None:
            rect = self.controls[action]
        hover = action == self.hovered
        if primary:
            self._panel(rect, (161, 247, 208) if hover else MINT, 8, border=MINT)
            color = INK
        elif selected:
            self._panel(rect, MINT_DARK, 8, border=MINT)
            color = MINT
        else:
            self._panel(rect, (43, 62, 89) if hover else SURFACE, 8)
            color = TEXT
        if radio:
            pygame.draw.circle(
                self.canvas, MINT if selected else MUTED,
                self._point((rect.left + 16, rect.centery)),
                max(2, round(4 * self.scale)),
                0 if selected else max(1, round(self.scale)),
            )
            self._text(text, "control", color, midleft=(rect.left + 31, rect.centery))
        else:
            self._text(text, "control", color, center=rect.center)

    def _draw_description(self, description):
        if description not in self.descriptions:
            lines = []
            line = ""
            max_width = round(438 * self.scale)
            for character in description:
                if line and self.fonts["small"].size(line + character)[0] > max_width:
                    lines.append(line)
                    line = ""
                line += character
            self.descriptions[description] = lines + [line]
        for index, line in enumerate(self.descriptions[description]):
            self._text(line, "small", MUTED, topleft=(595, 272 + 21 * index))

    def _score_card(self, rect, label, score):
        self._panel(rect, SURFACE, 9)
        self._text(label, "small", MUTED, topleft=(rect.x + 12, rect.y + 5))
        self._text(score, "score", midleft=(rect.x + 11, rect.y + 45))

    def _draw_auto_replay(self, enabled):
        rect = self.controls["auto_replay"]
        self._panel(rect, (42, 62, 88) if self.hovered == "auto_replay" else SURFACE, 8)
        self._text("结束后自动重开", "control", midleft=(rect.left + 13, rect.centery))
        track = pygame.Rect(rect.right - 50, rect.centery - 9, 37, 18)
        pygame.draw.rect(self.canvas, MINT if enabled else BORDER,
                         self._rect(track), border_radius=round(9 * self.scale))
        pygame.draw.circle(
            self.canvas, INK if enabled else TEXT,
            self._point((track.right - 9 if enabled else track.left + 9, track.centery)),
            max(1, round(6 * self.scale)),
        )

    def _draw_leaderboard(self, records):
        self._text("排行榜", "heading", topleft=(595, 494))
        if not records:
            self._text("还没有记录", "small", MUTED, topleft=(595, 533))
            return

        for index, record in enumerate(records[:5]):
            row = pygame.Rect(595, 530 + 32 * index, 439, 27)
            pygame.draw.rect(self.canvas, SURFACE, self._rect(row), border_radius=round(5 * self.scale))
            automatic = str(record.get("mode", "")).upper() == "AI"
            strategy_key = record.get("strategy")
            strategy = STRATEGIES.get(strategy_key) if isinstance(strategy_key, str) else None
            mode = "手动"
            if automatic:
                number = strategy.number if strategy is not None else "--"
                mode = f"自动 {number}"
            self._text(index + 1, "small", MUTED, midleft=(row.left + 10, row.centery))
            self._text(mode, "small", MINT if automatic else TEXT, midleft=(row.left + 40, row.centery))
            self._text(record.get("time", "")[:16], "small", MUTED,
                       midleft=(row.left + 126, row.centery))
            self._text(record["score"], "control", midright=(row.right - 12, row.centery))

    def _draw_overlay(self, game):
        if game.phase == "finished":
            title = "满分通关" if game.won else "本局结束"
            subtitle = "即将自动开始下一局" if game.mode == "ai" and game.auto_replay else "选择再来一局即可重新开始"
        elif game.phase == "paused":
            title, subtitle = "已暂停", "按空格或选择继续游戏"
        elif game.phase == "loading":
            title, subtitle = "正在加载 AI 模型", "加载完成后自动开始"
        elif game.phase == "error":
            title, subtitle = "策略启动失败", "检查依赖或模型文件后重试，也可换用其他策略"
        else:
            return

        rect = pygame.Rect(0, 0, 400, 100)
        rect.center = self.board.center
        self._panel(rect, PANEL, 14)
        self._text(title, "heading", midtop=(rect.centerx, rect.top + 15))
        self._text(subtitle, "small", MUTED, midtop=(rect.centerx, rect.top + 53))
