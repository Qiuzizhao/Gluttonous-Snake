import math
from enum import Enum

import gymnasium as gym
import numpy as np
import pygame
from gymnasium import spaces

from Gluttonous_Snake import Snake
from food import Food
from game_stats import GameStats
from scoreboard import Scoreboard
from settings import Settings


class Direction(Enum):
    RIGHT = 1
    LEFT = 2
    UP = 3
    DOWN = 4


class SnakeAIEnv(gym.Env):
    """用于强化学习训练的贪吃蛇环境（严格对齐 RL_Strategy.md）。"""

    metadata = {"render_modes": ["human", "rgb_array"], "render_fps": 60}
    ACTION_TO_DIR = {0: Direction.UP, 1: Direction.LEFT, 2: Direction.RIGHT, 3: Direction.DOWN}
    OPPOSITE_ACTION = {0: 3, 1: 2, 2: 1, 3: 0}

    def __init__(self, render_mode=None, record_scores=False):
        super().__init__()
        pygame.init()

        self.settings = Settings()
        self.render_mode = render_mode
        self.record_scores = record_scores
        self.grid_h = self.settings.ROW
        self.grid_w = self.settings.COL
        self.grid_size = self.grid_h * self.grid_w
        self.step_limit = self.grid_size * 4

        # 0:UP, 1:LEFT, 2:RIGHT, 3:DOWN
        self.action_space = spaces.Discrete(4)
        # 文档要求 HWC: 84x84x3
        self.observation_space = spaces.Box(low=0, high=255, shape=(84, 84, 3), dtype=np.uint8)

        self.screen = None
        self._init_render()
        self.clock = pygame.time.Clock()

        self.stats = GameStats(self)
        self.score_board = Scoreboard(self)
        self.snake = Snake(self)
        self.granary = pygame.sprite.Group()

        self.direction = self._str_to_direction(self.settings.snake_init_direction)
        self.frame_iteration = 0
        self.steps_without_food = 0

    def _init_render(self):
        if self.render_mode == "human":
            self.screen = pygame.display.set_mode(self.settings.screen_size)
            pygame.display.set_caption("Gluttonous Snake AI")
        else:
            self.screen = pygame.Surface(self.settings.screen_size)

    def _str_to_direction(self, value: str) -> Direction:
        mapping = {"left": Direction.LEFT, "right": Direction.RIGHT, "up": Direction.UP, "down": Direction.DOWN}
        return mapping[value]

    def reset(self, seed=None, options=None):
        super().reset(seed=seed)
        self.stats.reset_stats()
        self.stats.game_active = True
        self.frame_iteration = 0
        self.steps_without_food = 0

        self.snake.initial_snake()
        self.direction = self._str_to_direction(self.settings.snake_init_direction)
        self.snake.direction = self.settings.snake_init_direction

        self.granary.empty()
        self._create_granary()
        return self._get_state(), {}

    def _create_granary(self):
        while len(self.granary) < self.settings.food_number:
            self.granary.add(Food(self))

    def _next_head_position(self, action: int):
        row, col = self.snake.head.row, self.snake.head.col
        if action == 0:
            row -= 1
        elif action == 1:
            col -= 1
        elif action == 2:
            col += 1
        elif action == 3:
            row += 1
        return row, col

    def _food_coords(self):
        return {(food.row, food.col) for food in self.granary.sprites()}

    def action_masks(self) -> np.ndarray:
        """动作掩码：禁止掉头 + 预判死亡（吃到/未吃到分支与文档一致）。"""
        masks = np.ones(4, dtype=bool)
        current_action = {Direction.UP: 0, Direction.LEFT: 1, Direction.RIGHT: 2, Direction.DOWN: 3}[self.direction]
        masks[self.OPPOSITE_ACTION[current_action]] = False

        foods = self._food_coords()
        body_all = {(cell.row, cell.col) for cell in self.snake.body}
        body_without_tail = {(cell.row, cell.col) for cell in self.snake.body[:-1]}

        for action in range(4):
            if not masks[action]:
                continue

            next_row, next_col = self._next_head_position(action)
            if next_row < 0 or next_row >= self.grid_h or next_col < 0 or next_col >= self.grid_w:
                masks[action] = False
                continue

            eats_food = (next_row, next_col) in foods
            blocked_body = body_all if eats_food else body_without_tail
            if (next_row, next_col) in blocked_body:
                masks[action] = False

        return masks

    def _distance_to_nearest_food(self, row: int, col: int) -> float:
        foods = self.granary.sprites()
        if not foods:
            return 0.0
        return min(math.dist((row, col), (food.row, food.col)) for food in foods)

    def _remove_food_at(self, row: int, col: int) -> bool:
        for food in self.granary.sprites():
            if food.row == row and food.col == col:
                self.granary.remove(food)
                return True
        return False

    def step(self, action):
        self.frame_iteration += 1
        self.steps_without_food += 1

        if self.render_mode == "human":
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    obs = self._get_state()
                    return obs, 0.0, False, True, {"score": self.stats.score}

        action = int(action)
        self.direction = self.ACTION_TO_DIR[action]
        self.snake.direction = self.direction.name.lower()

        head_before = (self.snake.head.row, self.snake.head.col)
        dist_before = self._distance_to_nearest_food(*head_before)

        next_row, next_col = self._next_head_position(action)
        eats_food = (next_row, next_col) in self._food_coords()

        self.snake.move_snake(eats_food)
        self.snake.update()

        head_after = (self.snake.head.row, self.snake.head.col)
        dist_after = 0.0 if eats_food else self._distance_to_nearest_food(*head_after)

        if eats_food:
            self._remove_food_at(*head_after)
            self._create_granary()
            self.stats.score += 1
            self.steps_without_food = 0
            self.score_board.prep_score()
            self.score_board.check_high_score()

        snake_size = len(self.snake.body) + 1
        max_growth = max(1, self.grid_size - self.settings.snake_init_length)

        if snake_size >= self.grid_size:
            reward = max_growth * 0.1
            if self.record_scores:
                self.stats.save_score(mode='AI')
                self.score_board.prep_high_score()
            obs = self._get_state()
            return obs, reward, True, False, {"score": self.stats.score}

        dead = self._check_snake_hit() or self.steps_without_food >= self.step_limit
        if dead:
            power_val = (self.grid_size - snake_size) / max_growth
            reward = -math.pow(max_growth, power_val) * 0.1
            if self.record_scores:
                self.stats.save_score(mode='AI')
                self.score_board.prep_high_score()
            obs = self._get_state()
            return obs, reward, True, False, {"score": self.stats.score}

        reward = 0.0
        if dist_after < dist_before:
            reward += (1.0 / snake_size) * 0.1
        elif dist_after > dist_before:
            reward -= (1.0 / snake_size) * 0.1
        if eats_food:
            reward += snake_size / self.grid_size

        if self.render_mode == "human":
            self._update_screen()
            self.clock.tick(self.metadata["render_fps"])

        obs = self._get_state()
        return obs, reward, False, False, {"score": self.stats.score}

    def _check_snake_hit(self) -> bool:
        if (
            self.snake.head.col < 0
            or self.snake.head.row < 0
            or self.snake.head.col >= self.settings.COL
            or self.snake.head.row >= self.settings.ROW
        ):
            return True
        return any(self.snake.head.col == cell.col and self.snake.head.row == cell.row for cell in self.snake.body)

    def valid_action_mask(self):
        return self.action_masks()

    def _update_screen(self):
        self._draw_map_background()
        self.snake.draw_snake()
        for food in self.granary.sprites():
            food.draw_food()
        self.score_board.show_score()
        pygame.display.flip()

    def _draw_map_background(self):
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

    def _get_state(self):
        """按文档生成 84x84x3 uint8 RGB 状态。"""
        grid = np.zeros((self.grid_h, self.grid_w, 3), dtype=np.uint8)

        body_len = len(self.snake.body)
        if body_len > 0:
            brightness = np.linspace(200, 50, num=body_len, dtype=np.uint8)
            for i, cell in enumerate(self.snake.body):
                if 0 <= cell.row < self.grid_h and 0 <= cell.col < self.grid_w:
                    grid[cell.row, cell.col] = [brightness[i], brightness[i], brightness[i]]

        # 文档指定：蛇尾 [255, 0, 0]
        if body_len > 0:
            tail = self.snake.body[-1]
            if 0 <= tail.row < self.grid_h and 0 <= tail.col < self.grid_w:
                grid[tail.row, tail.col] = [255, 0, 0]

        # 文档指定：蛇头 [0, 255, 0]
        hr, hc = self.snake.head.row, self.snake.head.col
        if 0 <= hr < self.grid_h and 0 <= hc < self.grid_w:
            grid[hr, hc] = [0, 255, 0]

        # 文档指定：食物 [0, 0, 255]
        for food in self.granary.sprites():
            if 0 <= food.row < self.grid_h and 0 <= food.col < self.grid_w:
                grid[food.row, food.col] = [0, 0, 255]

        scale_h = 84 // self.grid_h
        scale_w = 84 // self.grid_w
        state = np.repeat(np.repeat(grid, scale_h, axis=0), scale_w, axis=1)
        return state.astype(np.uint8)

    def render(self):
        if self.render_mode == "human":
            self._update_screen()
            return None
        return self._get_state()

    def close(self):
        if self.render_mode == "human":
            pygame.display.quit()
