import pygame
from pygame.sprite import Sprite

import random

from cell import Cell


class Food(Sprite):
    '''表示单个食物的类'''

    def __init__(self, gs_game):
        '''初始化食物并设置其起始位置'''
        super().__init__()
        self.screen = gs_game.screen
        self.settings = gs_game.settings
        
        self.granary = gs_game.granary

        #随机生成食物所在的行列
        #判断食物是否生成在蛇上
        while True:

            self.row = random.randint(1, self.settings.ROW - 2)
            self.col = random.randint(1, self.settings.COL - 2)

            is_collision = False
            #判断是否在蛇头
            if self.row == gs_game.snake.head.row and self.col == gs_game.snake.head.col:
                is_collision = True

            #判断是否在蛇身
            for snake_body_cell in gs_game.snake.body:
                if self.row == snake_body_cell.row and self.col == snake_body_cell.col:
                    is_collision = True
                    break
                
            #判断是当前位置是否已经存在食物
            for exist_food in self.granary:
                if self.row == exist_food.row and self.col == exist_food.col:
                    is_collision = True
                    break

            if not is_collision:
                break

        #生成cell
        self.cell = Cell(self.row, self.col, gs_game)

    def draw_food(self):
        '''在屏幕上绘制食物（苹果）'''
        #计算格子的中心坐标
        center_x = self.cell.col * self.cell.cell_width + self.cell.cell_width / 2
        center_y = self.cell.row * self.cell.cell_height + self.cell.cell_height / 2
        radius = min(self.cell.cell_width, self.cell.cell_height) / 2 - 2
        
        # 苹果的红色身体
        apple_color = (220, 20, 60) # 深红色
        pygame.draw.circle(self.screen, apple_color, (int(center_x), int(center_y)), int(radius))
        
        # 苹果的高光
        highlight_color = (255, 100, 100)
        pygame.draw.circle(self.screen, highlight_color, (int(center_x - radius*0.3), int(center_y - radius*0.3)), int(radius*0.3))
        
        # 苹果的叶子 (绿色椭圆或多边形)
        leaf_color = (34, 139, 34) # 森林绿
        leaf_points = [
            (center_x, center_y - radius + 2),
            (center_x + radius * 0.5, center_y - radius - 5),
            (center_x + radius * 0.8, center_y - radius),
            (center_x + radius * 0.3, center_y - radius + 5)
        ]
        pygame.draw.polygon(self.screen, leaf_color, leaf_points)
