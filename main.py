import sys
from collections import deque

import pygame

from settings import Settings
from game_stats import GameStats
from scoreboard import Scoreboard
from button import Button
from Gluttonous_Snake import Snake
from food import fill_granary


class GluttonousSnake:
    '''管理游戏资源和行为的类'''

    KEY_DIRECTIONS = {
        pygame.K_UP: 'up', pygame.K_w: 'up',
        pygame.K_DOWN: 'down', pygame.K_s: 'down',
        pygame.K_LEFT: 'left', pygame.K_a: 'left',
        pygame.K_RIGHT: 'right', pygame.K_d: 'right',
    }
    OPPOSITE_DIRECTIONS = {
        'up': 'down', 'down': 'up', 'left': 'right', 'right': 'left',
    }

    def __init__(self):
        '''初始化游戏并创建游戏资源'''

        pygame.init()
        self.settings = Settings()
        self._pending_turns = deque()
        self._has_focus = True
        self._move_interval = 1000 / self.settings.manual_fps
        self._next_move_at = 0
        '''
        # 全屏模式
        self.screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        self.settings.screen_width = self.screen.get_rect().width
        self.settings.screen_heigth = self.screen.get_rect().height
        '''

        self.screen = pygame.display.set_mode(self.settings.screen_size)

        pygame.display.set_caption("Gluttonous Snake")
        pygame.key.stop_text_input()

        #创建一个用于存储游戏统计信息的实例
        #   并创建记分牌
        self.stats = GameStats(self)
        self._won_game = False
        self.score_board = Scoreboard(self)

        self.snake = Snake(self)

        #创建粮仓
        self.granary = pygame.sprite.Group()

        fill_granary(self)

        #创建 Play 按钮
        self.play_button = Button(self, "Play")

    def run_game(self):
        '''开始游戏的主循环'''
        clock = pygame.time.Clock()
        while True:
            self._check_events()
            now = pygame.time.get_ticks()
            if self.stats.game_active and self._has_focus and now >= self._next_move_at:
                self._advance_snake()
                self._next_move_at = now + self._move_interval

            self._update_screen()
            clock.tick(60)

    def _advance_snake(self):
        if self._pending_turns:
            self.snake.direction = self._pending_turns.popleft()
        next_position = self.snake.next_head_position()
        eaten_food = next(
            (food for food in self.granary if (food.row, food.col) == next_position),
            None,
        )
        self.snake.move_snake(eaten_food is not None)
        self.snake.update()
        if self._check_snake_hit():
            self._finish_game()
            return
        if eaten_food is None:
            return

        self.granary.remove(eaten_food)
        self.stats.score += 1
        self.score_board.prep_score()
        self.score_board.check_high_score()
        if len(self.snake.body) + 1 == self.settings.ROW * self.settings.COL:
            self._finish_game(won=True)
        else:
            fill_granary(self)

    def _check_events(self):
        '''监视键盘和鼠标事件'''
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                sys.exit()
            elif event.type == pygame.WINDOWFOCUSLOST:
                self._has_focus = False
                self._pending_turns.clear()
            elif event.type == pygame.WINDOWFOCUSGAINED:
                self._has_focus = True
                self._next_move_at = pygame.time.get_ticks() + self._move_interval
            elif event.type == pygame.KEYDOWN and self._has_focus:
                self._check_keydown_events(event)
            elif event.type == pygame.MOUSEBUTTONDOWN and not self.stats.game_active:
                self._start_new_game()
            elif event.type == pygame.MOUSEMOTION and self.settings.mouse_control:
                if self.stats.game_active and self._has_focus:
                    self._check_mousemotion(event)

    def _queue_turn(self, direction):
        # 每走一格执行一次转向，下一次转向以队尾方向为准。
        previous = self._pending_turns[-1] if self._pending_turns else self.snake.direction
        if len(self._pending_turns) < 2 and direction not in (previous, self.OPPOSITE_DIRECTIONS[previous]):
            self._pending_turns.append(direction)

    def _check_mousemotion(self, event):
        x, y = event.rel
        if abs(x) > abs(y):
            self._queue_turn('right' if x > 0 else 'left')
        elif y:
            self._queue_turn('down' if y > 0 else 'up')

    def _start_new_game(self, direction=None):
        '''重置并开始新游戏'''
        self.stats.reset_stats()
        self.stats.game_active = True
        self._won_game = False
        self.score_board.prep_score()
        self.snake.initial_snake(direction)
        self.granary.empty()
        fill_granary(self)
        self._pending_turns.clear()
        self._next_move_at = pygame.time.get_ticks() + self._move_interval
        pygame.mouse.set_visible(False)

    def _check_keydown_events(self, event):
        direction = self.KEY_DIRECTIONS.get(event.key)
        if not self.stats.game_active:
            if direction or event.key in (pygame.K_SPACE, pygame.K_RETURN):
                self._start_new_game(direction)
        elif direction:
            self._queue_turn(direction)

    def _check_snake_hit(self):
        head = self.snake.head
        if not (0 <= head.row < self.settings.ROW and 0 <= head.col < self.settings.COL):
            return True
        return any(
            cell.row == head.row and cell.col == head.col
            for cell in self.snake.body
        )

    def _finish_game(self, won=False):
        self._won_game = won
        self.stats.game_active = False
        self.stats.save_score(mode="HUMAN")
        self.score_board.prep_high_score()
        pygame.mouse.set_visible(True)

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
            title = "You Win!" if self._won_game else "Leaderboard"
            self.score_board.show_leaderboard(title)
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
