import pygame
import random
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

class SnakeAIEnv:
    '''用于 AI 强化学习训练的贪吃蛇环境封装'''

    def __init__(self, render_mode=False):
        '''初始化环境'''
        pygame.init()
        self.settings = Settings()
        self.render_mode = render_mode
        
        # 视情况开启 UI 渲染
        if self.render_mode:
            self.screen = pygame.display.set_mode(self.settings.screen_size)
            pygame.display.set_caption("Gluttonous Snake AI")
        else:
            # 在不渲染模式下，可以创建一个隐藏的 surface 避免报错
            self.screen = pygame.Surface(self.settings.screen_size)

        self.stats = GameStats(self)
        self.score_board = Scoreboard(self)
        self.snake = Snake(self)
        self.granary = pygame.sprite.Group()
        self.clock = pygame.time.Clock()
        
        # 将原始左/右/上/下映射到 Enum
        self._map_direction(self.settings.snake_init_direction)

        self.reset()

    def _map_direction(self, dir_str):
        if dir_str == 'left':
            self.direction = Direction.LEFT
        elif dir_str == 'right':
            self.direction = Direction.RIGHT
        elif dir_str == 'up':
            self.direction = Direction.UP
        elif dir_str == 'down':
            self.direction = Direction.DOWN

    def reset(self):
        '''重置环境状态'''
        self.stats.reset_stats()
        self.stats.game_active = True
        
        self.granary.empty()
        self._creat_granary()
        
        self.snake.initial_snake()
        self._map_direction(self.settings.snake_init_direction)
        
        self.frame_iteration = 0
        self.is_eat = False
        
        return self._get_state()

    def _creat_granary(self):
        is_not_full = len(self.granary) < self.settings.food_number
        while is_not_full:
            new_food = Food(self)
            self.granary.add(new_food)
            is_not_full = len(self.granary) < self.settings.food_number

    def step(self, action):
        '''
        执行动作并返回结果
        action: [直走, 右转, 左转]
        '''
        self.frame_iteration += 1
        
        # 1. 处理退出事件 (只在渲染模式下)
        if self.render_mode:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    quit()

        # 2. 根据动作决定新方向
        self._move(action)
        
        # 同步方向给蛇对象
        if self.direction == Direction.UP:
            self.snake.direction = 'up'
        elif self.direction == Direction.DOWN:
            self.snake.direction = 'down'
        elif self.direction == Direction.LEFT:
            self.snake.direction = 'left'
        elif self.direction == Direction.RIGHT:
            self.snake.direction = 'right'

        # 获取移动前的食物距离
        dist_before = self._get_distance_to_food()

        # 3. 移动蛇并检查是否吃食物
        self._check_eat_food()
        self.snake.move_snake(self.is_eat)
        self.snake.update()
        
        # 获取移动后的食物距离
        dist_after = self._get_distance_to_food()
        
        # 4. 检查碰撞或超时
        reward = 0
        game_over = False
        if self._check_snake_hit() or self.frame_iteration > 100 * len(self.snake.body):
            game_over = True
            reward = -10
            return self._get_state(), reward, game_over, self.stats.score

        # 5. 计算奖励
        if self.is_eat:
            reward = 10
            # 吃到食物，重新渲染分数
            self.score_board.prep_score()
            self.score_board.check_high_score()
        else:
            # 增加密集奖励：靠近食物给予正奖励，远离给予负奖励
            if dist_after < dist_before:
                reward = 1
            else:
                reward = -1
            
        # 6. 渲染画面
        if self.render_mode:
            self._update_screen()
            self.clock.tick(100) # AI模式下可稍微加速

        return self._get_state(), reward, game_over, self.stats.score

    def _get_distance_to_food(self):
        '''计算蛇头到第一个食物的曼哈顿距离'''
        if len(self.granary) > 0:
            food = self.granary.sprites()[0]
            head = self.snake.head
            return abs(head.col - food.col) + abs(head.row - food.row)
        return 0

    def _move(self, action):
        # [straight, right, left]
        clock_wise = [Direction.RIGHT, Direction.DOWN, Direction.LEFT, Direction.UP]
        idx = clock_wise.index(self.direction)

        if action[0] == 1:
            new_dir = clock_wise[idx] # 直走
        elif action[1] == 1:
            next_idx = (idx + 1) % 4
            new_dir = clock_wise[next_idx] # 右转
        else: # action[2] == 1
            next_idx = (idx - 1) % 4
            new_dir = clock_wise[next_idx] # 左转

        self.direction = new_dir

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

    def _get_state(self):
        '''状态获取将在 Agent 中实现，这里可以保留占位或留给 Agent 调用'''
        pass
