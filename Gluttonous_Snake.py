import pygame
from pygame import gfxdraw
from cell import Cell


class Snake:
    '''管理蛇的类'''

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

    def initial_snake(self):
        '''重置蛇'''

        #定义蛇头,初始位置在屏幕中间
        self.center_snake()

        # 定义蛇身：settings.snake_init_length 是总长度，因此身体长度为总长度-1
        self.body = []
        body_len = max(0, self.settings.snake_init_length - 1)
        for i in range(body_len):
            temp = Cell(self.head.row, self.head.col + i + 1, self.gs_game)
            self.body.append(temp)
            
        #蛇的运动方向
        self.direction = self.settings.snake_init_direction

    def draw_snake(self):
        '''绘制蛇'''
        # 绘制蛇身（由头到尾做渐变）
        body_len = max(1, len(self.body))
        base_color = self.settings.snake_body_color
        for idx, cell in enumerate(reversed(self.body)):
            x = cell.col * cell.cell_width
            y = cell.row * cell.cell_height

            t = idx / body_len
            seg_color = (
                min(255, int(base_color[0] + 40 * (1 - t))),
                min(255, int(base_color[1] + 30 * (1 - t))),
                min(255, int(base_color[2] + 20 * (1 - t))),
            )

            shadow_rect = pygame.Rect(x + 4, y + 5, cell.cell_width - 8, cell.cell_height - 8)
            pygame.draw.rect(self.screen, (8, 12, 22), shadow_rect, border_radius=9)

            rect = pygame.Rect(x + 3, y + 3, cell.cell_width - 6, cell.cell_height - 6)
            pygame.draw.rect(self.screen, seg_color, rect, border_radius=9)

            inner_rect = pygame.Rect(x + 7, y + 7, cell.cell_width - 14, cell.cell_height - 14)
            highlight = (
                min(255, seg_color[0] + 28),
                min(255, seg_color[1] + 28),
                min(255, seg_color[2] + 28),
            )
            pygame.draw.rect(self.screen, highlight, inner_rect, border_radius=6)

        # 绘制蛇头
        head_x = self.head.col * self.head.cell_width
        head_y = self.head.row * self.head.cell_height
        head_shadow = pygame.Rect(head_x + 4, head_y + 5, self.head.cell_width - 8, self.head.cell_height - 8)
        pygame.draw.rect(self.screen, (6, 18, 14), head_shadow, border_radius=12)
        head_rect = pygame.Rect(head_x + 2, head_y + 2, self.head.cell_width - 4, self.head.cell_height - 4)
        pygame.draw.rect(self.screen, self.settings.snake_head_color, head_rect, border_radius=12)
        head_inner = pygame.Rect(head_x + 7, head_y + 7, self.head.cell_width - 14, self.head.cell_height - 14)
        pygame.draw.rect(self.screen, (155, 255, 210), head_inner, border_radius=8)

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
            
    def update(self):
        '''根据 direction 移动并调整位置'''
        if self.direction == 'left':
            self.head.col -=1
        elif self.direction == 'right':
            self.head.col +=1
        elif self.direction == 'up':
            self.head.row -=1
        elif self.direction == 'down':
            self.head.row +=1
            
    def move_snake(self,is_eat):
        '''处理蛇的移动'''
        #把原来的头插入到身体最前方
        self.body.insert(0,self.head.copy())
        
        #如果没有吃到食物，则把身体最后一项删除
        if not is_eat:
            self.body.pop()
            
