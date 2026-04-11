import pygame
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
        #绘制蛇身
        for cell in reversed(self.body):
            x = cell.col * cell.cell_width
            y = cell.row * cell.cell_height
            rect = pygame.Rect(x + 2, y + 2, cell.cell_width - 4, cell.cell_height - 4)
            
            # 使用略微不同的颜色让身体有层次感
            color = self.settings.snake_body_color
            pygame.draw.rect(self.screen, color, rect, border_radius=5)
            
            # 绘制内层高光，让蛇身有立体感
            inner_rect = pygame.Rect(x + 4, y + 4, cell.cell_width - 8, cell.cell_height - 8)
            lighter_color = (min(color[0]+40, 255), min(color[1]+40, 255), min(color[2]+40, 255))
            pygame.draw.rect(self.screen, lighter_color, inner_rect, border_radius=3)
            
        #绘制蛇头
        head_x = self.head.col * self.head.cell_width
        head_y = self.head.row * self.head.cell_height
        head_rect = pygame.Rect(head_x, head_y, self.head.cell_width, self.head.cell_height)
        pygame.draw.rect(self.screen, self.settings.snake_head_color, head_rect, border_radius=8)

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
        pygame.draw.circle(self.screen, eye_color, eye1_pos, radius)
        pygame.draw.circle(self.screen, eye_color, eye2_pos, radius)
        # 瞳孔
        pygame.draw.circle(self.screen, pupil_color, eye1_pos, pupil_radius)
        pygame.draw.circle(self.screen, pupil_color, eye2_pos, pupil_radius)
            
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
            
