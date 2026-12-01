from concurrent.futures import Future

import pygame

import main
from game_ui import CANVAS_SIZE


class StubPolicy:
    def predict(self, observation, *, action_masks, deterministic):
        return next(action for action, allowed in enumerate(action_masks) if allowed), None


def click_control(game, action):
    x, y = game.interface.controls_for(game.mode)[action].center
    viewport = game.interface._viewport(game.window)
    position = (
        viewport.left + x * viewport.width // CANVAS_SIZE[0],
        viewport.top + y * viewport.height // CANVAS_SIZE[1],
    )
    pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=position))
    game._check_events()


def test_mode_switch_keeps_one_window_and_controls_ai(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    loaded = Future()
    monkeypatch.setattr(main, "load_ai_in_background", lambda _directory: loaded)
    monkeypatch.setattr("torch.set_num_threads", lambda _threads: None)

    game = main.GluttonousSnake()
    original_window = game.window
    try:
        click_control(game, "primary")
        assert game.mode == "manual" and game.phase == "playing"
        click_control(game, "primary")
        assert game.phase == "paused"
        click_control(game, "speed_0")
        assert game.speed == 0.5
        click_control(game, "restart")
        assert game.phase == "playing"

        click_control(game, "cycle")
        assert game.mode == "ai" and game.strategy == "cycle" and game.phase == "ready"
        click_control(game, "primary")
        assert game.phase == "playing" and game._ai_load is None
        assert game._ai_env.score_strategy == "cycle"
        game._tick(game._next_move_at)
        assert game._ai_env.frame_iteration == 1

        click_control(game, "ppo")
        assert game.strategy == "ppo" and game.phase == "ready"
        click_control(game, "primary")
        assert game.phase == "loading"
        click_control(game, "manual")
        assert game.mode == "manual" and game.phase == "ready"

        loaded.set_result(StubPolicy())
        click_control(game, "ppo_shortcut")
        click_control(game, "primary")
        game._tick(pygame.time.get_ticks())
        assert game.phase == "playing"
        assert game._ai_env.score_strategy == "ppo_shortcut"
        assert game.window is original_window
        assert pygame.display.get_surface() is original_window

        game._tick(game._next_move_at)
        assert game._ai_env.frame_iteration == 1
        click_control(game, "primary")
        game._tick(game._next_move_at + 500)
        assert game.phase == "paused" and game._ai_env.frame_iteration == 1
        game._update_screen()
        click_control(game, "restart")
        assert game.phase == "playing" and game._ai_env.frame_iteration == 0

        click_control(game, "auto_replay")
        assert not game.auto_replay
        game.phase = "finished"
        game._restart_at = 10
        game._tick(11)
        assert game.phase == "finished"
        click_control(game, "auto_replay")
        game._tick(11)
        assert game.phase == "playing"

        pygame.event.post(pygame.event.Event(pygame.WINDOWCLOSE))
        game._check_events()
        assert not game._running
    finally:
        pygame.quit()


def test_controls_map_into_a_scaled_window(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    game = main.GluttonousSnake()
    try:
        resized = pygame.Surface((540, 430))
        viewport = game.interface._viewport(resized)
        x, y = game.interface.controls["ai"].center
        scaled_position = (
            viewport.left + x * viewport.width // CANVAS_SIZE[0],
            viewport.top + y * viewport.height // CANVAS_SIZE[1],
        )
        assert game.interface.action_at(scaled_position, resized, "manual") == "ai"
        assert game.interface.action_at((5, 5), resized, "manual") is None
    finally:
        pygame.quit()


def test_auto_speed_controls_do_not_change_manual_speed(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    game = main.GluttonousSnake()
    try:
        click_control(game, "speed_0")
        assert game.speed == 0.5
        assert "speed_3" not in game.interface.controls_for("manual")
        assert "speed_4" not in game.interface.controls_for("manual")

        click_control(game, "ai")
        click_control(game, "speed_3")
        assert game.speed == 4
        click_control(game, "speed_4")
        assert game.speed == 8

        click_control(game, "manual")
        assert game.speed == 0.5
        click_control(game, "ai")
        assert game.speed == 8
        game._update_screen()
    finally:
        pygame.quit()


def test_eight_times_speed_advances_multiple_steps_per_frame(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    game = main.GluttonousSnake(mode="ai")
    try:
        click_control(game, "speed_4")
        game.phase = "playing"
        game._next_move_at = game._move_interval()
        moves = []
        monkeypatch.setattr(game, "_advance_ai", moves.append)

        for now in range(0, 1009, 16):
            game._tick(now)

        assert len(moves) == 120
        assert len(set(moves)) < len(moves)

        game._tick(5000)
        assert len(moves) - 120 == game.MAX_AUTO_STEPS_PER_FRAME
        assert game._next_move_at > 5000

        def finish_game(now):
            moves.append(now)
            game.phase = "finished"

        monkeypatch.setattr(game, "_advance_ai", finish_game)
        before = len(moves)
        game._tick(5100)
        assert game.phase == "finished"
        assert len(moves) == before + 1
    finally:
        pygame.quit()
