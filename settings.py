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
        self.bg_color = (12, 17, 27)
        self.board_color_a = (20, 28, 40)
        self.board_color_b = (24, 33, 48)
        self.grid_line_color = (36, 49, 70)
        self.board_border_color = (72, 130, 255)

        # 帧频设置
        self.fps = 15
        self.manual_fps = 8  # 手动模式约为原来的一半
        self.ai_demo_fps = 15  # AI演示模式在原10 FPS基础上提升50%

        # 食物设置
        self.food_color = (255, 77, 109)
        self.food_number = 1

        # 蛇设置
        self.snake_body_color = (96, 146, 255)
        self.snake_head_color = (70, 230, 150)
        self.snake_tail_color = (84, 108, 255)
        # 注意：snake_init_length 表示“蛇的总长度（头+身体）”
        self.snake_init_length = 3
        self.snake_init_pos = (int(self.ROW / 2), int(self.COL / 2))
        self.snake_init_direction = 'left'

        #控制设置
        self.mouse_control = False

        #按钮设置
        self.button_width = 200
        self.button_height = 50
        self.button_color = (72, 130, 255)
        self.button_text_color = (255, 255, 255)
        self.ui_font_name = "segoeui"
        self.button_font = pygame.font.SysFont(self.ui_font_name, 42, bold=True)

        #得分板设置
        self.scoreboard_text_color = (235, 243, 255)
        self.scoreboard_font = pygame.font.SysFont(self.ui_font_name, 44, bold=True)
