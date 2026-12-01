from functools import lru_cache

import pygame
from pygame import gfxdraw
from cell import Cell


class Snake:
    '''管理蛇的类'''

    MOVE_OFFSETS = {
        "left": (0, -1), "right": (0, 1),
        "up": (-1, 0), "down": (1, 0),
    }

    def __init__(self, gs_game):
        '''初始化蛇并设置其初始项'''
        self.gs_game = gs_game
        self.screen = gs_game.screen
        self.settings = gs_game.settings

        #初始化蛇
        self.initial_snake()

    def center_snake(self):
        '''让蛇头回归初始位置'''
        self.head = Cell(self.settings.snake_init_pos[0],self.settings.snake_init_pos[1], self.gs_game)

    def initial_snake(self, direction=None):
        '''重置蛇，并将身体放在初始方向的后方'''
        self.center_snake()
        self.direction = direction or self.settings.snake_init_direction
        row_offset, col_offset = self.MOVE_OFFSETS[self.direction]
        self.body = [
            Cell(self.head.row - row_offset * distance,
                 self.head.col - col_offset * distance, self.gs_game)
            for distance in range(1, self.settings.snake_init_length)
        ]

    def draw_snake(self, screen=None):
        if screen is None:
            screen = self.screen
        cw = screen.get_width() / self.settings.COL
        ch = screen.get_height() / self.settings.ROW
        pixel_cell = max(1, round(min(cw, ch)))
        body_size = max(1, len(self.body) - 1)
        base = self.settings.snake_body_color

        for index, cell in enumerate(reversed(self.body)):
            shade = round((1 - index / body_size) * 6) / 6
            fill = tuple(min(255, round(color + offset * shade))
                         for color, offset in zip(base, (28, 20, 16)))
            inset = round(pixel_cell * 0.075)
            size = max(1, pixel_cell - 2 * inset)
            tile = self._hd_block(size, fill, (58, 104, 210), (168, 206, 255))
            screen.blit(tile, (round(cell.col * cw) + inset, round(cell.row * ch) + inset))

        dr, dc = self.MOVE_OFFSETS[self.direction]
        head_x, head_y = self.head.col * cw, self.head.row * ch
        inset = round(pixel_cell * 0.05)
        tile = self._hd_block(
            max(1, pixel_cell - 2 * inset), self.settings.snake_head_color,
            (26, 126, 84), (182, 255, 225),
        )
        screen.blit(tile, (round(head_x) + inset, round(head_y) + inset))
        for side in (-1, 1):
            eye_x = round(head_x + cw * (0.5 + (dc + side * dr) * 0.24))
            eye_y = round(head_y + ch * (0.5 + (dr + side * dc) * 0.24))
            for fraction, color in ((0.15, (255, 255, 255)), (0.08, (0, 0, 0))):
                radius = max(1, round(pixel_cell * fraction))
                gfxdraw.aacircle(screen, eye_x, eye_y, radius, color)
                gfxdraw.filled_circle(screen, eye_x, eye_y, radius, color)

    @staticmethod
    @lru_cache(maxsize=128)
    def _hd_block(size, fill, outline, shine):
        # Supersampled once per size and color, then reused for each segment.
        scale = 3
        width = size * scale
        tile = pygame.Surface((width, width), pygame.SRCALPHA)
        outer = tile.get_rect()
        radius = round(width * 0.28)
        pygame.draw.rect(tile, (*outline, 185), outer, border_radius=radius)
        inset = max(1, round(width * 0.05))
        inner = outer.inflate(-2 * inset, -2 * inset)
        if inner.width > 0:
            pygame.draw.rect(tile, (*fill, 155), inner, border_radius=max(0, radius - inset))
            highlight = inner.inflate(-2 * inset, -2 * inset)
            highlight.height //= 3
            if highlight.width > 0 and highlight.height > 0:
                pygame.draw.rect(tile, (*shine, 130), highlight, border_radius=highlight.height // 2)
        return pygame.transform.smoothscale(tile, (size, size))

    def next_head_position(self, direction=None):
        row_offset, col_offset = self.MOVE_OFFSETS[direction or self.direction]
        return self.head.row + row_offset, self.head.col + col_offset

    def update(self):
        self.head.row, self.head.col = self.next_head_position()

    def move_snake(self,is_eat):
        '''处理蛇的移动'''
        #把原来的头插入到身体最前方
        self.body.insert(0,self.head.copy())
        
        #如果没有吃到食物，则把身体最后一项删除
        if not is_eat:
            self.body.pop()
            
