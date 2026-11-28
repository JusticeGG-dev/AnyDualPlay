# SPDX-License-Identifier: Apache-2.0
import unittest
from concurrent.futures import ThreadPoolExecutor
from core.session_budget import Budget, SessionBudgets, AdmissionError

class SessionBudgetTests(unittest.TestCase):
    def setUp(self):
        self.manager = SessionBudgets(Budget(4, 1024, 2))

    def test_two_independent_reservations_and_release(self):
        self.manager.reserve("a", Budget(2, 512, 1))
        self.manager.reserve("b", Budget(2, 512, 1))
        self.assertTrue(self.manager.release("a"))
        self.assertEqual(dict(self.manager.snapshot()), {"b": Budget(2, 512, 1)})
        self.manager.reserve("c", Budget(2, 512, 1))

    def test_each_resource_limit_rejects_without_mutation(self):
        for budget in (Budget(5, 1, 0), Budget(1, 1025, 0), Budget(1, 1, 3)):
            with self.subTest(budget=budget):
                with self.assertRaises(AdmissionError):
                    self.manager.reserve("a", budget)
                self.assertEqual(dict(self.manager.snapshot()), {})

    def test_duplicate_does_not_replace_budget(self):
        self.manager.reserve("a", Budget(1, 1, 0))
        with self.assertRaises(AdmissionError):
            self.manager.reserve("a", Budget(2, 2, 0))
        self.assertEqual(self.manager.snapshot()["a"], Budget(1, 1, 0))

    def test_release_is_idempotent(self):
        self.assertFalse(self.manager.release("missing"))
        self.manager.reserve("a", Budget(1, 1, 0))
        self.assertTrue(self.manager.release("a"))
        self.assertFalse(self.manager.release("a"))

    def test_snapshot_is_immutable_and_detached(self):
        self.manager.reserve("a", Budget(1, 1, 0))
        snapshot = self.manager.snapshot()
        with self.assertRaises(TypeError):
            snapshot["b"] = Budget(1, 1, 0)
        self.manager.release("a")
        self.assertIn("a", snapshot)

    def test_invalid_budget_values(self):
        for value in (-1, 1.5, True, "1", None):
            for index in range(3):
                values = [1, 1, 1]
                values[index] = value
                with self.subTest(value=value, index=index):
                    with self.assertRaises(ValueError):
                        Budget(*values)

    def test_invalid_identity(self):
        for value in ("", " ", None, 3, "a" * 129):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    self.manager.reserve(value, Budget(1, 1, 0))

    def test_sessions_need_cpu_and_memory(self):
        for budget in (Budget(0, 1, 0), Budget(1, 0, 0)):
            with self.assertRaises(ValueError):
                self.manager.reserve("a", budget)

    def test_invalid_types(self):
        with self.assertRaises(TypeError):
            SessionBudgets(None)
        with self.assertRaises(TypeError):
            self.manager.reserve("a", None)

    def test_concurrent_admission_never_overcommits(self):
        def attempt(i):
            try:
                self.manager.reserve(str(i), Budget(1, 1, 0))
                return True
            except AdmissionError:
                return False
        with ThreadPoolExecutor(max_workers=16) as pool:
            admitted = list(pool.map(attempt, range(100)))
        self.assertEqual(sum(admitted), 4)
        self.assertEqual(len(self.manager.snapshot()), 4)

    def test_same_identity_race_admits_once(self):
        def attempt(_):
            try:
                self.manager.reserve("same", Budget(1, 1, 0))
                return True
            except AdmissionError:
                return False
        with ThreadPoolExecutor(max_workers=8) as pool:
            self.assertEqual(sum(pool.map(attempt, range(50))), 1)

if __name__ == "__main__":
    unittest.main()
