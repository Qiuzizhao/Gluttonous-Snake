import argparse
import os
import time

import torch as th
import torch.backends.cudnn as cudnn
from sb3_contrib import MaskablePPO
from stable_baselines3.common.callbacks import BaseCallback, CheckpointCallback
from stable_baselines3.common.vec_env import SubprocVecEnv, VecMonitor, VecTransposeImage

from snake_env_ai import SnakeAIEnv

cudnn.benchmark = True
th.set_float32_matmul_precision("high")


def linear_schedule(initial_value: float, final_value: float):
    def func(progress_remaining: float) -> float:
        return progress_remaining * (initial_value - final_value) + final_value

    return func


def select_device() -> str:
    if th.cuda.is_available():
        return "cuda"
    if th.backends.mps.is_available():
        return "mps"
    return "cpu"


def resolve_train_config(device: str) -> dict:
    # 严格对齐 RL_Strategy.md 的 CUDA/MPS 配置
    if device == "mps":
        return {
            "n_envs": 64,
            "n_steps": 2048,
            "batch_size": 4096,
            "n_epochs": 4,
            "gamma": 0.94,
            "learning_rate": linear_schedule(5e-4, 2.5e-6),
            "clip_range": linear_schedule(0.150, 0.025),
            "total_timesteps": 100_000_000,
        }
    return {
        "n_envs": 32,
        "n_steps": 2048,
        "batch_size": 512,
        "n_epochs": 4,
        "gamma": 0.94,
        "learning_rate": linear_schedule(2.5e-4, 2.5e-6),
        "clip_range": linear_schedule(0.150, 0.025),
        "total_timesteps": 100_000_000,
    }


class TrainMetricsCallback(BaseCallback):
    def __init__(self, verbose=0):
        super().__init__(verbose)
        self.game_count = 0
        self.record = 0
        self.start_time = time.time()

    def _on_step(self) -> bool:
        dones = self.locals.get("dones")
        infos = self.locals.get("infos")
        if dones is None or infos is None:
            return True

        for i, done in enumerate(dones):
            if not done:
                continue
            self.game_count += 1
            score = infos[i].get("score", 0)
            self.record = max(self.record, score)
            self.logger.record("training/score", score)
            self.logger.record("training/record", self.record)

            elapsed = int(time.time() - self.start_time)
            h, rem = divmod(elapsed, 3600)
            m, s = divmod(rem, 60)
            print(f"Game {self.game_count} | Score: {score} | Record: {self.record} | Total: {h:02d}h {m:02d}m {s:02d}s")
        return True


def make_env(render_mode=None):
    def _init():
        return SnakeAIEnv(render_mode=render_mode)

    return _init


def train(total_timesteps=None, n_envs_override=None, device_override=None):
    os.makedirs("model", exist_ok=True)
    os.makedirs("runs/snake_ai_training", exist_ok=True)

    device = device_override or select_device()
    config = resolve_train_config(device)
    if total_timesteps is not None:
        config["total_timesteps"] = int(total_timesteps)
    if n_envs_override is not None:
        config["n_envs"] = int(n_envs_override)

    env = SubprocVecEnv([make_env() for _ in range(config["n_envs"])], start_method="spawn")
    env = VecMonitor(env)
    # 环境按文档输出 HWC，SB3 CnnPolicy 需要 CHW，这里统一转置。
    env = VecTransposeImage(env)

    model = MaskablePPO(
        policy="CnnPolicy",
        env=env,
        verbose=0,
        tensorboard_log="runs/snake_ai_training",
        learning_rate=config["learning_rate"],
        clip_range=config["clip_range"],
        gamma=config["gamma"],
        n_steps=config["n_steps"],
        batch_size=config["batch_size"],
        n_epochs=config["n_epochs"],
        device=device,
    )

    callbacks = [
        TrainMetricsCallback(),
        CheckpointCallback(
            save_freq=max(10_000 // config["n_envs"], 1),
            save_path="model",
            name_prefix="ppo_snake",
        ),
    ]

    print(f"Training start | device={device} | n_envs={config['n_envs']} | total_timesteps={config['total_timesteps']}")
    try:
        model.learn(total_timesteps=config["total_timesteps"], callback=callbacks, log_interval=1)
    finally:
        model.save("model/ppo_snake_final")
        env.close()
        print("Final model saved to model/ppo_snake_final.zip")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train Snake AI with MaskablePPO + CnnPolicy")
    parser.add_argument("--total-timesteps", type=int, default=None, help="override total timesteps")
    parser.add_argument("--n-envs", type=int, default=None, help="override number of environments")
    parser.add_argument("--device", type=str, default=None, choices=["cuda", "mps", "cpu"], help="override training device")
    args = parser.parse_args()
    train(total_timesteps=args.total_timesteps, n_envs_override=args.n_envs, device_override=args.device)
