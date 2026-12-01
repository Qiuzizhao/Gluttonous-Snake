import json
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory

from filelock import FileLock


class GameStats:
    """跟踪当前得分与本地排行榜。"""

    def __init__(self, gs_game):
        self.settings = gs_game.settings
        self.reset_stats()
        self.game_active = False

        self.scores_file = "high_scores.json"
        self.refresh_high_scores()

    def refresh_high_scores(self):
        self.high_scores = self.load_high_scores()
        self.high_score = self.high_scores[0]["score"] if self.high_scores else 0

    def load_high_scores(self):
        path = Path(self.scores_file)
        if not path.is_file():
            return []
        try:
            with FileLock(f"{path}.lock"):
                return self._read_scores(path)
        except OSError:
            # A read-only directory can still show an existing leaderboard.
            try:
                return self._read_scores(path)
            except OSError:
                return []

    @staticmethod
    def _read_scores(path):
        try:
            with path.open(encoding="utf-8") as file:
                records = json.load(file)
        except (FileNotFoundError, UnicodeError, json.JSONDecodeError):
            return []

        if not isinstance(records, list):
            return []
        scores = []
        for record in records:
            if isinstance(record, dict) and type(record.get("score")) is int:
                if not isinstance(record.get("time", ""), str):
                    record["time"] = ""
                scores.append(record)
        scores.sort(key=lambda record: record["score"], reverse=True)
        return scores[:5]

    def save_score(self, mode="HUMAN", *, strategy=None):
        path = Path(self.scores_file)
        entry = {
            "score": self.score,
            "time": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "mode": mode,
        }
        if mode == "AI" and strategy is not None:
            entry["strategy"] = strategy

        with FileLock(f"{path}.lock"):
            scores = self._read_scores(path)
            scores.append(entry)
            scores.sort(key=lambda record: record["score"], reverse=True)
            scores = scores[:5]
            with TemporaryDirectory(dir=path.parent, prefix=".high-scores-") as folder:
                pending_scores = Path(folder) / path.name
                pending_scores.write_text(
                    json.dumps(scores, ensure_ascii=False, indent=4),
                    encoding="utf-8",
                )
                pending_scores.replace(path)

        self.high_scores = scores
        self.high_score = scores[0]["score"]

    def reset_stats(self):
        self.score = 0
