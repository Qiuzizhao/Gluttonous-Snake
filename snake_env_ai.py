import pygame
import random
import numpy as np
import math
import gymnasium as gym
from gymnasium import spaces
from settings import Settings
from game_stats import GameStats
from scoreboard import Scoreboard
from Gluttonous_Snake import Snake
from food import Food

# 定义方向常量
from enum import Enum
class Direction(Enum):
    RIGHT = 1
    LEFT = 2
    UP = 3
    DOWN = 4

class SnakeAIEnv(gym.Env):
    '''用于 AI 强化学习训练的贪吃蛇环境封装 (兼容 Stable-Baselines3)'''
    
    metadata = {"render_modes": ["human", "rgb_array"], "render_fps": 100}

    def __init__(self, render_mode=None):
        '''初始化环境'''
        super().__init__()
        pygame.init()
        self.settings = Settings()
        self.render_mode = render_mode
        
        # 动作空间：4 个离散的绝对方向
        # 0: UP, 1: LEFT, 2: RIGHT, 3: DOWN
        self.action_space = spaces.Discrete(4)
        
        # 状态空间：多通道 2D 图像用于 CNN
        # 文档要求：84x84x3 RGB图像
        self.grid_width = self.settings.COL
        self.grid_height = self.settings.ROW
        self.observation_space = spaces.Box(
            low=0, high=255, 
            shape=(3, 84, 84), 
            dtype=np.uint8
        )
        
        self.screen = None
        self._init_render()

        self.stats = GameStats(self)
        self.score_board = Scoreboard(self)
        self.snake = Snake(self)
        self.granary = pygame.sprite.Group()
        self.clock = pygame.time.Clock()
        
        self.reset()

    def _init_render(self):
        '''初始化或重新初始化渲染界面'''
        if self.render_mode == "human":
            self.screen = pygame.display.set_mode(self.settings.screen_size)
            pygame.display.set_caption("Gluttonous Snake AI - CNN")
        else:
            if self.screen is not None:
                pygame.display.quit()
            self.screen = pygame.Surface(self.settings.screen_size)

    def set_render_mode(self, render_mode):
        '''动态修改渲染模式'''
        self.render_mode = render_mode
        self._init_render()

    def _map_direction(self, dir_str):
        if dir_str == 'left':
            self.direction = Direction.LEFT
        elif dir_str == 'right':
            self.direction = Direction.RIGHT
        elif dir_str == 'up':
            self.direction = Direction.UP
        elif dir_str == 'down':
            self.direction = Direction.DOWN

    def reset(self, seed=None, options=None):
        '''重置环境状态 (SB3 规范)'''
        super().reset(seed=seed)
        
        self.stats.reset_stats()
        self.stats.game_active = True
        
        self.granary.empty()
        self._creat_granary()
        
        self.snake.initial_snake()
        self._map_direction(self.settings.snake_init_direction)
        
        self.frame_iteration = 0
        self.steps_without_food = 0 # 记录连续没吃到果子的步数
        self.is_eat = False
        
        return self._get_state(), {}

    def _creat_granary(self):
        is_not_full = len(self.granary) < self.settings.food_number
        while is_not_full:
            new_food = Food(self)
            self.granary.add(new_food)
            is_not_full = len(self.granary) < self.settings.food_number

    def action_masks(self) -> np.ndarray:
        """
        动作掩码，屏蔽会导致蛇后退或必然立刻死亡的动作。
        0: UP, 1: LEFT, 2: RIGHT, 3: DOWN
        返回: np.ndarray, shape (4,), 元素为 bool
        """
        masks = np.ones(4, dtype=bool)
        head = self.snake.head

        # 1. 屏蔽直接后退动作
        if self.direction == Direction.UP:
            masks[3] = False # 无法向下
        elif self.direction == Direction.DOWN:
            masks[0] = False # 无法向上
        elif self.direction == Direction.LEFT:
            masks[2] = False # 无法向右
        elif self.direction == Direction.RIGHT:
            masks[1] = False # 无法向左

        # 2. 屏蔽必然撞墙或撞自己的动作
        for act in range(4):
            if not masks[act]:
                continue
            
            # 模拟下一步位置
            next_row, next_col = head.row, head.col
            if act == 0:   # UP
                next_row -= 1
            elif act == 1: # LEFT
                next_col -= 1
            elif act == 2: # RIGHT
                next_col += 1
            elif act == 3: # DOWN
                next_row += 1

            # 检查是否撞墙
            if next_row < 0 or next_row >= self.settings.ROW or next_col < 0 or next_col >= self.settings.COL:
                masks[act] = False
                continue
                
            # 检查是否撞自己身体 (排除尾巴，因为如果没吃到食物，尾巴会缩进，但这里为简化，直接判断整个 body，保守策略)
            # 为了更精确，可以判断除去最后一个身体格以外的 body
            # 如果身体长度 >= 2，因为下一步可能移动，但尾部如果吃到食物不缩进，保守判断不包含全部body。
            # 这里简单判断: 除去目前 body 的最后一个节点（假设不吃食物时会前移）
            body_coords = [(cell.row, cell.col) for cell in self.snake.body[:-1]]
            if (next_row, next_col) in body_coords:
                masks[act] = False

        return masks

    def step(self, action):
        '''
        执行动作并返回结果 (SB3 规范)
        action: 0=UP, 1=LEFT, 2=RIGHT, 3=DOWN
        '''
        self.frame_iteration += 1
        self.steps_without_food += 1 # 每次 step 增加步数
        
        # 1. 处理退出事件 (只在渲染模式下)
        if self.render_mode == "human":
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    quit()

        # 2. 将 action 转换为绝对方向
        if action == 0:
            self.direction = Direction.UP
        elif action == 1:
            self.direction = Direction.LEFT
        elif action == 2:
            self.direction = Direction.RIGHT
        elif action == 3:
            self.direction = Direction.DOWN

        self.snake.direction = self.direction.name.lower()

        # 获取移动前的食物距离
        dist_before = self._get_distance_to_food()

        # 3. 移动蛇并检查是否吃食物
        self._check_eat_food()
        self.snake.move_snake(self.is_eat)
        self.snake.update()
        
        # 获取移动后的食物距离
        dist_after = self._get_distance_to_food()
        
        # 4. 初始化奖励参数
        reward = 0
        terminated = False
        truncated = False
        
        # RL_Strategy 参数计算
        snake_size = len(self.snake.body) + 1
        score = self.stats.score
        grid_size = self.settings.ROW * self.settings.COL
        initial_snake_length = 5
        max_growth = grid_size - initial_snake_length
        if max_growth <= 0:
            max_growth = 1 # 防御性编程
        
        # 胜利条件：蛇填满整个棋盘
        is_victory = snake_size >= grid_size
        
        if is_victory:
            terminated = True
            reward = max_growth * 0.1 # 巨额通关奖励
            return self._get_state(), reward, terminated, truncated, {"score": self.stats.score}

        # 检查是否因为长时间未吃到果子而饿死 (改为 500 步)
        starved_to_death = self.steps_without_food > 500
        
        if self._check_snake_hit() or starved_to_death:
            terminated = True
            # RL_Strategy: 输掉游戏时扣分公式。蛇越长，惩罚越小
            # - math.pow(max_growth, (grid_size - snake_size) / max_growth) * 0.1
            power_val = (grid_size - snake_size) / max_growth
            reward = -math.pow(max_growth, power_val) * 0.1
            return self._get_state(), reward, terminated, truncated, {"score": self.stats.score}

        # 5. 计算基础与事件奖励
        # 额外加扣分：接近果子加分，远离果子扣分。分数为蛇长度的倒数乘以系数
        if dist_after < dist_before:
            reward += (1.0 / snake_size) * 0.1
        elif dist_after > dist_before:
            reward -= (1.0 / snake_size) * 0.1

        if self.is_eat:
            self.steps_without_food = 0 # 吃到果子重置饿死计数器
            # RL_Strategy: 蛇越长，吃到每个果子的奖励越多
            # 兼容保留原先要求：(snake_size / grid_size) + (100.0 + score * 10.0) 结合在一起作为超强激励
            reward += (snake_size / grid_size) + 100.0 + score * 10.0
            # 吃到食物，重新渲染分数
            self.score_board.prep_score()
            self.score_board.check_high_score()
            
        # 6. 渲染画面
        if self.render_mode == "human":
            self._update_screen()
            self.clock.tick(100) # AI模式下可稍微加速

        return self._get_state(), reward, terminated, truncated, {"score": self.stats.score}

    def _get_distance_to_food(self):
        '''计算蛇头到第一个食物的曼哈顿距离'''
        if len(self.granary) > 0:
            food = self.granary.sprites()[0]
            head = self.snake.head
            return abs(head.col - food.col) + abs(head.row - food.row)
        return 0


    def _check_eat_food(self):
        self.is_eat = False
        for food in self.granary.sprites():
            if self.snake.head.row == food.row and self.snake.head.col == food.col:
                self.is_eat = True
                self.granary.remove(food)
                self._creat_granary()
                self.stats.score += 1
                break

    def _check_snake_hit(self):
        '''检测碰撞 (撞墙或撞自己)'''
        # 撞墙
        if self.snake.head.col < 0 or self.snake.head.row < 0 or \
           self.snake.head.col >= self.settings.COL or self.snake.head.row >= self.settings.ROW:
            return True
        # 撞自己
        for cell in self.snake.body:
            if self.snake.head.col == cell.col and self.snake.head.row == cell.row:
                return True
        return False

    def is_collision(self, pt_row, pt_col):
        '''预测给定坐标是否会碰撞，用于提取状态'''
        # 撞墙
        if pt_col < 0 or pt_row < 0 or pt_col >= self.settings.COL or pt_row >= self.settings.ROW:
            return True
        # 撞自己
        for cell in self.snake.body:
            if pt_col == cell.col and pt_row == cell.row:
                return True
        return False

    def _update_screen(self):
        self.screen.fill(self.settings.bg_color)
        self.snake.draw_snake()
        for food in self.granary.sprites():
            food.draw_food()
        self.score_board.show_score()
        pygame.display.flip()

    def valid_action_mask(self):
        return self.action_masks()

    def _get_state(self):
        '''生成 3 通道的 84x84 状态矩阵用于 CNN (极致性能优化版)'''
        grid_h = self.settings.ROW
        grid_w = self.settings.COL
        
        # 1. 初始化 12x12 网格
        grid = np.zeros((3, grid_h, grid_w), dtype=np.uint8)
        
        # 2. 向量化食物赋值：红色 [0, 0, 255] (通道2)
        foods = self.granary.sprites()
        if foods:
            food_r = [f.row for f in foods]
            food_c = [f.col for f in foods]
            valid_idx = [i for i in range(len(food_r)) if 0 <= food_r[i] < grid_h and 0 <= food_c[i] < grid_w]
            if valid_idx:
                r_valid = [food_r[i] for i in valid_idx]
                c_valid = [food_c[i] for i in valid_idx]
                grid[2, r_valid, c_valid] = 255
                
        # 3. 向量化蛇身与蛇尾亮度递减赋值
        body_len = len(self.snake.body)
        if body_len > 0:
            body_r = [cell.row for cell in self.snake.body]
            body_c = [cell.col for cell in self.snake.body]
            
            # 过滤合法坐标
            valid_idx = [i for i in range(body_len) if 0 <= body_r[i] < grid_h and 0 <= body_c[i] < grid_w]
            
            if valid_idx:
                r_valid = [body_r[i] for i in valid_idx]
                c_valid = [body_c[i] for i in valid_idx]
                
                # 预先计算所有节点的亮度: 线性递减，最亮 200，最暗 50
                # 若 length=1, i=0 => 200
                denom = max(1, body_len - 1)
                brightness_arr = np.array([int(200 - (150 * (i / denom))) for i in valid_idx], dtype=np.uint8)
                
                # 批量赋值灰色蛇身 (R=G=B)
                grid[:, r_valid, c_valid] = brightness_arr
                
                # 处理蛇尾 (最后一个节点): 覆盖为蓝色 [255, 0, 0] (通道0=255, 通道1=0, 通道2=0)
                # 需检查最后一个节点是否合法
                if (body_len - 1) in valid_idx:
                    tail_r = body_r[-1]
                    tail_c = body_c[-1]
                    grid[:, tail_r, tail_c] = 0   # 清除灰色
                    grid[0, tail_r, tail_c] = 255 # 通道0设蓝
                    
        # 4. 蛇头：绿色 [0, 255, 0] (通道1)
        head_r = self.snake.head.row
        head_c = self.snake.head.col
        if 0 <= head_r < grid_h and 0 <= head_c < grid_w:
            # 头覆盖掉之前可能存在的颜色
            grid[:, head_r, head_c] = 0
            grid[1, head_r, head_c] = 255
            
        # 5. 超高速放大到 84x84 (利用 Numpy kron)
        scale_h = 84 // grid_h
        scale_w = 84 // grid_w
        
        # kron (Kronecker乘积) 比连续 repeat 效率高且内存连续性更好
        # 对于每个通道分别使用 kron 进行分块复制
        ones_matrix = np.ones((scale_h, scale_w), dtype=np.uint8)
        state = np.array([np.kron(grid[i], ones_matrix) for i in range(3)], dtype=np.uint8)
        
        return state
