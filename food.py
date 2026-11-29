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

    def draw_food(self):
        '''在屏幕上绘制食物（苹果）'''
        #计算格子的中心坐标
        center_x = self.cell.col * self.cell.cell_width + self.cell.cell_width / 2
        center_y = self.cell.row * self.cell.cell_height + self.cell.cell_height / 2
        radius = min(self.cell.cell_width, self.cell.cell_height) / 2 - 4

        # 柔和外发光
        glow_color = (255, 95, 125)
        self._draw_aa_ring((center_x, center_y), radius + 3, glow_color, 2)

        # 苹果主体
        apple_color = (255, 74, 104)
        self._draw_aa_circle((center_x, center_y), radius, apple_color)

        # 顶部凹陷
        self._draw_aa_circle((center_x, center_y - radius * 0.6), radius * 0.35, (200, 40, 70))

        # 高光
        highlight_color = (255, 175, 190)
        self._draw_aa_circle((center_x - radius * 0.35, center_y - radius * 0.35), radius * 0.25, highlight_color)

        # 苹果叶子
        leaf_color = (80, 200, 120)
        leaf_points = [
            (center_x, center_y - radius + 1),
            (center_x + radius * 0.45, center_y - radius - 6),
            (center_x + radius * 0.75, center_y - radius + 1),
            (center_x + radius * 0.25, center_y - radius + 7)
        ]
        pygame.draw.polygon(self.screen, leaf_color, leaf_points)

        # 果梗
        stem_start = (int(center_x - 1), int(center_y - radius + 2))
        stem_end = (int(center_x + 2), int(center_y - radius - 6))
        pygame.draw.line(self.screen, (120, 80, 40), stem_start, stem_end, 2)

    def _draw_aa_circle(self, pos, radius, color):
        x, y = int(pos[0]), int(pos[1])
        r = max(1, int(radius))
        gfxdraw.aacircle(self.screen, x, y, r, color)
        gfxdraw.filled_circle(self.screen, x, y, r, color)

    def _draw_aa_ring(self, pos, radius, color, width=1):
        x, y = int(pos[0]), int(pos[1])
        for i in range(max(1, int(width))):
            r = max(1, int(radius) - i)
            gfxdraw.aacircle(self.screen, x, y, r, color)
