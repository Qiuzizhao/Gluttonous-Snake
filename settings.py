import pygame.font


class Settings:
    '''存储《贪吃蛇》游戏中所有设置的类'''

    def __init__(self):
        '''初始化游戏的设置'''

        # 屏幕设置
        # 根据 RL_Strategy.md，采用 12x12 棋盘
        self.ROW = 12
        self.COL = 12
        self.cell_size = 40
        self.screen_width = self.COL * self.cell_size
        self.screen_height = self.ROW * self.cell_size
        self.screen_size = (self.screen_width, self.screen_height)
        self.bg_color = (0, 0, 0)  # 空白：黑色 [0, 0, 0]

        # 帧频设置
        self.fps = 15  #可用于改变蛇移动速度

        # 食物设置
        self.food_color = (255, 0, 0)            # 食物：红色 (UI显示用红色，底层状态按文档)
        self.food_number = 1

        # 蛇设置
        self.snake_body_color = (128, 128, 128)  # 蛇身：灰色
        self.snake_head_color = (0, 255, 0)      # 蛇头：绿色 [0, 255, 0]
        self.snake_tail_color = (0, 0, 255)      # 蛇尾：蓝色 (UI显示用蓝色，但底层状态按文档设定)
        self.snake_init_length = 3               # 初始长度 3 (如文档 3.1 节所述)
        self.snake_init_pos = (int(self.ROW / 2), int(self.COL / 2))  #蛇头的初始位置
        self.snake_init_direction = 'left'  #初始运动方向，默认为左

        #控制设置
        self.mouse_control = False

        #按钮设置
        self.button_width = 200
        self.button_height = 50
        self.button_color = (0, 255, 0)
        self.button_text_color = (255, 255, 255)
        self.button_font = pygame.font.SysFont(None, 48)

        #得分板设置
        self.scoreboard_text_color = (30, 30, 30)
        self.scoreboard_font = pygame.font.SysFont(None, 48)
