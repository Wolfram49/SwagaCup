import unittest
from scheduler import select_agent, record_outcome


class SchedulerTests(unittest.TestCase):
    def setUp(self):
        self.state = {}
        self.models = {"OpenCode": "free-a", "Codex": "codex-a"}

    def choose(self, names=("Codex", "OpenCode"), task="killfeed", role="develop"):
        return select_agent(names, self.state.get("routing", {}), task, role, self.models)[0]

    def add(self, name, outcome, seconds=900, task="killfeed", role="develop"):
        record_outcome(self.state, name, task, role, self.models, seconds, outcome)

    def test_cold_start(self):
        self.assertEqual(self.choose(("OpenCode", "Codex")), "Codex")

    def test_winner_is_not_rotated(self):
        for _ in range(4):
            self.add("OpenCode", "accepted", 120)
        for _ in range(8):
            self.assertEqual(self.choose(), "OpenCode")

    def test_fast_failure_not_rewarded(self):
        for _ in range(5):
            self.add("Codex", "failed", 1)
        self.assertEqual(self.choose(), "OpenCode")

    def test_faster_equal_quality_wins(self):
        for _ in range(3):
            self.add("Codex", "accepted", 1800)
            self.add("OpenCode", "accepted", 300)
        self.assertEqual(self.choose(), "OpenCode")

    def test_cooldown_exclusion_respected(self):
        self.add("Codex", "accepted", 120)
        self.assertEqual(self.choose(("OpenCode",)), "OpenCode")

    def test_role_and_model_separation(self):
        for _ in range(4):
            self.add("OpenCode", "reviewed", 120, role="review")
        self.assertEqual(self.choose(), "Codex")
        self.assertEqual(self.choose(role="review"), "OpenCode")
        self.models["OpenCode"] = "free-b"
        self.assertEqual(self.choose(role="review"), "Codex")

    def test_bounded_history(self):
        for _ in range(80):
            self.add("Codex", "failed")
        self.assertEqual(len(self.state["routing"]["Codex|codex-a"]), 40)


if __name__ == "__main__":
    unittest.main()
