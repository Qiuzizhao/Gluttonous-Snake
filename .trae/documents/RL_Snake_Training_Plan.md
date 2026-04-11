# 贪吃蛇 AI 强化学习训练计划

## 1. 概述 (Summary)
本项目旨在通过深度强化学习（Deep Q-Network, DQN）训练一个 AI 代理来自动游玩现有的贪吃蛇游戏。
针对用户提出的“制作网页Dashboard”的需求，本计划将采用机器学习界最标准的 **TensorBoard** 工具。它会在本地自动启动一个 Web 服务（网页 Dashboard），实时且专业地展示 AI 训练过程中的各项指标（如得分、平均分、损失函数等），而无需从零手写前端和后端代码。
同时，训练过程将支持 **UI 渲染切换开关**，以在需要观察时开启画面，在追求速度时关闭画面。

## 2. 现状分析 (Current State Analysis)
- 当前的 `main.py` 内部包含了一个 `while True` 的死循环，强耦合了 Pygame 的事件监听、画面渲染和游戏逻辑。
- 现有的 `GluttonousSnake` 类设计是面向人类玩家的，通过键盘/鼠标改变 `self.snake.direction`。
- 为了让 AI 能够玩游戏，我们需要将游戏逻辑解耦成强化学习标准的“环境（Environment）”接口：即具备 `reset()`（重置环境）和 `step(action)`（执行动作并返回状态、奖励、是否结束）的方法。

## 3. 提出的更改 (Proposed Changes)

我们将保持原有供人类游玩的代码不变，新增 AI 训练所需的文件模块：

### 3.1 创建 AI 游戏环境 `snake_env_ai.py`
- **目的**：封装供 AI 交互的游戏环境。
- **具体实现**：
  - 移除原来的死循环和延时（`clock.tick` 仅在开启 UI 时起作用）。
  - 提供 `reset()` 方法：初始化蛇和食物的位置。
  - 提供 `step(action)` 方法：
    - AI 的动作空间为 3 个离散值：`[1, 0, 0]`（直走）、`[0, 1, 0]`（右转）、`[0, 0, 1]`（左转）。
    - 根据动作计算新的蛇头方向并移动。
    - 碰撞检测（撞墙或撞自己），如果碰撞则 `done = True`，给予负奖励（如 -10）。
    - 进食检测，如果吃到食物，给予正奖励（如 +10）。
    - 返回 `reward` (奖励), `done` (是否结束), `score` (得分)。
  - 提供 `render` 开关控制：通过参数决定是否调用 `pygame.display.flip()` 和绘制逻辑。

### 3.2 创建神经网络模型 `model.py`
- **目的**：使用 PyTorch 构建 Q 值网络。
- **具体实现**：
  - **CUDA 硬件加速**：代码中将自动检测环境是否支持 CUDA（`torch.device('cuda' if torch.cuda.is_available() else 'cpu')`），确保在支持的 NVIDIA 显卡上全速运行。
  - 构建一个多层感知机（MLP），例如：输入层（11个神经元） -> 隐藏层（256个神经元） -> 输出层（3个神经元，对应3个动作的Q值）。
  - 实现 `QTrainer` 类：使用 Adam 优化器和 MSE 损失函数来更新网络权重。

### 3.3 创建强化学习代理 `agent.py`
- **目的**：实现 DQN 算法的核心逻辑。
- **具体实现**：
  - **状态表示 (State)**：提取 11 个维度的状态（前方危险、右侧危险、左侧危险、当前方向的4个One-hot值、食物相对蛇头的4个方向位）。
  - **经验回放 (Experience Replay)**：使用 `collections.deque` 存储历史数据 `(state, action, reward, next_state, done)`，用于打破数据相关性。
  - **动作选择 (Action Selection)**：使用 ε-greedy 策略，初期多随机探索，后期多利用模型预测。
  - **训练机制**：实现 `train_short_memory`（单步训练）和 `train_long_memory`（批量回放训练）。

### 3.4 创建主训练脚本 `train.py`
- **目的**：串联环境、代理和模型，执行训练大循环。
- **具体实现**：
  - 实例化 `Agent` 和 `SnakeAIEnv`。
  - 在循环中不断获取状态、执行动作、获取反馈并训练模型。
  - 集成 `torch.utils.tensorboard.SummaryWriter`：在每局游戏结束时，将当前得分、平均得分等指标写入日志文件。
  - 定期保存表现最好的模型权重（`.pth` 文件）。

## 4. 假设与决策 (Assumptions & Decisions)
- **Dashboard 方案决策**：采纳 TensorBoard 替代手写 Web Dashboard。TensorBoard 是深度学习标准的监控看板，只需要在命令行运行 `tensorboard --logdir runs` 即可在浏览器中查看专业美观的训练折线图。
- **框架决策**：使用 PyTorch。
- **渲染模式决策**：环境类初始化时接受 `render_mode=True/False` 参数，供用户随时调整。

## 5. 验证步骤 (Verification Steps)
1. 检查环境中是否安装了 PyTorch 和 TensorBoard (`pip install torch torchvision tensorboard`)。
2. 运行 `python train.py`，观察控制台是否输出每轮的训练成绩。
3. 开启新的终端，运行 `tensorboard --logdir runs`，打开浏览器访问 `http://localhost:6006`，验证是否能看到实时更新的训练折线图。
4. 观察 AI 是否随着训练轮数的增加，逐渐学会避开墙壁并寻找食物，平均分是否呈上升趋势。