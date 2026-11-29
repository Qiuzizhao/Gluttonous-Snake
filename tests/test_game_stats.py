import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier
from types import SimpleNamespace

from game_stats import GameStats


def test_overlapping_score_saves_preserve_both_sessions(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    game = SimpleNamespace(settings=None)
    manual = GameStats(game)
    ai = GameStats(game)
    manual.score, ai.score = 80, 60
    barrier = Barrier(2)

    def save(stats, mode):
        barrier.wait(timeout=5)
        stats.save_score(mode)

    with ThreadPoolExecutor(max_workers=2) as executor:
        manual_result = executor.submit(save, manual, "HUMAN")
        ai_result = executor.submit(save, ai, "AI")
        manual_result.result()
        ai_result.result()

    records = GameStats(game).high_scores
    assert [(record["score"], record["mode"]) for record in records] == [
        (80, "HUMAN"), (60, "AI"),
    ]


def test_leaderboard_recovers_valid_records_from_malformed_data(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    game = SimpleNamespace(settings=None)
    leaderboard = Path("high_scores.json")
    leaderboard.write_text('{"score": 80}', encoding="utf-8")
    assert GameStats(game).high_scores == []

    leaderboard.write_text(json.dumps([
        {"score": 10, "time": "legacy"},
        None,
        {"time": "missing score"},
        {"score": "invalid"},
        {"score": 14, "time": None},
    ]), encoding="utf-8")

    stats = GameStats(game)
    assert stats.high_score == 14
    assert stats.high_scores == [{"score": 14, "time": ""}, {"score": 10, "time": "legacy"}]
    stats.score = 12
    stats.save_score()
    assert [record["score"] for record in GameStats(game).high_scores] == [14, 12, 10]
