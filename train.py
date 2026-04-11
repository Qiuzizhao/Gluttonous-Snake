import os
import torch
import argparse
import time
from torch.utils.tensorboard import SummaryWriter

from snake_env_ai import SnakeAIEnv
from agent import Agent
from model import device

def train(render_mode=False):
    # 实例化日志记录器 TensorBoard
    log_dir = "runs/snake_ai_training"
    if not os.path.exists("runs"):
        os.makedirs("runs")
    writer = SummaryWriter(log_dir=log_dir)

    print(f"Starting training on device: {device}")
    if device.type == 'cuda':
        print(f"CUDA is available! GPU Name: {torch.cuda.get_device_name(0)}")

    record = 0
    agent = Agent()
    env = SnakeAIEnv(render_mode=render_mode)
    
    total_score = 0
    total_loss = 0
    step_count = 0
    
    start_time = time.time()
    game_start_time = time.time()

    while True:
        # 1. 获取旧状态
        state_old = agent.get_state(env)

        # 2. 根据状态获取动作
        final_move = agent.get_action(state_old)

        # 3. 执行动作，获取新状态与奖励
        _, reward, done, score = env.step(final_move)
        state_new = agent.get_state(env)

        # 4. 训练短期记忆
        loss = agent.train_short_memory(state_old, final_move, reward, state_new, done)
        total_loss += loss
        step_count += 1

        # 5. 存入经验回放池
        agent.remember(state_old, final_move, reward, state_new, done)

        if done:
            # 重置环境，开始新一轮
            env.reset()
            agent.n_games += 1
            
            # 训练长期记忆
            agent.train_long_memory()

            if score > record:
                record = score
                # 模型命名包含当前轮数与分数，例如: model_game100_score15.pth
                model_filename = f"model_game{agent.n_games}_score{score}.pth"
                agent.model.save(file_name=model_filename)

            current_time = time.time()
            total_time_elapsed = current_time - start_time
            game_time_elapsed = current_time - game_start_time
            
            # 格式化时间输出
            total_m, total_s = divmod(int(total_time_elapsed), 60)
            total_h, total_m = divmod(total_m, 60)
            
            print(f"Game {agent.n_games} | Score: {score} | Record: {record} | "
                  f"Game Time: {game_time_elapsed:.2f}s | "
                  f"Total Time: {total_h:02d}h {total_m:02d}m {total_s:02d}s")
                  
            # 重置本局开始时间
            game_start_time = time.time()

            # --- TensorBoard 写入 ---
            avg_score = total_score / agent.n_games
            total_score += score
            avg_loss = total_loss / step_count

            # 写入标量数据，以便在 Dashboard 中绘制折线图
            writer.add_scalar('Training/Score', score, agent.n_games)
            writer.add_scalar('Training/Average_Score', avg_score, agent.n_games)
            writer.add_scalar('Training/Record', record, agent.n_games)
            writer.add_scalar('Training/Loss', avg_loss, agent.n_games)
            
            # 写入完毕后重置 loss 计算器
            total_loss = 0
            step_count = 0

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Train Snake AI')
    parser.add_argument('--render', action='store_true', help='Turn on Pygame UI rendering')
    args = parser.parse_args()

    train(render_mode=args.render)
