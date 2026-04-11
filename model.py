import torch
import torch.nn as nn
import torch.optim as optim
import torch.nn.functional as F
import os

# 性能优化指南：启用 Tensor Cores 计算以提升 RTX 40 系显卡性能
torch.set_float32_matmul_precision('high')

# 自动检测并使用 CUDA 硬件加速
device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')

class LinearQNet(nn.Module):
    def __init__(self, input_size, hidden_size, output_size):
        super().__init__()
        self.linear1 = nn.Linear(input_size, hidden_size)
        self.linear2 = nn.Linear(hidden_size, output_size)
        
        # 将模型加载到 device 上
        self.to(device)
        
        # 性能优化指南：启用 cuDNN 自动调谐器 (对于卷积网络或具有底层优化的算子)
        torch.backends.cudnn.benchmark = True
        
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
        # 此时传进来的已经是位于 device 的 Tensor 且维度已统一 (N, feature_size)
        
        # 1. 预测当前状态的 Q 值
        pred = self.model(state)

        # 2. 计算目标 Q 值 (全部在 GPU 上进行张量操作，完全矢量化消除 for 循环)
        target = pred.clone()
        
        # 预测下一步的所有 Q 值
        with torch.no_grad():
            next_pred = self.model(next_state)
            max_next_pred = torch.max(next_pred, dim=1)[0]

        # 矢量化计算目标 Q 值
        # 如果 done=True (1)，则 done_mask 为 0；如果 done=False (0)，则 done_mask 为 1
        done_mask = 1.0 - done
        
        # Q_new = reward + gamma * max(next_pred) * (1 - done)
        Q_new = reward + self.gamma * max_next_pred * done_mask
        
        # 获取 action 中值为 1 的索引
        action_indices = torch.argmax(action, dim=1)
        
        # 批量更新 target
        batch_indices = torch.arange(len(done))
        target[batch_indices, action_indices] = Q_new
            
        # 3. 梯度下降
        # 优化技巧: set_to_none=True 避免内存清零开销，直接释放内存
        self.optimizer.zero_grad(set_to_none=True)
        loss = self.criterion(target, pred)
        loss.backward()
        self.optimizer.step()
        
        return loss.item()
