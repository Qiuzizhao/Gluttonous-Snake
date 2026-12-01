import math

import numpy as np
import pygame

from cell import Cell
from food import Food
from main import GluttonousSnake
from snake_env_ai import SnakeAIEnv


def place_food(game, row, col):
    game.granary.empty()
    game.granary.add(Food(game, row, col))


def prepare_final_apple(game):
    rows, columns = game.settings.ROW, game.settings.COL
    body_positions = [(0, col) for col in range(2, columns)]
    for row in range(1, rows):
        column_order = range(columns - 1, -1, -1) if row % 2 else range(columns)
        body_positions.extend((row, col) for col in column_order)

    game.snake.head = Cell(0, 1, game)
    game.snake.body = [Cell(row, col, game) for row, col in body_positions]
    game.snake.direction = "left"
    game.stats.score = rows * columns - game.settings.snake_init_length - 1
    place_food(game, 0, 0)


def test_ai_awards_full_board_win(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    env = SnakeAIEnv(record_scores=True, score_strategy="cycle")
    env.reset(seed=42)
    prepare_final_apple(env)

    _, reward, terminated, truncated, info = env.step(1)

    max_growth = env.grid_size - env.settings.snake_init_length
    assert terminated and not truncated
    assert math.isclose(reward, max_growth * 0.1)
    assert info["score"] == max_growth
    assert len(env.snake.body) + 1 == env.grid_size
    assert not env.granary
    assert env.stats.high_scores[0]["mode"] == "AI"
    assert env.stats.load_high_scores()[0]["strategy"] == "cycle"
    env.close()


def test_manual_scores_on_entry_and_finishes_full_board(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    game = GluttonousSnake()
    try:
        game._start_new_game("left")
        head = game.snake.head
        place_food(game, head.row, head.col - 1)

        game._advance_snake()

        assert len(game.snake.body) + 1 == game.settings.snake_init_length + 1
        assert game.stats.score == 1
        assert game.stats.game_active
        occupied = {(game.snake.head.row, game.snake.head.col)}
        occupied.update((cell.row, cell.col) for cell in game.snake.body)
        assert all((food.row, food.col) not in occupied for food in game.granary)

        prepare_final_apple(game)
        game._advance_snake()

        assert not game.stats.game_active
        assert game._won_game
        assert not game.granary
        assert game.stats.high_scores[0]["score"] == game.stats.score
        assert game.stats.high_scores[0]["mode"] == "HUMAN"
        game._update_screen()
        game._start_new_game("right")
        assert game.stats.game_active and not game._won_game
    finally:
        pygame.display.quit()


def test_ai_seed_controls_initial_and_replacement_food(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    env = SnakeAIEnv()

    def start_and_eat(seed):
        initial_obs, _ = env.reset(seed=seed)
        head = env.snake.head
        place_food(env, head.row, head.col - 1)
        next_obs, _, terminated, truncated, _ = env.step(1)
        assert not terminated and not truncated
        return initial_obs, next_obs

    first = start_and_eat(12)
    start_and_eat(23)
    repeated = start_and_eat(12)

    np.testing.assert_array_equal(first[0], repeated[0])
    np.testing.assert_array_equal(first[1], repeated[1])
    env.close()


def test_ai_reset_refreshes_displayed_score(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    env = SnakeAIEnv()
    zero_score_image = pygame.image.tobytes(env.score_board.score_image, "RGBA")
    env.stats.score = 17
    env.score_board.prep_score()
    assert pygame.image.tobytes(env.score_board.score_image, "RGBA") != zero_score_image

    env.reset()

    assert env.stats.score == 0
    assert pygame.image.tobytes(env.score_board.score_image, "RGBA") == zero_score_image
    env.close()
