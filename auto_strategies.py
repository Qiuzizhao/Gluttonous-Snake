from collections import deque
from dataclasses import dataclass
from heapq import heappop, heappush
from itertools import count


@dataclass(frozen=True)
class Strategy:
    number: str
    label: str
    description: str
    uses_model: bool = False


STRATEGIES = {
    "cycle": Strategy("01", "哈密顿回路", "沿覆盖整个棋盘的闭合路线前进。稳定满分，路线较长。"),
    "astar": Strategy("02", "A* 寻路", "按蛇身和蛇尾的变化寻找当前苹果。找不到路线时优先走向开阔区域。"),
    "shortcut": Strategy("03", "回路 + 安全捷径", "保持蛇头与尾巴在回路上的顺序，有安全近路时优先走近路。"),
    "astar_cycle": Strategy("04", "回路 + A*", "用 A* 在安全回路约束内搜索到苹果的路径，兼顾通关和步数。"),
    "ppo": Strategy("05", "AI 模型（PPO）", "加载已训练的 PPO 模型，由模型在合法动作中选择下一步。", True),
    "ppo_shortcut": Strategy("06", "PPO + 安全捷径", "先用回路筛选安全动作，再交给已训练的 PPO 模型选择。", True),
}
DEFAULT_STRATEGY = "shortcut"
CYCLE_STRATEGIES = {"cycle", "shortcut", "astar_cycle", "ppo_shortcut"}
SEARCH_BUDGET = 600


class AutoPlanner:
    def __init__(self, env, strategy):
        self.strategy = strategy
        self.width = env.grid_w
        self.height = env.grid_h
        self.size = self.width * self.height
        self.neighbors = self._build_neighbors(env)
        self.rank = self._cycle_ranks(self._body(env)) if strategy in CYCLE_STRATEGIES else None
        self.route = deque()
        self.route_food = None

    def choose(self, env, model, observation):
        mask = env.action_masks()
        if self.strategy == "ppo":
            return self._model_action(model, observation, mask)

        body = self._body(env)
        food = next(iter(env.granary))
        target = self._cell_id(food.row, food.col)
        candidates = {
            action: cell for action, cell in self.neighbors[body[0]] if mask[action]
        }
        if self.rank is not None:
            advances = self._safe_advances(body, target, candidates.items())
            candidates = {action: candidates[action] for action in advances}
            if self.strategy == "cycle":
                return next(action for action, advance in advances.items() if advance == 1)
            if self.strategy == "shortcut":
                return max(advances, key=advances.get)
            if self.strategy == "ppo_shortcut":
                safe_mask = [action in advances for action in range(env.action_space.n)]
                return self._model_action(model, observation, safe_mask)

        if self.route_food != target or not self.route or self.route[0] not in candidates:
            self.route = self._astar(body, target, candidates, env.step_limit - env.steps_without_food)
            self.route_food = target
        if self.route:
            return self.route.popleft()

        if self.rank is not None:
            return max(advances, key=advances.get)
        return self._escape_action(body, target, candidates)

    @staticmethod
    def _model_action(model, observation, mask):
        action, _ = model.predict(observation, action_masks=mask, deterministic=True)
        return int(action)

    def _cell_id(self, row, col):
        return row * self.width + col

    def _body(self, env):
        return (self._cell_id(env.snake.head.row, env.snake.head.col),) + tuple(
            self._cell_id(cell.row, cell.col) for cell in env.snake.body
        )

    def _build_neighbors(self, env):
        offsets = [
            (action, env.snake.MOVE_OFFSETS[direction.name.lower()])
            for action, direction in env.ACTION_TO_DIR.items()
        ]
        return [
            tuple(
                (action, self._cell_id(row + dr, col + dc))
                for action, (dr, dc) in offsets
                if 0 <= row + dr < self.height and 0 <= col + dc < self.width
            )
            for row in range(self.height)
            for col in range(self.width)
        ]

    def _cycle_ranks(self, body):
        rows, cols = self.height, self.width
        transpose = bool(rows % 2)
        if transpose:
            rows, cols = cols, rows
        if rows % 2 or min(rows, cols) < 2:
            raise ValueError("当前棋盘尺寸不支持闭合回路")

        path = [(0, col) for col in range(cols)]
        for row in range(1, rows):
            order = range(cols - 1, 0, -1) if row % 2 else range(1, cols)
            path.extend((row, col) for col in order)
        path.extend((row, 0) for row in range(rows - 1, 0, -1))
        cells = [self._cell_id(col, row) if transpose else self._cell_id(row, col) for row, col in path]

        for cycle in (cells, cells[::-1]):
            rank = [0] * self.size
            for index, cell in enumerate(cycle):
                rank[cell] = index
            if all((rank[a] - rank[b]) % self.size == 1 for a, b in zip(body, body[1:])):
                return rank
        raise ValueError("开局蛇身与闭合回路不匹配")

    def _safe_advances(self, body, food, moves):
        # Advancing toward the apple without overtaking the tail preserves
        # the order of all segments and an available next move on the cycle.
        head_rank = self.rank[body[0]]
        distance = lambda cell: (self.rank[cell] - head_rank) % self.size
        limit = min(distance(body[-1]), distance(food))
        return {
            action: advance
            for action, cell in moves
            if 0 < (advance := distance(cell)) <= limit
        }

    def _astar(self, start, goal, first_moves, step_limit):
        if not first_moves:
            return deque()
        sequence = count()
        frontier = [(self._distance(start[0], goal), next(sequence), 0, start)]
        steps = {start: 0}
        parents = {}
        visited = 0

        while frontier and visited < SEARCH_BUDGET:
            _, _, elapsed, body = heappop(frontier)
            if steps[body] != elapsed:
                continue
            if body[0] == goal:
                route = deque()
                while body != start:
                    body, action = parents[body]
                    route.appendleft(action)
                return route
            visited += 1
            next_elapsed = elapsed + 1
            if next_elapsed > step_limit:
                continue

            moves = self.neighbors[body[0]]
            allowed = first_moves if body == start else (
                self._safe_advances(body, goal, moves) if self.rank is not None else None
            )
            for action, cell in moves:
                if allowed is not None and action not in allowed:
                    continue
                eats = cell == goal
                # The old tail is free on the next step only if the snake does not grow.
                remaining_body = body if eats else body[:-1]
                if cell == body[1] or cell in remaining_body:
                    continue
                next_body = (cell,) + remaining_body
                if next_elapsed >= steps.get(next_body, step_limit + 1):
                    continue
                steps[next_body] = next_elapsed
                parents[next_body] = body, action
                priority = next_elapsed + self._distance(cell, goal)
                heappush(frontier, (priority, next(sequence), next_elapsed, next_body))

        return deque()

    def _distance(self, start, goal):
        start_row, start_col = divmod(start, self.width)
        goal_row, goal_col = divmod(goal, self.width)
        return abs(start_row - goal_row) + abs(start_col - goal_col)

    def _escape_action(self, body, goal, candidates):
        def space_and_distance(action):
            start = candidates[action]
            blocked = set(body if start == goal else body[:-1])
            open_cells = {start}
            frontier = [start]
            while frontier:
                for _, cell in self.neighbors[frontier.pop()]:
                    if cell not in blocked and cell not in open_cells:
                        open_cells.add(cell)
                        frontier.append(cell)
            return len(open_cells), -self._distance(start, goal)

        return max(candidates, key=space_and_distance, default=0)
