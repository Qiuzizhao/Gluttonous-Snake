# Gluttonous Snake RL (MaskablePPO + CNN)

本项目严格按照 [RL_Strategy.md](./RL_Strategy.md) 实现贪吃蛇强化学习训练与复现，核心为：

- 算法：`sb3-contrib` 的 `MaskablePPO`
- 策略网络：`CnnPolicy`（Nature CNN）
- 状态表示：`84x84x3` RGB（HWC）
- 动作空间：4 个离散方向 + 动作掩码
- 奖励机制：通关奖励 / 动态死亡惩罚 / 吃食奖励 / 距离引导奖励

## 目录结构

- `snake_env_ai.py`：训练环境（动作掩码、状态构造、奖励计算）
- `train.py`：训练主脚本（向量化采样、超参数、保存与日志）
- `train_cnn.py`：文档对应入口（调用 `train()`）
- `play.py`：加载模型进行可视化演示
- `main.py`：手动游玩入口
- `tests/`：单元测试与集成测试
- `benchmarks/benchmark_env.py`：性能基准脚本
- `reports/performance_benchmark.md`：性能报告输出文件
- `.github/workflows/ci.yml`：CI 流水线

## 环境准备

```bash
pip install -r requirements.txt
```

## 运行方式

### 1) 手动游玩

```bash
python main.py
```

### 2) 训练（文档默认配置）

```bash
python train_cnn.py
```

或使用可覆盖参数：

```bash
python train.py --total-timesteps 1000000 --n-envs 8 --device cpu
```

### 3) 模型演示

```bash
python play.py
```

## 测试

```bash
pytest -q
```

测试内容包括：

- 观察空间维度与类型校验（`84x84x3`, `uint8`）
- 动作掩码规则校验（禁止掉头 + 预判死亡）
- 奖励机制关键路径校验（距离奖励与吃食奖励）
- 步数上限终止规则校验（`grid_size * 4`）
- 训练最小冒烟集成测试（模型可正常训练并保存）

## 性能基准

执行：

```bash
python benchmarks/benchmark_env.py --episodes 20 --max-steps 500
```

输出：

- 报告文件：`reports/performance_benchmark.md`
- 指标：总步数、耗时、`steps/sec`

## CI

GitHub Actions 在每次 `push / pull_request` 时自动执行：

1. 安装依赖
2. 运行 `pytest -q`

工作流文件见：`.github/workflows/ci.yml`
