import torch
import random
import numpy as np
from collections import deque
from model import LinearQNet, QTrainer, device
from snake_env_ai import Direction

MAX_MEMORY = 100_000
BATCH_SIZE = 1000
LR = 0.001

class Agent:
    def __init__(self):
        self.n_games = 0
        self.epsilon = 0 # 控制探索率
        self.gamma = 0.9 # 折扣因子
        self.memory = deque(maxlen=MAX_MEMORY) # 经验回放池
        
        # 11 维输入，256 隐藏层，3 维输出（直走，右转，左转）
        self.model = LinearQNet(11, 256, 3)
        self.trainer = QTrainer(self.model, lr=LR, gamma=self.gamma)

    def get_state(self, game):
        head = game.snake.head
        point_l = (head.row, head.col - 1)
        point_r = (head.row, head.col + 1)
        point_u = (head.row - 1, head.col)
        point_d = (head.row + 1, head.col)
        
        dir_l = game.direction == Direction.LEFT
        dir_r = game.direction == Direction.RIGHT
        dir_u = game.direction == Direction.UP
        dir_d = game.direction == Direction.DOWN

        state = [
            # Danger straight
            (dir_r and game.is_collision(point_r[0], point_r[1])) or 
            (dir_l and game.is_collision(point_l[0], point_l[1])) or 
            (dir_u and game.is_collision(point_u[0], point_u[1])) or 
            (dir_d and game.is_collision(point_d[0], point_d[1])),

            # Danger right
            (dir_u and game.is_collision(point_r[0], point_r[1])) or 
            (dir_d and game.is_collision(point_l[0], point_l[1])) or 
            (dir_l and game.is_collision(point_u[0], point_u[1])) or 
            (dir_r and game.is_collision(point_d[0], point_d[1])),

            # Danger left
            (dir_d and game.is_collision(point_r[0], point_r[1])) or 
            (dir_u and game.is_collision(point_l[0], point_l[1])) or 
            (dir_r and game.is_collision(point_u[0], point_u[1])) or 
            (dir_l and game.is_collision(point_d[0], point_d[1])),
            
            # Move direction
            dir_l,
            dir_r,
            dir_u,
            dir_d,
            
            # Food location
            # Note: The first food in granary is considered target
            game.granary.sprites()[0].col < game.snake.head.col if len(game.granary) > 0 else False,  # food left
            game.granary.sprites()[0].col > game.snake.head.col if len(game.granary) > 0 else False,  # food right
            game.granary.sprites()[0].row < game.snake.head.row if len(game.granary) > 0 else False,  # food up
            game.granary.sprites()[0].row > game.snake.head.row if len(game.granary) > 0 else False   # food down
            ]

        return np.array(state, dtype=int)

    def remember(self, state, action, reward, next_state, done):
        self.memory.append((state, action, reward, next_state, done))

    def train_long_memory(self):
        if len(self.memory) > BATCH_SIZE:
            mini_sample = random.sample(self.memory, BATCH_SIZE)
        else:
            mini_sample = self.memory

        states, actions, rewards, next_states, dones = zip(*mini_sample)
        loss = self.trainer.train_step(states, actions, rewards, next_states, dones)
        return loss

    def train_short_memory(self, state, action, reward, next_state, done):
        loss = self.trainer.train_step(state, action, reward, next_state, done)
        return loss

    def get_action(self, state):
        # 随训练次数增加，epsilon逐渐减小，探索减少，利用模型预测增加
        self.epsilon = 80 - self.n_games
        final_move = [0, 0, 0]
        
        if random.randint(0, 200) < self.epsilon:
            move = random.randint(0, 2)
            final_move[move] = 1
        else:
            state0 = torch.tensor(state, dtype=torch.float).to(device)
            prediction = self.model(state0)
            move = torch.argmax(prediction).item()
            final_move[move] = 1

        return final_move
