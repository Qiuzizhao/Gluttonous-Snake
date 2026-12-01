from main import GluttonousSnake


def play():
    GluttonousSnake(mode="ai", strategy="ppo").run_game(auto_start=True)


if __name__ == "__main__":
    play()
