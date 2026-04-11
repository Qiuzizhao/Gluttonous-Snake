import torch
import torch.nn as nn
import torch.optim as optim
import torch.nn.functional as F
import os

# 自动检测并使用 CUDA 硬件加速
device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')

class LinearQNet(nn.Module):
    def __init__(self, input_size, hidden_size, output_size):
        super().__init__()
        self.linear1 = nn.Linear(input_size, hidden_size)
        self.linear2 = nn.Linear(hidden_size, output_size)
        
        # 将模型加载到 device 上
        self.to(device)
        
        # 可选：如果环境支持 torch.compile (PyTorch >= 2.0)，且在 Linux 或 Windows 的新版本上
        # 可以尝试编译模型加速前向和反向传播
        try:
            self = torch.compile(self)
            print("Model compiled with torch.compile() for faster training!")
        except:
            pass

    def forward(self, x):
        x = F.relu(self.linear1(x))
        x = self.linear2(x)
        return x

    def save(self, file_name='model.pth'):
        model_folder_path = './model'
        if not os.path.exists(model_folder_path):
            os.makedirs(model_folder_path)
        file_path = os.path.join(model_folder_path, file_name)
        torch.save(self.state_dict(), file_path)

class QTrainer:
    def __init__(self, model, lr, gamma):
        self.lr = lr
        self.gamma = gamma
        self.model = model
        self.optimizer = optim.Adam(model.parameters(), lr=self.lr)
        self.criterion = nn.MSELoss()

    def train_step(self, state, action, reward, next_state, done):
        import numpy as np
        # 如果传入的是 tuple/list，先转换为 np.array 加速
        if isinstance(state, tuple) or isinstance(state, list):
            state = np.array(state)
            next_state = np.array(next_state)
            action = np.array(action)
            reward = np.array(reward)

        # 转移到 device
        state = torch.tensor(state, dtype=torch.float).to(device)
        next_state = torch.tensor(next_state, dtype=torch.float).to(device)
        action = torch.tensor(action, dtype=torch.long).to(device)
        reward = torch.tensor(reward, dtype=torch.float).to(device)
        
        # 统一维度
        if len(state.shape) == 1:
            state = torch.unsqueeze(state, 0)
            next_state = torch.unsqueeze(next_state, 0)
            action = torch.unsqueeze(action, 0)
            reward = torch.unsqueeze(reward, 0)
            done = (done, )

        # 1. 预测当前状态的 Q 值
        pred = self.model(state)

        # 2. 计算目标 Q 值 (全部在 GPU 上进行张量操作)
        target = pred.clone()
        
        # 预测下一步的所有 Q 值
        with torch.no_grad():
            next_pred = self.model(next_state)
            max_next_pred = torch.max(next_pred, dim=1)[0]

        for idx in range(len(done)):
            Q_new = reward[idx]
            if not done[idx]:
                Q_new = reward[idx] + self.gamma * max_next_pred[idx]
            
            target[idx, torch.argmax(action[idx])] = Q_new
            
        # 3. 梯度下降
        self.optimizer.zero_grad()
        loss = self.criterion(target, pred)
        loss.backward()
        self.optimizer.step()
        
        return loss.item()
