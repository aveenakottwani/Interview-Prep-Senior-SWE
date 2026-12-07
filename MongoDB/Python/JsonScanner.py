"""
Problem: Find a Value by Key in Nested JSON
Given a JSON object root and a query key query_key, recursively search the entire JSON structure and return the value associated with that key.

A JSON value can be:

A primitive: string, number, boolean, or null
A JSON object
A list, whose elements may also be primitives, JSON objects, or nested lists
The input guarantees that query_key appears exactly once in the entire structure. If the returned value is an object or a list, preserve its complete nested structure.

Input Format
Line 1: A valid JSON object, root.
Line 2: The key to search for, query_key.
Output Format
Print the found value as valid JSON.

Example 1
Input:

{"id":101,"company_name":"TechNova Solutions","company_details":{"location":{"street":"500 Innovation Way","city":"San Francisco","state":"CA","zipcode":"94105"},"departments":{"engineering":{"team_count":5,"lead_developer":"Alex Rivera"},"marketing":{"team_count":3,"lead_strategist":"Sarah Chen"}}},"active":true}
departments
Output:

{"engineering":{"team_count":5,"lead_developer":"Alex Rivera"},"marketing":{"team_count":3,"lead_strategist":"Sarah Chen"}}
Example 2
Input:

{"id":101,"company_details":{"departments":{"marketing":{"lead_strategist":"Sarah Chen"}}}}
lead_strategist
Output:

"Sarah Chen"
Constraints
Let N be the total number of object fields and list elements in the JSON structure.
1 <= N <= 10^5.
All object keys are strings.



"""

import json
import sys


def find_by_key(root, query_key):
    stack = [root]

    while stack:
        current = stack.pop()

        if isinstance(current, dict):
            if query_key in current:
                return current[query_key]
            stack.extend(current.values())
        elif isinstance(current, list):
            stack.extend(current)

    # Unreachable under the problem guarantee.
    raise KeyError(f"Key not found: {query_key}")


def main():
    root = json.loads(sys.stdin.readline())
    query_key = sys.stdin.readline().rstrip("\n")
    answer = find_by_key(root, query_key)
    print(json.dumps(answer, ensure_ascii=False, separators=(",", ":")))


if __name__ == "__main__":
    main()