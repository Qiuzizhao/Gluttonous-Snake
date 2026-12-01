import random

import pygame
from pygame import gfxdraw
from pygame.sprite import Sprite

from cell import Cell


def fill_granary(game, choose_index=random.randrange):
    missing = game.settings.food_number - len(game.granary)
    if missing <= 0:
        return

    head = game.snake.head
    occupied = {(head.row, head.col)}
    occupied.update((cell.row, cell.col) for cell in game.snake.body)
    occupied.update((food.row, food.col) for food in game.granary)
    free_cells = [
        (row, col)
        for row in range(game.settings.ROW)
        for col in range(game.settings.COL)
        if (row, col) not in occupied
    ]

    for _ in range(min(missing, len(free_cells))):
        row, col = free_cells.pop(choose_index(len(free_cells)))
        game.granary.add(Food(game, row, col))


class Food(Sprite):
    """表示单个食物的格子与外观。"""

    def __init__(self, game, row, col):
        super().__init__()
        self.screen = game.screen
        self.row = row
        self.col = col
        self.cell = Cell(row, col, game)

    def draw_food(self, screen=None):
        if screen is None:
            screen = self.screen
        settings = self.cell.settings
        cw = screen.get_width() / settings.COL
        ch = screen.get_height() / settings.ROW
        center_x = (self.col + 0.5) * cw
        center_y = (self.row + 0.52) * ch
        radius = min(cw, ch) * 0.38
        x, y = round(center_x), round(center_y)
        glow = max(1, round(radius * 1.13))
        gfxdraw.aacircle(screen, x, y, glow, (255, 133, 150))
        self._draw_circle(screen, center_x, center_y, radius, (255, 74, 104))
        self._draw_circle(screen, center_x - 0.3 * radius, center_y - 0.31 * radius,
                          0.26 * radius, (255, 178, 193))
        leaf = [
            (x, y - radius),
            (x + 0.42 * radius, y - 1.31 * radius),
            (x + 0.77 * radius, y - 1.09 * radius),
            (x + 0.25 * radius, y - 0.79 * radius),
        ]
        pygame.draw.polygon(screen, (66, 189, 111), leaf)
        pygame.draw.line(screen, (119, 78, 43), (x, y - 0.84 * radius),
                         (x + 0.12 * radius, y - 1.25 * radius), max(1, round(radius * 0.12)))

    @staticmethod
    def _draw_circle(screen, x, y, radius, color):
        x, y, radius = round(x), round(y), max(1, round(radius))
        gfxdraw.aacircle(screen, x, y, radius, color)
        gfxdraw.filled_circle(screen, x, y, radius, color)
