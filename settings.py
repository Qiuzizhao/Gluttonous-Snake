import os
from pathlib import Path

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
        self.bg_color = (236, 244, 255)
        self.board_color_a = (248, 252, 255)
        self.board_color_b = (235, 245, 255)
        self.grid_line_color = (188, 212, 238)
        self.board_border_color = (126, 172, 232)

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
        self.button_color = (126, 172, 232)
        self.button_text_color = (14, 40, 78)
        self.ui_font_name = "segoeui"
        self.button_font = self.load_ui_font(42, bold=True)

        #得分板设置
        self.scoreboard_text_color = (20, 48, 86)
        self.scoreboard_font = self.load_ui_font(44, bold=True)

    def load_ui_font(self, size, bold=False):
        try:
            return pygame.font.SysFont(self.ui_font_name, size, bold=bold)
        except TypeError:
            # Windows 的字体注册表可能包含非文本值，直接打开常用字体文件。
            windows_dir = os.environ.get("WINDIR")
            if windows_dir:
                filename = "segoeuib.ttf" if bold else "segoeui.ttf"
                font_path = Path(windows_dir) / "Fonts" / filename
                if font_path.is_file():
                    return pygame.font.Font(str(font_path), size)
            font = pygame.font.Font(None, size)
            font.set_bold(bold)
            return font
