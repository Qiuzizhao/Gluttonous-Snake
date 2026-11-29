import argparse
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from snake_env_ai import SnakeAIEnv


def run_benchmark(episodes: int, max_steps: int):
    env = SnakeAIEnv(render_mode=None)
    total_steps = 0
    start = time.perf_counter()

    for _ in range(episodes):
        obs, info = env.reset()
        for _ in range(max_steps):
            masks = env.action_masks()
            valid_actions = [i for i, v in enumerate(masks) if v]
            action = valid_actions[0] if valid_actions else 0
            obs, reward, terminated, truncated, info = env.step(action)
            total_steps += 1
            if terminated or truncated:
                break

    elapsed = time.perf_counter() - start
    env.close()
    return {
        "episodes": episodes,
        "max_steps": max_steps,
        "total_steps": total_steps,
        "elapsed_sec": elapsed,
        "steps_per_sec": total_steps / max(elapsed, 1e-9),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--episodes", type=int, default=20)
    parser.add_argument("--max-steps", type=int, default=500)
    parser.add_argument("--out", type=str, default="reports/performance_benchmark.md")
    args = parser.parse_args()

    result = run_benchmark(args.episodes, args.max_steps)
    output_path = Path(args.out)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with output_path.open("w", encoding="utf-8") as f:
        f.write("# Performance Benchmark\n\n")
        f.write("| Metric | Value |\n|---|---|\n")
        f.write(f"| Episodes | {result['episodes']} |\n")
        f.write(f"| Max steps/episode | {result['max_steps']} |\n")
        f.write(f"| Total steps | {result['total_steps']} |\n")
        f.write(f"| Elapsed seconds | {result['elapsed_sec']:.4f} |\n")
        f.write(f"| Steps per second | {result['steps_per_sec']:.2f} |\n")

    print(f"Benchmark report written to {args.out}")


if __name__ == "__main__":
    main()
