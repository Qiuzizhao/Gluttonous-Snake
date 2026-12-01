import sys
from collections import deque
from pathlib import Path

import pygame

from ai_player import load_ai_in_background
from auto_strategies import DEFAULT_STRATEGY, STRATEGIES, AutoPlanner
from food import fill_granary
from game_stats import GameStats
from game_ui import SPEED_OPTIONS, GameInterface, enable_high_dpi, initial_window_size
from Gluttonous_Snake import Snake
from settings import Settings


class GluttonousSnake:
    KEY_DIRECTIONS = {
        pygame.K_UP: "up", pygame.K_w: "up",
        pygame.K_DOWN: "down", pygame.K_s: "down",
        pygame.K_LEFT: "left", pygame.K_a: "left",
        pygame.K_RIGHT: "right", pygame.K_d: "right",
    }
    OPPOSITE_DIRECTIONS = {
        "up": "down", "down": "up", "left": "right", "right": "left",
    }
    SPEED_CONTROLS = {
        mode: {f"speed_{index}": speed for index, speed in enumerate(speeds)}
        for mode, speeds in SPEED_OPTIONS.items()
    }
    MAX_AUTO_STEPS_PER_FRAME = 6

    def __init__(self, mode="manual", strategy=DEFAULT_STRATEGY):
        enable_high_dpi()
        pygame.init()
        self.settings = Settings()
        self.window = pygame.display.set_mode(initial_window_size(), pygame.RESIZABLE)
        self.screen = pygame.Surface(self.settings.screen_size)
        self.interface = GameInterface()
        pygame.display.set_caption("贪吃蛇")
        pygame.key.stop_text_input()

        self.stats = GameStats(self)
        self.snake = Snake(self)
        self.granary = pygame.sprite.Group()
        fill_granary(self)

        self.mode = mode
        self.strategy = strategy
        self.phase = "ready"
        self._mode_speeds = {"manual": 1.0, "ai": 1.0}
        self.auto_replay = True
        self._ai_load = None
        self._ai_model = None
        self._ai_env = None
        self._ai_observation = None
        self._auto_planner = None

        self._pending_turns = deque()
        self._next_move_at = 0
        self._restart_at = 0
        self._won_game = False
        self._has_focus = True
        self._running = True
        self._dirty = True

    @property
    def speed(self):
        return self._mode_speeds[self.mode]

    @property
    def won(self):
        return self._won_game

    def run_game(self, *, auto_start=False):
        clock = pygame.time.Clock()
        try:
            if auto_start:
                self._start_round()
            while self._running:
                self._check_events()
                if not self._running:
                    break
                self._tick(pygame.time.get_ticks())
                if self._dirty:
                    self._update_screen()
                clock.tick(60)
        finally:
            if self._ai_env is not None:
                self._ai_env.close()
            pygame.quit()

    def _tick(self, now):
        if self.phase == "loading":
            if self._ai_load.done():
                self._complete_ai_load()
        elif self.phase == "finished" and self.mode == "ai":
            if self.auto_replay and now >= self._restart_at:
                self._start_round()
        elif self.phase == "playing" and now >= self._next_move_at:
            if self.mode == "ai":
                self._advance_due_ai_steps(now)
            elif self._has_focus:
                self._advance_snake()
                self._next_move_at = max(now, self._next_move_at + self._move_interval())
                self._dirty = True

    def _advance_due_ai_steps(self, now):
        interval = self._move_interval()
        for _ in range(self.MAX_AUTO_STEPS_PER_FRAME):
            if self.phase != "playing" or self._next_move_at > now:
                return
            self._advance_ai(now)
            self._next_move_at += interval
            self._dirty = True

        # Limit the work after a long stall so input and drawing stay responsive.
        if self._next_move_at <= now:
            self._next_move_at = now + interval

    def _move_interval(self):
        fps = self.settings.manual_fps if self.mode == "manual" else self.settings.ai_demo_fps
        return 1000 / (fps * self.speed)

    def _schedule_move(self, now):
        self._next_move_at = now + self._move_interval()

    def _check_events(self):
        for event in pygame.event.get():
            if event.type in (pygame.QUIT, pygame.WINDOWCLOSE):
                self._running = False
                return
            if event.type == pygame.WINDOWFOCUSLOST:
                self._has_focus = False
                self._pending_turns.clear()
            elif event.type == pygame.WINDOWFOCUSGAINED:
                self._has_focus = True
                if self.mode == "manual":
                    self._schedule_move(pygame.time.get_ticks())
            elif event.type in (pygame.VIDEORESIZE, pygame.WINDOWEXPOSED, pygame.WINDOWSIZECHANGED):
                self._dirty = True
            elif event.type == pygame.KEYDOWN and self._has_focus:
                self._check_keydown_events(event)
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                action = self.interface.action_at(event.pos, self.window, self.mode)
                if action:
                    self._handle_control(action)
            elif event.type == pygame.MOUSEMOTION:
                action = self.interface.action_at(event.pos, self.window, self.mode)
                if self.interface.set_hover(action):
                    self._dirty = True
                if self.mode == "manual" and self.phase == "playing" and self.settings.mouse_control:
                    point = self.interface.canvas_point(event.pos, self.window)
                    if point is not None and self.interface.board.collidepoint(point):
                        self._check_mousemotion(event)
            elif event.type == pygame.WINDOWLEAVE and self.interface.set_hover(None):
                self._dirty = True

    def _check_keydown_events(self, event):
        if event.key == pygame.K_SPACE:
            self._toggle_play()
        elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER) and self.phase != "playing":
            self._toggle_play()
        elif event.key == pygame.K_r:
            self._start_round()
        elif self.mode == "manual":
            direction = self.KEY_DIRECTIONS.get(event.key)
            if direction and self.phase in ("ready", "finished"):
                self._start_new_game(direction)
            elif direction and self.phase == "playing":
                self._queue_turn(direction)

    def _handle_control(self, action):
        if action in ("manual", "ai"):
            self._switch_mode(action)
        elif action in STRATEGIES:
            self._switch_mode("ai", strategy=action)
        elif action == "primary":
            self._toggle_play()
        elif action == "restart":
            self._start_round()
        elif action == "auto_replay":
            self.auto_replay = not self.auto_replay
        elif action in self.SPEED_CONTROLS[self.mode]:
            self._mode_speeds[self.mode] = self.SPEED_CONTROLS[self.mode][action]
            self._schedule_move(pygame.time.get_ticks())
        self._dirty = True

    def _switch_mode(self, mode, strategy=None):
        strategy = self.strategy if strategy is None else strategy
        if mode == self.mode and strategy == self.strategy:
            return
        self.mode = mode
        self.strategy = strategy
        self.phase = "ready"
        self.stats.game_active = False
        self._reset_manual_board()
        self._dirty = True

    def _toggle_play(self):
        if self.phase == "loading":
            return
        if self.phase == "playing":
            self.phase = "paused"
            self._pending_turns.clear()
        elif self.phase == "paused":
            self.phase = "playing"
            self._schedule_move(pygame.time.get_ticks())
        else:
            self._start_round()
        self._dirty = True

    def _start_round(self):
        if self.mode == "manual":
            self._start_new_game()
            return
        if STRATEGIES[self.strategy].uses_model and self._ai_model is None:
            if self._ai_load is None:
                model_dir = Path("model")
                if not model_dir.is_dir():
                    model_dir = Path(__file__).resolve().parent / "model"
                self._ai_load = load_ai_in_background(model_dir)
            self.phase = "loading"
            self._dirty = True
            return

        try:
            self._start_automatic_game()
        except (ImportError, ValueError) as error:
            self._show_ai_error(error)

    def _complete_ai_load(self):
        try:
            self._ai_model = self._ai_load.result()
            from torch import set_num_threads

            set_num_threads(1)
            self._start_automatic_game()
        except Exception as error:
            self._ai_model = None
            self._ai_load = None
            self._show_ai_error(error)

    def _show_ai_error(self, error):
        print(f"自动策略启动失败：{error}", file=sys.stderr)
        self.phase = "error"
        self._dirty = True

    def _start_automatic_game(self):
        if self._ai_env is None:
            from snake_env_ai import SnakeAIEnv

            self._ai_env = SnakeAIEnv(record_scores=True)
        self._ai_env.stats.refresh_high_scores()
        self._ai_env.score_strategy = self.strategy
        self._ai_observation, _ = self._ai_env.reset()
        self._auto_planner = AutoPlanner(self._ai_env, self.strategy)
        self.phase = "playing"
        self._won_game = False
        self._schedule_move(pygame.time.get_ticks())
        self._dirty = True

    def _advance_ai(self, now):
        env = self._ai_env
        action = self._auto_planner.choose(env, self._ai_model, self._ai_observation)
        self._ai_observation, _, terminated, truncated, info = env.step(action)
        if terminated or truncated:
            self._won_game = info["score"] == env.grid_size - env.settings.snake_init_length
            self.phase = "finished"
            self._restart_at = now + 2000

    def _reset_manual_board(self, direction=None):
        self.stats.refresh_high_scores()
        self.stats.reset_stats()
        self.snake.initial_snake(direction)
        self.granary.empty()
        fill_granary(self)
        self._pending_turns.clear()
        self._won_game = False

    def _start_new_game(self, direction=None):
        self._reset_manual_board(direction)
        self.stats.game_active = True
        self.phase = "playing"
        self._schedule_move(pygame.time.get_ticks())
        self._dirty = True

    def _queue_turn(self, direction):
        # Apply at most one turn per movement, using the last queued direction.
        previous = self._pending_turns[-1] if self._pending_turns else self.snake.direction
        if len(self._pending_turns) < 2 and direction not in (previous, self.OPPOSITE_DIRECTIONS[previous]):
            self._pending_turns.append(direction)

    def _check_mousemotion(self, event):
        x, y = event.rel
        if abs(x) > abs(y):
            self._queue_turn("right" if x > 0 else "left")
        elif y:
            self._queue_turn("down" if y > 0 else "up")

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
        self.stats.high_score = max(self.stats.high_score, self.stats.score)
        if len(self.snake.body) + 1 == self.settings.ROW * self.settings.COL:
            self._finish_game(won=True)
        else:
            fill_granary(self)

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
        self.phase = "finished"
        self.stats.game_active = False
        self.stats.save_score(mode="HUMAN")

    def _update_screen(self):
        board = self
        if self.mode == "ai" and self.phase in ("playing", "paused", "finished"):
            board = self._ai_env
        self.interface.draw(self.window, self, board)
        self._dirty = False


if __name__ == "__main__":
    GluttonousSnake().run_game()
