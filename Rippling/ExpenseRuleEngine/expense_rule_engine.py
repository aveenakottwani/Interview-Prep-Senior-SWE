"""
Rippling: AI-assisted coding round. Expense Rule Engine.

Implement an expense rule checker that can support adding rules through an API in the future.

ExpenseRuleEngine:
  add_rule(rule):     register a rule without changing the core checking code.
  evaluate(expense):  return the IDs of all violated rules, in registration order.

A rule describes a violation condition (true = violation):
  id (unique), field (expense field to inspect),
  operator: eq, ne, gt, ge, lt, le, in, not_in
  value: comparison target; a list for in / not_in.
  e.g. {"id":"high_amount","field":"amount","operator":"gt","value":100}

Input (stdin JSON):  {"rules":[...], "expenses":[{"id":"e1", ...}, ...]}
Output (stdout JSON): [{"id":expenseID,"violations":[ruleIDs]}, ...]

Limits: 0+ rules/expenses; <= 1,000 rules, <= 10,000 expenses, product <= 1,000,000.
Valid operators and unique IDs. Values are str/int/bool, types compatible, bools and ints
not mixed. Ordering operators only on ints. A missing field never triggers a rule,
including ne and not_in. Membership lists hold <= 100 scalars.
Only config-based rules with supported operators; no user code, no HTTP service.

Example:
  rules: high_amount (amount gt 100), blocked_category (category in ["alcohol"])
  expenses: e1 {amount 150, category meal}, e2 {amount 80, category alcohol}
  -> [{"id":"e1","violations":["high_amount"]},{"id":"e2","violations":["blocked_category"]}]
"""
import json
import operator
import sys

# Operator name -> predicate(field_value, target). New operators are data, not code changes.
OPERATORS = {
    "eq": operator.eq,
    "ne": operator.ne,
    "gt": operator.gt,
    "ge": operator.ge,
    "lt": operator.lt,
    "le": operator.le,
    "in": lambda v, target: v in target,
    "not_in": lambda v, target: v not in target,
}


class Rule:
    def __init__(self, rule_id, field, op, value):
        self.id = rule_id
        self.field = field
        self.check = OPERATORS[op]
        # Membership lists -> set for O(1) lookup (values are hashable scalars).
        self.value = frozenset(value) if op in ("in", "not_in") else value

    def violated(self, expense):
        if self.field not in expense:  # missing field never triggers, even ne / not_in
            return False
        return self.check(expense[self.field], self.value)


class ExpenseRuleEngine:
    def __init__(self):
        self.rules = []  # registration order

    def add_rule(self, rule):
        self.rules.append(Rule(rule["id"], rule["field"], rule["operator"], rule["value"]))

    def evaluate(self, expense):
        return [r.id for r in self.rules if r.violated(expense)]


class PlainExpenseRuleEngine:
    """Same behavior as ExpenseRuleEngine, without the operator module: comparisons are lambdas."""

    CHECKS = {
        "eq": lambda v, t: v == t,
        "ne": lambda v, t: v != t,
        "gt": lambda v, t: v > t,
        "ge": lambda v, t: v >= t,
        "lt": lambda v, t: v < t,
        "le": lambda v, t: v <= t,
        "in": lambda v, t: v in t,
        "not_in": lambda v, t: v not in t,
    }

    def __init__(self):
        self.rules = []  # (id, field, check, value) in registration order

    def add_rule(self, rule):
        op, value = rule["operator"], rule["value"]
        if op in ("in", "not_in"):
            value = frozenset(value)
        self.rules.append((rule["id"], rule["field"], self.CHECKS[op], value))

    def evaluate(self, expense):
        return [rid for rid, field, check, value in self.rules
                if field in expense and check(expense[field], value)]


def run(data):
    engine = ExpenseRuleEngine()
    for rule in data.get("rules", []):
        engine.add_rule(rule)
    return [{"id": e["id"], "violations": engine.evaluate(e)} for e in data.get("expenses", [])]


def main():
    print(json.dumps(run(json.load(sys.stdin)), separators=(",", ":")))


if __name__ == "__main__":
    main()
