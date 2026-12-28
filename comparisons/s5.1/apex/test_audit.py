import unittest
from audit import *
from run import command


class AuditTests(unittest.TestCase):
    def test_rubrics(self):
        for key, t in TASKS.items():
            ids = t["criteria"]
            vals = dict.fromkeys(ids, 1)
            d = dict(
                grading_run_status="completed",
                verifier_results=[
                    dict(verifier_id=k, score=v, status="ok") for k, v in vals.items()
                ],
                scoring_results=dict(final_score=1),
            )
            rewards = dict(reward=1, **vals)
            self.assertEqual(score_criteria(key, d, rewards)["passed"], 1)
            rewards[ids[0]] = 0
            d["verifier_results"][0]["score"] = 0
            d["scoring_results"]["final_score"] = rewards["reward"] = 1 - 1 / len(ids)
            self.assertEqual(score_criteria(key, d, rewards)["passed"], 0)
            d["verifier_results"][0]["status"] = "error"
            self.assertRaises(ValueError, score_criteria, key, d, rewards)
            d["verifier_results"].pop(0)
            self.assertRaises(ValueError, score_criteria, key, d, rewards)

    def test_configuration(self):
        self.assertEqual(len(TASKS), 240)
        for group in ["first", "rest"]:
            cmd = command(group, 8)
            self.assertEqual(cmd[cmd.index("--n-attempts") + 1], "1")
            self.assertEqual(cmd[cmd.index("--model") + 1], "openai/S5.1")
            self.assertNotIn("openai/S5", cmd)
            self.assertNotIn("--upload", cmd)
            self.assertEqual(cmd.count("--model"), 1)


if __name__ == "__main__":
    unittest.main()
