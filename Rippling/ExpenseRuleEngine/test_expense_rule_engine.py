import json
import unittest

from Rippling.ExpenseRuleEngine.expense_rule_engine import ExpenseRuleEngine, PlainExpenseRuleEngine, run


def rule(rid, field, op, value):
    return {"id": rid, "field": field, "operator": op, "value": value}


class TestExpenseRuleEngine(unittest.TestCase):
    engine_cls = ExpenseRuleEngine

    def test_given_example(self):
        data = {"rules": [rule("high_amount", "amount", "gt", 100),
                          rule("blocked_category", "category", "in", ["alcohol"])],
                "expenses": [{"id": "e1", "amount": 150, "category": "meal"},
                             {"id": "e2", "amount": 80, "category": "alcohol"}]}
        expected = '[{"id":"e1","violations":["high_amount"]},{"id":"e2","violations":["blocked_category"]}]'
        self.assertEqual(json.dumps(run(data), separators=(",", ":")), expected)

    def test_each_operator_and_boundaries(self):
        e = {"id": "x", "amount": 100, "category": "meal", "receipt": False}
        cases = [("eq", "amount", 100, True), ("ne", "amount", 100, False),
                 ("gt", "amount", 100, False), ("ge", "amount", 100, True),
                 ("lt", "amount", 100, False), ("le", "amount", 100, True),
                 ("in", "category", ["meal", "travel"], True), ("not_in", "category", ["meal"], False),
                 ("eq", "receipt", False, True), ("ne", "category", "travel", True)]
        for op, field, value, violated in cases:
            with self.subTest(op=op, field=field):
                engine = self.engine_cls()
                engine.add_rule(rule("r", field, op, value))
                self.assertEqual(engine.evaluate(e), ["r"] if violated else [])

    def test_missing_field_never_triggers(self):
        engine = self.engine_cls()
        for op, value in [("ne", "x"), ("not_in", ["x"]), ("eq", 1), ("gt", 0)]:
            engine.add_rule(rule(op, "missing", op, value))
        self.assertEqual(engine.evaluate({"id": "e"}), [])

    def test_registration_order_preserved(self):
        engine = self.engine_cls()
        for rid in ["z", "a", "m"]:
            engine.add_rule(rule(rid, "amount", "ge", 0))
        self.assertEqual(engine.evaluate({"id": "e", "amount": 5}), ["z", "a", "m"])

    def test_empty_rules_and_expenses(self):
        self.assertEqual(run({"rules": [], "expenses": [{"id": "e"}]}), [{"id": "e", "violations": []}])
        self.assertEqual(run({"rules": [rule("r", "amount", "gt", 1)], "expenses": []}), [])


class TestPlainExpenseRuleEngine(TestExpenseRuleEngine):
    """Runs every test above against the version without the operator module."""
    engine_cls = PlainExpenseRuleEngine


if __name__ == "__main__":
    unittest.main()
