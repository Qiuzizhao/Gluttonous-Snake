import math

import numpy as np
import pygame

from snake_env_ai import SnakeAIEnv


class DummyFood(pygame.sprite.Sprite):
    def __init__(self, row, col):
        super().__init__()
        self.row = row
        self.col = col


def _set_single_food(env: SnakeAIEnv, row: int, col: int):
    env.granary.empty()
    env.granary.add(DummyFood(row, col))


def test_observation_space_matches_strategy():
    env = SnakeAIEnv(render_mode=None)
    obs, _ = env.reset(seed=0)
    assert obs.shape == (84, 84, 3)
    assert obs.dtype == np.uint8
    env.close()


def test_action_masks_block_reverse_and_wall():
    env = SnakeAIEnv(render_mode=None)
    env.reset(seed=1)
    env.snake.head.row = 0
    env.snake.head.col = 0
    env.direction = env._str_to_direction("up")
    env.snake.direction = "up"
    masks = env.action_masks()
    assert masks[3] == False  # reverse (DOWN) blocked
    assert masks[0] == False  # UP would hit wall
    env.close()


def test_eat_reward_formula_with_distance_bonus():
    env = SnakeAIEnv(render_mode=None)
    env.reset(seed=2)
    env.direction = env._str_to_direction("left")
    env.snake.direction = "left"

    # 在蛇头左侧放食物，下一步吃到
    target_row = env.snake.head.row
    target_col = env.snake.head.col - 1
    _set_single_food(env, target_row, target_col)

    obs, reward, terminated, truncated, info = env.step(1)  # LEFT
    assert not terminated
    assert not truncated
    assert info["score"] == 1

    # 吃到后长度从3变4（按当前设定），奖励 = 距离奖励 + 吃食奖励
    snake_size = len(env.snake.body) + 1
    expected = (1.0 / snake_size) * 0.1 + (snake_size / (env.settings.ROW * env.settings.COL))
    assert math.isclose(reward, expected, rel_tol=1e-6)
    env.close()


def test_step_limit_uses_grid_size_times_4():
    env = SnakeAIEnv(render_mode=None)
    env.reset(seed=3)
    env.steps_without_food = env.settings.ROW * env.settings.COL * 4 - 1

    # 让蛇执行一步但不吃食物
    _set_single_food(env, env.snake.head.row, env.snake.head.col + 3)
    obs, reward, terminated, truncated, info = env.step(0)
    assert terminated is True
    assert truncated is False
    assert reward < 0
    env.close()
