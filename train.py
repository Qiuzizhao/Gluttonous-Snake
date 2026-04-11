import os
import time
import argparse
import gymnasium as gym
import torch as th
import torch.backends.cudnn as cudnn

# 底层性能优化：开启 cuDNN 基准测试和 TensorFloat-32 (TF32) 支持
cudnn.benchmark = True
th.set_float32_matmul_precision('high')

from stable_baselines3.common.callbacks import BaseCallback, CheckpointCallback
from stable_baselines3.common.monitor import Monitor
from stable_baselines3.common.vec_env import SubprocVecEnv
from sb3_contrib import MaskablePPO
from sb3_contrib.common.maskable.utils import get_action_masks

from snake_env_ai import SnakeAIEnv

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
                    
            # 预测动作（带动作掩码）
            action_masks = get_action_masks(render_env)
            action, _ = self.model.predict(obs, action_masks=action_masks, deterministic=True)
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

def linear_schedule(initial_value: float, final_value: float):
    """
    线性衰减调度器。
    """
    def func(progress_remaining: float) -> float:
        return progress_remaining * (initial_value - final_value) + final_value
    return func

def train(render_mode=False):
    log_dir = "runs/snake_ai_training"
    os.makedirs(log_dir, exist_ok=True)
    os.makedirs("model", exist_ok=True)

    # 1. Create and wrap the environment
    # 性能优化：使用 SubprocVecEnv 并发运行多个环境 (文档推荐)
    # 虽然文档推荐 32 个，但在个人电脑上过多的进程会导致频繁的 CPU 上下文切换，反而降低效率。
    # 调整为适中的 16 个进程并行（或根据你的 CPU 核心数进一步调整）。
    n_envs = 16 if not render_mode else 1
    
    def make_env():
        def _init():
            env = SnakeAIEnv(render_mode="human" if render_mode else None)
            return Monitor(env)
        return _init
        
    # start_method='spawn' 可以避免 Windows 上多进程可能遇到的一些资源竞争问题
    env = SubprocVecEnv([make_env() for _ in range(n_envs)], start_method='spawn')

    # 2. Initialize MaskablePPO model
    # 使用 sb3-contrib 的 MaskablePPO，带动作掩码机制
    # 采用 CnnPolicy，自动处理 84x84x3 RGB 图像
    model = MaskablePPO(
        "CnnPolicy", 
        env, 
        verbose=0,
        tensorboard_log=log_dir,
        learning_rate=linear_schedule(2.5e-4, 2.5e-6), # 线性衰减学习率
        clip_range=linear_schedule(0.150, 0.025),      # 线性衰减截断范围
        gamma=0.94,                                    # 降低远期折扣
        n_steps=2048,                                  # 每步收集数据量
        batch_size=512,                                # 大 Batch Size
        device="cuda"
    )
    
    print("Starting sb3-contrib MaskablePPO CNN Training...")
    
    # 3. Train the model
    # 结合自定义 Callback 和 CheckpointCallback
    custom_callback = SnakeCallback(render_freq=1000)
    checkpoint_callback = CheckpointCallback(
        save_freq=max(10000 // n_envs, 1),
        save_path='./model/',
        name_prefix='ppo_snake'
    )
    
    try:
        model.learn(
            total_timesteps=100_000_000, 
            callback=[custom_callback, checkpoint_callback], 
            log_interval=1
        )
    except KeyboardInterrupt:
        print("\nTraining manually interrupted.")
    finally:
        model.save("model/ppo_snake_final")
        print("Final model saved to 'model/ppo_snake_final.zip'")

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Train Snake AI with CNN (Stable-Baselines3)')
    parser.add_argument('--render', action='store_true', help='Turn on Pygame UI rendering')
    args = parser.parse_args()

    train(render_mode=args.render)