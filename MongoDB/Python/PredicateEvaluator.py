"""
https://www.1point3acres.com/interview/problems/dfa12e17-212a-5abc-a721-68fbeb3e874f

Implement a predicate and expression-tree evaluator, similar to a SQL WHERE clause.

Given a JSON document document and a predicate expression predicate, implement:

evaluate(predicate, document) -> bool
Predicates may be nested recursively and support the following operations:

EQ(field, value): true when document[field] == value.
GT(field, value): true when document[field] > value.
AND(children...): true only when every child predicate is true.
OR(children...): true when at least one child predicate is true.
For stdin-based testing, the input contains two JSON lines:

Line 1: document, a JSON object.
Line 2: predicate, a JSON object in one of these forms:
{"op": "EQ", "field": "status", "value": "active"}
{"op": "GT", "field": "age", "value": 18}
{"op": "AND", "children": [ ... ]}
{"op": "OR", "children": [ ... ]}
Print true or false in lowercase.

Constraints:

document contains top-level fields only.
Values used by EQ may be JSON primitive values.
Both operands of GT are guaranteed to be comparable numeric values.
If a field referenced by EQ or GT is missing, that leaf predicate evaluates to false.
The expression tree contains at most 10^5 nodes. The input depth is safe for Python recursion, or you may handle recursion depth yourself.
Example:

Input:
{"age": 25, "status": "active", "country": "US"}
{"op":"AND","children":[{"op":"GT","field":"age","value":18},{"op":"OR","children":[{"op":"EQ","field":"status","value":"active"},{"op":"EQ","field":"country","value":"CA"}]}]}

Output:
true
"""

import json
import sys


def evaluate(predicate: dict, document: dict) -> bool:
    op = predicate["op"]

    if op == "EQ": # only has key "field"
        field = predicate["field"]
        return field in document and document[field] == predicate["value"]

    if op == "GT":
        field = predicate["field"] # only has key "field"
        return field in document and document[field] > predicate["value"]

    if op == "AND":
        return all(evaluate(child, document) for child in predicate["children"])

    if op == "OR":
        return any(evaluate(child, document) for child in predicate["children"])

    raise ValueError(f"Unsupported operator: {op}")


def main() -> None:
    document = json.loads(sys.stdin.readline())
    predicate = json.loads(sys.stdin.readline())
    print(str(evaluate(predicate, document)).lower())


if __name__ == "__main__":
    main()

# {"age": 25, "status": "active", "country": "US"}
# {"op":"AND","children":
#       [{"op":"GT","field":"age","value":18},
#       {"op":"OR","children":[{"op":"EQ","field":"status","value":"active"},
#       {"op":"EQ","field":"country","value":"CA"}]}]}
