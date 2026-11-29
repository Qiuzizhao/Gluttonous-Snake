import os
import pygame
from sb3_contrib import MaskablePPO
from sb3_contrib.common.maskable.utils import get_action_masks
from snake_env_ai import SnakeAIEnv

def play():
    # 1. Initialize environment with UI rendering
    env = SnakeAIEnv(render_mode="human", record_scores=True)
    
    # 2. AI演示模式帧率（较原10 FPS提升50%）
    env.settings.fps = env.settings.ai_demo_fps
    
    model_folder = './model'
    best_model_path = None
    
    if os.path.exists(model_folder):
        models = [f for f in os.listdir(model_folder) if f.startswith('ppo_snake') and f.endswith('.zip')]
        if not models:
            models = [f for f in os.listdir(model_folder) if f.endswith('.zip')]
        if models:
            # We just take the latest modified model
            models.sort(key=lambda x: os.path.getmtime(os.path.join(model_folder, x)))
            best_model_path = os.path.join(model_folder, models[-1])

    if best_model_path and os.path.exists(best_model_path):
        print(f"Loading best model from {best_model_path}...")
        # Load the MaskablePPO model
        model = MaskablePPO.load(best_model_path, env=env)
    else:
        print("No saved model found! The AI will play randomly.")
        model = None

    print("AI is now playing...")
    
    obs, info = env.reset()
    
    while True:
        if model is not None:
            # MaskablePPO requires action_masks
            action_masks = get_action_masks(env)
            action, _states = model.predict(obs, action_masks=action_masks, deterministic=True)
            action = int(action)
        else:
            # random valid action
            masks = env.valid_action_mask()
            valid_actions = [i for i, valid in enumerate(masks) if valid]
            if valid_actions:
                import random
                action = random.choice(valid_actions)
            else:
                action = env.action_space.sample()

        # Step the environment
        obs, reward, terminated, truncated, info = env.step(action)
        if info.get("window_closed"):
            break
        done = terminated or truncated
        
        # Control display speed
        env.clock.tick(env.settings.fps)

        if done:
            score = info.get('score', 0)
            print(f"Game Over! Final Score: {score}")
            if not _wait_for_restart():
                break
            obs, info = env.reset()

    env.close()


def _wait_for_restart():
    deadline = pygame.time.get_ticks() + 2000
    while (remaining := deadline - pygame.time.get_ticks()) > 0:
        event = pygame.event.wait(remaining)
        if event.type in (pygame.QUIT, pygame.WINDOWCLOSE):
            return False
    return True


if __name__ == '__main__':
    play()
