import os
import torch
from snake_env_ai import SnakeAIEnv
from agent import Agent
from model import LinearQNet, device
import pygame

def play():
    # 1. 初始化环境（强制开启 UI 渲染）
    env = SnakeAIEnv(render_mode=True)
    
    # 2. 降低游戏帧率，让人眼能看清 AI 的操作
    env.settings.fps = 10 
    
    # 3. 初始化代理并加载最佳模型权重
    agent = Agent()
    model_folder = './model'
    
    best_model_path = None
    if os.path.exists(model_folder):
        models = [f for f in os.listdir(model_folder) if f.startswith('model_game') and f.endswith('.pth')]
        if models:
            # 根据文件名中的 score 提取最高分的模型
            # 文件名格式如: model_game100_score15.pth
            def get_score(filename):
                try:
                    return int(filename.split('_score')[1].split('.pth')[0])
                except:
                    return -1
                    
            best_model_file = max(models, key=get_score)
            best_model_path = os.path.join(model_folder, best_model_file)

    if best_model_path and os.path.exists(best_model_path):
        print(f"Loading best model from {best_model_path}...")
        # 加载权重到模型中，并设置为评估模式
        agent.model.load_state_dict(torch.load(best_model_path, map_location=device))
        agent.model.eval()
    else:
        print("No saved model found! The AI will play randomly.")

    # 4. 强制关闭探索策略（epsilon = 0），让 AI 完全依赖学到的模型预测
    agent.epsilon = 0
    
    print("AI is now playing...")
    
    while True:
        # 获取当前状态
        state = agent.get_state(env)
        
        # 将状态转为 tensor 并获取模型的动作预测
        state_tensor = torch.tensor(state, dtype=torch.float).to(device)
        prediction = agent.model(state_tensor)
        
        # 选择预测值最大的动作
        move = torch.argmax(prediction).item()
        final_move = [0, 0, 0]
        final_move[move] = 1

        # 执行动作
        _, _, done, score = env.step(final_move)
        
        # 控制显示速度
        env.clock.tick(env.settings.fps)

        if done:
            print(f"Game Over! Final Score: {score}")
            # 等待 2 秒后重新开始下一局
            pygame.time.wait(2000)
            env.reset()

if __name__ == '__main__':
    play()