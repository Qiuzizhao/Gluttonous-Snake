import os
import pygame
from stable_baselines3 import DQN
from snake_env_ai import SnakeAIEnv
from train import SnakeCNN # Need to import the custom CNN extractor to load the model correctly

def play():
    # 1. Initialize environment with UI rendering
    env = SnakeAIEnv(render_mode="human")
    
    # 2. Lower FPS to see AI actions clearly
    env.settings.fps = 10 
    
    model_folder = './model'
    best_model_path = None
    
    if os.path.exists(model_folder):
        models = [f for f in os.listdir(model_folder) if f.startswith('model_game') and f.endswith('.zip')]
        if models:
            # Extract score from filename, e.g., model_game100_score15.zip
            def get_score(filename):
                try:
                    return int(filename.split('_score')[1].split('.zip')[0])
                except:
                    return -1
                    
            best_model_file = max(models, key=get_score)
            best_model_path = os.path.join(model_folder, best_model_file)

    if best_model_path and os.path.exists(best_model_path):
        print(f"Loading best model from {best_model_path}...")
        # Load the SB3 model
        model = DQN.load(best_model_path, env=env)
    else:
        print("No saved model found! The AI will play randomly.")
        model = None

    print("AI is now playing...")
    
    obs, info = env.reset()
    
    while True:
        if model is not None:
            # deterministic=True ensures it exploits the learned policy completely
            action, _states = model.predict(obs, deterministic=True)
            # SB3 returns numpy array or scalar. Ensure it's int
            action = int(action)
        else:
            action = env.action_space.sample()

        # Step the environment
        obs, reward, terminated, truncated, info = env.step(action)
        done = terminated or truncated
        
        # Control display speed
        env.clock.tick(env.settings.fps)

        if done:
            score = info.get('score', 0)
            print(f"Game Over! Final Score: {score}")
            pygame.time.wait(2000)
            obs, info = env.reset()

if __name__ == '__main__':
    play()
