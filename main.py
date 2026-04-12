import sys

import pygame

from settings import Settings
from game_stats import GameStats
from scoreboard import Scoreboard
from button import Button
from Gluttonous_Snake import Snake
from food import Food


class GluttonousSnake:
    '''管理游戏资源和行为的类'''

    def __init__(self):
        '''初始化游戏并创建游戏资源'''

        pygame.init()
        pygame.key.set_repeat(1, 50)
        self.settings = Settings()
        '''
        # 全屏模式
        self.screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        self.settings.screen_width = self.screen.get_rect().width
        self.settings.screen_heigth = self.screen.get_rect().height
        '''

        self.screen = pygame.display.set_mode(self.settings.screen_size)

        pygame.display.set_caption("Glottonous Snake")  #设置标题

        #创建一个用于存储游戏统计信息的实例
        #   并创建记分牌
        self.stats = GameStats(self)
        self.score_board = Scoreboard(self)

        self.snake = Snake(self)

        #创建粮仓
        self.granary = pygame.sprite.Group()

        self._creat_granary()

        #创建 Play 按钮
        self.play_button = Button(self, "Play")

    def run_game(self):
        '''开始游戏的主循环'''

        clock = pygame.time.Clock()

        while True:
            self.direction_changed_this_frame = False
            self._check_events()
            self._poll_keyboard_state()

            if self.stats.game_active:
                self._check_eat_food()
                self.snake.move_snake(self.is_eat)
                self.snake.update()
                self._check_snake_hit()

            self._update_screen()

            clock.tick(self.settings.manual_fps)

    def _check_events(self):
        '''监视键盘和鼠标事件'''
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                sys.exit()
            elif event.type == pygame.MOUSEBUTTONDOWN:
                #点击鼠标
                mouse_pos = pygame.mouse.get_pos()
                if not self.stats.game_active:
                    # 非激活状态下，点击任意位置也可以快速开局，避免焦点问题导致误判“键盘无效”
                    self._start_new_game()
                else:
                    self._check_play_button(mouse_pos)
            elif event.type == pygame.KEYDOWN:
                #按下键盘
                self._check_keydown_events(event)

            elif event.type == pygame.MOUSEMOTION:
                #鼠标移动控制
                if self.settings.mouse_control:
                    self._check_mousemotion(event)

    def _poll_keyboard_state(self):
        """键盘轮询兜底：防止个别平台 KEYDOWN 丢失导致无法操控。"""
        pressed = pygame.key.get_pressed()

        if not self.stats.game_active:
            if (
                pressed[pygame.K_SPACE]
                or pressed[pygame.K_RETURN]
                or pressed[pygame.K_UP]
                or pressed[pygame.K_w]
                or pressed[pygame.K_DOWN]
                or pressed[pygame.K_s]
                or pressed[pygame.K_LEFT]
                or pressed[pygame.K_a]
                or pressed[pygame.K_RIGHT]
                or pressed[pygame.K_d]
            ):
                self._start_new_game()
            return

        if self.direction_changed_this_frame:
            return

        new_direction = self.snake.direction
        if pressed[pygame.K_UP] or pressed[pygame.K_w]:
            if self.snake.direction != 'down':
                new_direction = 'up'
        elif pressed[pygame.K_DOWN] or pressed[pygame.K_s]:
            if self.snake.direction != 'up':
                new_direction = 'down'
        elif pressed[pygame.K_LEFT] or pressed[pygame.K_a]:
            if self.snake.direction != 'right':
                new_direction = 'left'
        elif pressed[pygame.K_RIGHT] or pressed[pygame.K_d]:
            if self.snake.direction != 'left':
                new_direction = 'right'

        if new_direction != self.snake.direction:
            self.snake.direction = new_direction
            self.direction_changed_this_frame = True

    def _check_mousemotion(self, mouse_pos):
        #通过鼠标移动控制小蛇
        if self.stats.game_active:
            x = mouse_pos.rel[0]
            y = mouse_pos.rel[1]
            #通过x和y的绝对值比较，判断是横轴移动还是数轴移动

            if abs(x) > abs(y):
                #横轴移动
                if x > 0:
                    if not self.snake.direction == 'left':
                        self.snake.direction = 'right'
                else:
                    if not self.snake.direction == 'right':
                        self.snake.direction = 'left'
            else:
                #数轴移动
                if y < 0:
                    if not self.snake.direction == 'down':
                        self.snake.direction = 'up'
                else:
                    if not self.snake.direction == 'up':
                        self.snake.direction = 'down'

    def _check_play_button(self, mouse_pos):
        '''在玩家单击 Play 按钮时开始新游戏'''
        button_clicked = self.play_button.rect.collidepoint(mouse_pos)
        if button_clicked and not self.stats.game_active:
            self._start_new_game()

    def _start_new_game(self):
        '''重置并开始新游戏'''
        #重置游戏统计信息
        self.stats.reset_stats()
        self.stats.game_active = True
        self.score_board.prep_score()

        #清空食物
        self.granary.empty()
        #生成新的食物
        self._creat_granary()

        #重置蛇
        self.snake.initial_snake()

        #隐藏鼠标光标
        pygame.mouse.set_visible(False)
        # 抓取输入焦点，降低窗口焦点丢失导致的按键失效
        pygame.event.set_grab(True)

    def _check_keydown_events(self, event):
        '''响应按键'''
        if not self.stats.game_active:
            # 未开始时：空格/回车可开局；方向键/WASD 也可直接开局并立即转向
            if event.key == pygame.K_SPACE or event.key == pygame.K_RETURN:
                self._start_new_game()
                return
            if event.key in (pygame.K_UP, pygame.K_w, pygame.K_DOWN, pygame.K_s, pygame.K_LEFT, pygame.K_a, pygame.K_RIGHT, pygame.K_d):
                self._start_new_game()

        if getattr(self, 'direction_changed_this_frame', False):
            return

        new_direction = self.snake.direction

        if event.key == pygame.K_UP or event.key == pygame.K_w:
            if not self.snake.direction == 'down':
                new_direction = 'up'
        elif event.key == pygame.K_DOWN or event.key == pygame.K_s:
            if not self.snake.direction == 'up':
                new_direction = 'down'
        elif event.key == pygame.K_LEFT or event.key == pygame.K_a:
            if not self.snake.direction == 'right':
                new_direction = 'left'
        elif event.key == pygame.K_RIGHT or event.key == pygame.K_d:
            if not self.snake.direction == 'left':
                new_direction = 'right'

        if new_direction != self.snake.direction:
            self.snake.direction = new_direction
            self.direction_changed_this_frame = True

    def _creat_granary(self):
        '''创建食物，并将其加入编组 granary 中'''
        is_not_full = len(self.granary) < self.settings.food_number
        while is_not_full:
            is_not_full = len(self.granary) < self.settings.food_number
            if is_not_full:
                new_food = Food(self)
                self.granary.add(new_food)

    def _check_eat_food(self):
        '''相应蛇吃到食物'''

        self.is_eat = False

        #检查蛇头是否与 granary 中的食物坐标相同
        for food in self.granary.sprites():
            if self.snake.head.row == food.row and self.snake.head.col == food.col:

                self.is_eat = True

                #将食物从 granary 中删除
                self.granary.remove(food)

                #重新填充食物
                self._creat_granary()

                #分数+1
                self.stats.score += 1

                #重新渲染分数
                self.score_board.prep_score()
                self.score_board.check_high_score()

                break

    def _check_snake_hit(self):
        '''检测蛇碰撞'''
        #1.撞墙
        if self.snake.head.col < 0 or self.snake.head.row < 0 or self.snake.head.col >= self.settings.COL or self.snake.head.row >= self.settings.ROW:
            self._snake_dead()
        #2.头碰到身体
        for cell in self.snake.body:
            if self.snake.head.col == cell.col and self.snake.head.row == cell.row:
                self._snake_dead()
                break

    def _snake_dead(self):
        '''响应蛇死亡'''
        self.stats.game_active = False
        self.stats.save_score()
        self.score_board.prep_high_score() # 更新最高分显示

        #恢复显示鼠标光标
        pygame.mouse.set_visible(True)
        pygame.event.set_grab(False)

    def _update_screen(self):
        #每次循环都重绘屏幕
        self._draw_map_background()

        self.snake.draw_snake()

        for food in self.granary.sprites():
            food.draw_food()

        #显示得分
        self.score_board.show_score()

        #如果游戏处于非活动状态，就绘制排行榜和 Play 按钮
        if not self.stats.game_active:
            self.score_board.show_leaderboard()
            self.play_button.draw_button()

        #让最近绘制的屏幕可见
        pygame.display.flip()

    def _draw_map_background(self):
        """绘制棋盘底图（不影响训练状态维度，仅UI效果）。"""
        self.screen.fill(self.settings.bg_color)
        cell_w = self.settings.cell_size
        cell_h = self.settings.cell_size

        for row in range(self.settings.ROW):
            for col in range(self.settings.COL):
                color = self.settings.board_color_a if (row + col) % 2 == 0 else self.settings.board_color_b
                rect = pygame.Rect(col * cell_w, row * cell_h, cell_w, cell_h)
                pygame.draw.rect(self.screen, color, rect)

        for x in range(0, self.settings.screen_width + 1, cell_w):
            pygame.draw.line(self.screen, self.settings.grid_line_color, (x, 0), (x, self.settings.screen_height), 1)
        for y in range(0, self.settings.screen_height + 1, cell_h):
            pygame.draw.line(self.screen, self.settings.grid_line_color, (0, y), (self.settings.screen_width, y), 1)

        border_rect = pygame.Rect(0, 0, self.settings.screen_width, self.settings.screen_height)
        pygame.draw.rect(self.screen, self.settings.board_border_color, border_rect, 3, border_radius=8)


if __name__ == '__main__':
    #创建游戏实例并运行游戏
    gs = GluttonousSnake()
    gs.run_game()
