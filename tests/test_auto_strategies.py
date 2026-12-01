import pytest

from auto_strategies import AutoPlanner
from cell import Cell
from food import Food
from snake_env_ai import SnakeAIEnv


class ModelChoosingLastLegalAction:
    def predict(self, observation, *, action_masks, deterministic):
        assert deterministic
        return max(action for action, allowed in enumerate(action_masks) if allowed), None


@pytest.mark.parametrize("strategy", ["cycle", "shortcut", "astar_cycle", "ppo_shortcut"])
def test_cycle_strategies_clear_the_board(strategy):
    env = SnakeAIEnv()
    observation, _ = env.reset(seed=7)
    planner = AutoPlanner(env, strategy)
    model = ModelChoosingLastLegalAction() if strategy == "ppo_shortcut" else None

    for _ in range(env.grid_size ** 2):
        action = planner.choose(env, model, observation)
        assert env.action_masks()[action]
        observation, _, terminated, truncated, info = env.step(action)
        assert not truncated
        if terminated:
            break

    assert terminated and info["score"] == env.grid_size - env.settings.snake_init_length


def test_astar_can_cross_the_old_tail_on_the_shortest_route():
    env = SnakeAIEnv()
    observation, _ = env.reset(seed=7)
    env.snake.head = Cell(1, 1, env)
    env.snake.body = [Cell(1, 2, env), Cell(2, 2, env), Cell(2, 1, env)]
    env.direction = env._str_to_direction("left")
    env.snake.direction = "left"
    env.granary.empty()
    env.granary.add(Food(env, 3, 1))
    planner = AutoPlanner(env, "astar")

    for _ in range(2):
        action = planner.choose(env, None, observation)
        assert action == 3
        observation, _, terminated, truncated, info = env.step(action)
        assert not terminated and not truncated

    assert info["score"] == 1
