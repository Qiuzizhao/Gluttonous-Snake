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

    def draw_snake(self):
        '''绘制高清蛇模型'''
        body_len = max(1, len(self.body))
        base_color = self.settings.snake_body_color

        # 绘制蛇身（尾部稍暗，头部更亮）
        for idx, cell in enumerate(reversed(self.body)):
            x = cell.col * cell.cell_width
            y = cell.row * cell.cell_height
            t = idx / body_len
            seg_color = (
                min(255, int(base_color[0] + 28 * (1 - t))),
                min(255, int(base_color[1] + 20 * (1 - t))),
                min(255, int(base_color[2] + 16 * (1 - t))),
            )
            rect = pygame.Rect(x + 3, y + 3, cell.cell_width - 6, cell.cell_height - 6)
            self._draw_hd_block(
                rect=rect,
                fill_color=seg_color,
                outline_color=(58, 104, 210),
                shine_color=(168, 206, 255),
                radius=10,
            )

        # 绘制蛇头（更饱和、更清晰）
        head_x = self.head.col * self.head.cell_width
        head_y = self.head.row * self.head.cell_height
        head_rect = pygame.Rect(head_x + 2, head_y + 2, self.head.cell_width - 4, self.head.cell_height - 4)
        self._draw_hd_block(
            rect=head_rect,
            fill_color=self.settings.snake_head_color,
            outline_color=(26, 126, 84),
            shine_color=(182, 255, 225),
            radius=12,
        )

        #画蛇眼睛
        eye_color = (255, 255, 255) # 白色眼白
        pupil_color = (0, 0, 0) # 黑色瞳孔
        
        cw = self.head.cell_width
        ch = self.head.cell_height
        radius = int(cw * 0.15)
        pupil_radius = int(cw * 0.08)
        
        if self.direction == 'up':
            eye1_pos = (head_x + cw * 0.25, head_y + ch * 0.25)
            eye2_pos = (head_x + cw * 0.75, head_y + ch * 0.25)
        elif self.direction == 'down':
            eye1_pos = (head_x + cw * 0.25, head_y + ch * 0.75)
            eye2_pos = (head_x + cw * 0.75, head_y + ch * 0.75)
        elif self.direction == 'left':
            eye1_pos = (head_x + cw * 0.25, head_y + ch * 0.25)
            eye2_pos = (head_x + cw * 0.25, head_y + ch * 0.75)
        else: # right
            eye1_pos = (head_x + cw * 0.75, head_y + ch * 0.25)
            eye2_pos = (head_x + cw * 0.75, head_y + ch * 0.75)

        # 眼白
        self._draw_aa_circle(eye1_pos, radius, eye_color)
        self._draw_aa_circle(eye2_pos, radius, eye_color)
        # 瞳孔
        self._draw_aa_circle(eye1_pos, pupil_radius, pupil_color)
        self._draw_aa_circle(eye2_pos, pupil_radius, pupil_color)

    def _draw_aa_circle(self, pos, radius, color):
        x, y = int(pos[0]), int(pos[1])
        r = max(1, int(radius))
        gfxdraw.aacircle(self.screen, x, y, r, color)
        gfxdraw.filled_circle(self.screen, x, y, r, color)

    def _draw_hd_block(self, rect, fill_color, outline_color, shine_color, radius):
        """超采样绘制更强玻璃质感（亮色主题适配）。"""
        scale = 4
        w = max(1, rect.width)
        h = max(1, rect.height)

        hi = pygame.Surface((w * scale, h * scale), pygame.SRCALPHA)
        rr = pygame.Rect(0, 0, w * scale, h * scale)

        # 外轮廓（更清透）
        outline_rgba = (outline_color[0], outline_color[1], outline_color[2], 185)
        pygame.draw.rect(hi, outline_rgba, rr, border_radius=radius * scale)

        # 主体（玻璃半透明）
        inner = rr.inflate(-2 * scale, -2 * scale)
        fill_rgba = (fill_color[0], fill_color[1], fill_color[2], 138)
        pygame.draw.rect(hi, fill_rgba, inner, border_radius=max(1, (radius - 1) * scale))

        # 顶部偏亮玻璃层（提升“玻璃感”但不做高光点）
        top_layer = pygame.Rect(inner.left + 2 * scale, inner.top + 2 * scale, inner.width - 4 * scale, max(3 * scale, inner.height // 3))
        top_rgba = (shine_color[0], shine_color[1], shine_color[2], 96)
        pygame.draw.rect(hi, top_rgba, top_layer, border_radius=max(1, (radius - 2) * scale))

        # 底部偏暗玻璃层（增加材质厚度感）
        bottom_layer = pygame.Rect(inner.left + 2 * scale, inner.bottom - max(3 * scale, inner.height // 4) - 2 * scale, inner.width - 4 * scale, max(3 * scale, inner.height // 4))
        bottom_rgba = (outline_color[0], outline_color[1], outline_color[2], 62)
        pygame.draw.rect(hi, bottom_rgba, bottom_layer, border_radius=max(1, (radius - 2) * scale))

        # 内圈边框（增强玻璃边缘清晰度）
        inner_border = inner.inflate(-2 * scale, -2 * scale)
        inner_border_rgba = (shine_color[0], shine_color[1], shine_color[2], 96)
        pygame.draw.rect(
            hi,
            inner_border_rgba,
            inner_border,
            width=max(1, scale),
            border_radius=max(1, (radius - 2) * scale),
        )

        low = pygame.transform.smoothscale(hi, (w, h))
        self.screen.blit(low, rect.topleft)
            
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
            
