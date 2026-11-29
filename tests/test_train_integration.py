from pathlib import Path
from unittest.mock import Mock
from zipfile import is_zipfile

import pytest

import train as training


def test_train_smoke(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    training.train(total_timesteps=64, n_envs_override=2, device_override="cpu")
    assert is_zipfile(Path("model/ppo_snake_final.zip"))


@pytest.mark.parametrize("failure_stage", ["learn", "save"])
def test_training_failure_preserves_previous_model(tmp_path, monkeypatch, failure_stage):
    monkeypatch.chdir(tmp_path)
    final_model = Path("model/ppo_snake_final.zip")
    final_model.parent.mkdir()
    final_model.write_bytes(b"previous model")

    env = Mock()
    model = Mock()
    monkeypatch.setattr(training, "SubprocVecEnv", lambda *args, **kwargs: env)
    monkeypatch.setattr(training, "VecMonitor", lambda wrapped: wrapped)
    monkeypatch.setattr(training, "VecTransposeImage", lambda wrapped: wrapped)
    monkeypatch.setattr(training, "MaskablePPO", lambda *args, **kwargs: model)

    if failure_stage == "learn":
        model.learn.side_effect = RuntimeError("training failed")
    else:
        def partial_save(path):
            path.write_bytes(b"partial model")
            raise RuntimeError("training failed")

        model.save.side_effect = partial_save

    with pytest.raises(RuntimeError, match="training failed"):
        training.train(total_timesteps=64, n_envs_override=1, device_override="cpu")

    env.close.assert_called_once()
    assert final_model.read_bytes() == b"previous model"
    assert list(final_model.parent.iterdir()) == [final_model]
    if failure_stage == "learn":
        model.save.assert_not_called()
