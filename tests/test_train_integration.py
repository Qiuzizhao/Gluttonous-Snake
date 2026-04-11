from pathlib import Path

from train import train


def test_train_smoke(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    train(total_timesteps=64, n_envs_override=2, device_override="cpu")
    assert Path("model/ppo_snake_final.zip").exists()
