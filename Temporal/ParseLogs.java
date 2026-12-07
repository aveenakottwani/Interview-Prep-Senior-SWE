/*
https://www.1point3acres.com/interview/thread/1164802
parse logs into the required format.

The logs contain:
timestamp, errorCode, link, API

The task is to convert to:
errorCode, API, link, count of errorCode

In the link field, digits need to be converted into '#'.



Problem: Parse logs and aggregate by error code (with URL normalization)
You are given a list of logs. Each log line contains 4 fields:

timestamp
errorCode
link
API
Convert the logs into aggregated output grouped by:

errorCode
API
link (normalized by replacing every digit 0-9 with #)
count (number of logs in the group)
Normalization rule
Replace each digit character in link with #.
Example: /user/123/profile -> /user/###/profile
Example: /order/9/item/20 -> /order/#/item/##
Input format (stdin)
First line: integer n (# of log lines)
Next n lines: timestamp errorCode link API separated by spaces
timestamp is treated as an opaque string and is not used for grouping
Output format (stdout)
Print one line per group:

errorCode API normalized_link count

Output must be sorted by:

errorCode ascending
then API ascending
then normalized_link ascending
Constraints
1 <= n <= 200000
Each line length <= 2048
 */