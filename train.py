import os
import time
import argparse
import gymnasium as gym
import torch as th
from torch import nn
import torch.backends.cudnn as cudnn

# 底层性能优化：开启 cuDNN 基准测试和 TensorFloat-32 (TF32) 支持
cudnn.benchmark = True
th.set_float32_matmul_precision('high')

from stable_baselines3 import DQN
from stable_baselines3.common.callbacks import BaseCallback
from stable_baselines3.common.monitor import Monitor
from stable_baselines3.common.torch_layers import BaseFeaturesExtractor
from stable_baselines3.common.vec_env import DummyVecEnv

from snake_env_ai import SnakeAIEnv

class SnakeCNN(BaseFeaturesExtractor):
    """
    Custom CNN feature extractor for the Snake 30x40 grid observation space.
    """
    def __init__(self, observation_space: gym.spaces.Box, features_dim: int = 256):
        super().__init__(observation_space, features_dim)
        n_input_channels = observation_space.shape[0]
        self.cnn = nn.Sequential(
            nn.Conv2d(n_input_channels, 32, kernel_size=3, stride=1, padding=1),
            nn.ReLU(),
            nn.Conv2d(32, 64, kernel_size=3, stride=2, padding=1),
            nn.ReLU(),
            nn.Conv2d(64, 64, kernel_size=3, stride=2, padding=1),
            nn.ReLU(),
            nn.Flatten(),
        )

        with th.no_grad():
            # Compute shape by doing one forward pass
            n_flatten = self.cnn(
                th.as_tensor(observation_space.sample()[None]).float()
            ).shape[1]

        self.linear = nn.Sequential(nn.Linear(n_flatten, features_dim), nn.ReLU())

    def forward(self, observations: th.Tensor) -> th.Tensor:
        return self.linear(self.cnn(observations))

class SnakeCallback(BaseCallback):
    """
    Custom callback to log game progress, scores, save the best model,
    and optionally render a game every N games.
    """
    def __init__(self, render_freq=1000, verbose=0):
        super().__init__(verbose)
        self.game_count = 0
        self.record = 0
        self.start_time = time.time()
        self.game_start_time = time.time()
        self.render_freq = render_freq
        
    def _run_render_episode(self):
        """运行一局带有 UI 渲染的游戏"""
        print(f"\n--- Starting render episode for Game {self.game_count} ---")
        # 创建一个带有渲染的独立环境用于展示
        render_env = SnakeAIEnv(render_mode="human")
        render_env.settings.fps = 60 # 临时调低帧率到 60
        
        obs, _ = render_env.reset()
        done = False
        
        while not done:
            # 处理退出事件以防卡死
            import pygame
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.display.quit() # 仅关闭显示窗口，不要 quit() 整个 pygame，否则主环境字体渲染会崩溃
                    return
                    
            # 预测动作（确保传入模型所在的 device）
            action, _ = self.model.predict(obs, deterministic=True)
            obs, reward, terminated, truncated, info = render_env.step(int(action))
            done = terminated or truncated
            
            # 限制渲染速度
            render_env.clock.tick(render_env.settings.fps)
            
        score = info.get('score', 0)
        print(f"--- Render episode finished. Score: {score} ---\n")
        
        # 清理渲染窗口
        pygame.display.quit()

    def _on_step(self) -> bool:
        # Check if an episode ended
        for idx, done in enumerate(self.locals.get("dones")):
            if done:
                self.game_count += 1
                
                # Get the score from the info dict
                info = self.locals.get("infos")[idx]
                score = info.get("score", 0)
                
                if score > self.record:
                    self.record = score
                    model_filename = f"model/model_game{self.game_count}_score{score}.zip"
                    if not os.path.exists("model"):
                        os.makedirs("model")
                    self.model.save(model_filename)
                
                current_time = time.time()
                total_time = current_time - self.start_time
                game_time = current_time - self.game_start_time
                
                total_m, total_s = divmod(int(total_time), 60)
                total_h, total_m = divmod(total_m, 60)
                
                print(f"Game {self.game_count} | Score: {score} | Record: {self.record} | "
                      f"Game Time: {game_time:.2f}s | "
                      f"Total Time: {total_h:02d}h {total_m:02d}m {total_s:02d}s")
                      
                # Add custom metrics to TensorBoard
                self.logger.record("training/score", score)
                self.logger.record("training/record", self.record)
                
                self.game_start_time = time.time()
                
                # 每隔 render_freq (默认200) 局，暂停训练，弹窗演示一次
                if self.game_count % self.render_freq == 0:
                    self._run_render_episode()
                
        return True

def train(render_mode=False):
    log_dir = "runs/snake_ai_training"
    os.makedirs(log_dir, exist_ok=True)
    os.makedirs("model", exist_ok=True)

    # 1. Create and wrap the environment
    # 性能优化：使用 DummyVecEnv 开启向量化环境。
    # 即使在单线程下，也能在 Rollout 时将多个环境的状态拼成 Batch，大幅提升 GPU 的单次推理效率。
    n_envs = 8 if not render_mode else 1
    
    def make_env():
        def _init():
            env = SnakeAIEnv(render_mode="human" if render_mode else None)
            return Monitor(env)
        return _init
        
    env = DummyVecEnv([make_env() for _ in range(n_envs)])

    # 2. Define custom policy arguments for the CNN feature extractor
    policy_kwargs = dict(
        features_extractor_class=SnakeCNN,
        features_extractor_kwargs=dict(features_dim=256),
    )

    # 3. Initialize DQN model
    model = DQN(
        "CnnPolicy", 
        env, 
        policy_kwargs=policy_kwargs,
        verbose=0,
        tensorboard_log=log_dir,
        learning_rate=1e-4,
        buffer_size=100000,
        learning_starts=1000,
        batch_size=256,             # 优化：增大 batch_size 提高 GPU 并行度
        target_update_interval=1000,
        train_freq=4,
        optimize_memory_usage=False, # 关闭因为与 handle_timeout_termination=True 冲突
        exploration_fraction=0.1,    # 前 10% 的训练时间内 Epsilon 衰减
        exploration_initial_eps=1.0, # 初始 100% 随机探索
        exploration_final_eps=0.05,  # 最终保留 5% 的微小概率强制随机走，避免陷入局部最优的死循环
        device="cuda"
    )
    
    print("Starting Stable-Baselines3 CNN Training...")
    
    # 4. Train the model
    callback = SnakeCallback()
    try:
        model.learn(total_timesteps=10_000_000, callback=callback, log_interval=4)
    except KeyboardInterrupt:
        print("\nTraining manually interrupted.")
    finally:
        model.save("model/dqn_snake_final")
        print("Final model saved to 'model/dqn_snake_final.zip'")

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Train Snake AI with CNN (Stable-Baselines3)')
    parser.add_argument('--render', action='store_true', help='Turn on Pygame UI rendering')
    args = parser.parse_args()

    train(render_mode=args.render)