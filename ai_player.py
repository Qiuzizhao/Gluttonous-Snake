import os
from concurrent.futures import Future
from threading import Thread


def load_ai_in_background(model_dir):
    result = Future()

    def load():
        try:
            result.set_result(_load_ai(model_dir))
        except Exception as error:
            result.set_exception(error)

    Thread(target=load, name="snake-ai-loader", daemon=True).start()
    return result


def _load_ai(model_dir):
    models = [path for path in model_dir.glob("*.zip") if path.is_file()]
    preferred = [path for path in models if path.name.startswith("ppo_snake")]
    candidates = preferred or models
    if not candidates:
        raise FileNotFoundError(f"未找到模型文件：{model_dir}")

    # A single inference thread is sufficient at the game's movement rate.
    os.environ.setdefault("OMP_NUM_THREADS", "1")
    import torch
    from sb3_contrib import MaskablePPO

    torch.set_num_threads(1)
    model_path = max(candidates, key=lambda path: path.stat().st_mtime)
    return MaskablePPO.load(model_path, device="cpu")
