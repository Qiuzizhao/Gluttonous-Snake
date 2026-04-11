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
        
        # 28 维输入 (8个方向 * 3个特征 + 4个方向)，256 隐藏层，3 维输出（直走，右转，左转）
        self.model = LinearQNet(28, 256, 3)
        self.trainer = QTrainer(self.model, lr=LR, gamma=self.gamma)

    def get_state(self, game):
        head = game.snake.head
        
        # 8个方向: 上, 下, 左, 右, 左上, 右上, 左下, 右下
        directions = [
            (-1, 0), (1, 0), (0, -1), (0, 1),
            (-1, -1), (-1, 1), (1, -1), (1, 1)
        ]
        
        state = []
        
        # 对于每个方向，发射射线探测距离
        for d_row, d_col in directions:
            dist_to_wall = 0
            dist_to_body = 0
            has_food = 0
            
            cur_row = head.row
            cur_col = head.col
            step = 1
            
            while True:
                cur_row += d_row
                cur_col += d_col
                
                # 检测是否碰到墙壁
                if cur_col < 0 or cur_row < 0 or cur_col >= game.settings.COL or cur_row >= game.settings.ROW:
                    dist_to_wall = 1.0 / step
                    break
                
                # 检测是否碰到身体
                if dist_to_body == 0:
                    for cell in game.snake.body:
                        if cur_row == cell.row and cur_col == cell.col:
                            dist_to_body = 1.0 / step
                            break
                            
                # 检测食物
                if has_food == 0 and len(game.granary) > 0:
                    food = game.granary.sprites()[0]
                    if cur_row == food.row and cur_col == food.col:
                        has_food = 1
                
                step += 1
                
            state.extend([dist_to_wall, dist_to_body, has_food])
            
        # 添加当前移动方向的 One-hot 编码
        dir_l = game.direction == Direction.LEFT
        dir_r = game.direction == Direction.RIGHT
        dir_u = game.direction == Direction.UP
        dir_d = game.direction == Direction.DOWN
        
        state.extend([dir_l, dir_r, dir_u, dir_d])

        return np.array(state, dtype=np.float32)

    def remember(self, state, action, reward, next_state, done):
        # 在这里直接将数据转换为 Tensor
        # 优化技巧: pin_memory() 锁页内存，使后续转移到 GPU 的非阻塞 (non-blocking) 传输速度翻倍
        state_t = torch.tensor(state, dtype=torch.float32).pin_memory().to(device, non_blocking=True)
        action_t = torch.tensor(action, dtype=torch.long).pin_memory().to(device, non_blocking=True)
        reward_t = torch.tensor([reward], dtype=torch.float32).pin_memory().to(device, non_blocking=True)
        next_state_t = torch.tensor(next_state, dtype=torch.float32).pin_memory().to(device, non_blocking=True)
        done_t = torch.tensor([1.0 if done else 0.0], dtype=torch.float32).pin_memory().to(device, non_blocking=True)
        
        self.memory.append((state_t, action_t, reward_t, next_state_t, done_t))

    def train_long_memory(self):
        if len(self.memory) > BATCH_SIZE:
            mini_sample = random.sample(self.memory, BATCH_SIZE)
        else:
            mini_sample = self.memory

        # 因为已经是 Tensor 了，直接用 torch.stack 拼接成 batch
        states, actions, rewards, next_states, dones = zip(*mini_sample)
        
        states = torch.stack(states)
        actions = torch.stack(actions)
        rewards = torch.cat(rewards)
        next_states = torch.stack(next_states)
        dones = torch.cat(dones)
        
        loss = self.trainer.train_step(states, actions, rewards, next_states, dones)
        return loss

    def train_short_memory(self, state, action, reward, next_state, done):
        # 统一转为 Tensor
        state_t = torch.tensor(state, dtype=torch.float32).pin_memory().to(device, non_blocking=True).unsqueeze(0)
        action_t = torch.tensor(action, dtype=torch.long).pin_memory().to(device, non_blocking=True).unsqueeze(0)
        reward_t = torch.tensor([reward], dtype=torch.float32).pin_memory().to(device, non_blocking=True)
        next_state_t = torch.tensor(next_state, dtype=torch.float32).pin_memory().to(device, non_blocking=True).unsqueeze(0)
        done_t = torch.tensor([1.0 if done else 0.0], dtype=torch.float32).pin_memory().to(device, non_blocking=True)
        
        loss = self.trainer.train_step(state_t, action_t, reward_t, next_state_t, done_t)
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
