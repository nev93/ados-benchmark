The following Python function is supposed to behave as follows.

SPECIFICATION: solve(a, K) returns the number of NON-EMPTY contiguous subarrays of the integer list a whose elements sum to exactly K. Inputs: a has length 0..30 with integer elements (possibly negative or zero); K is an integer.

```python
 1  def solve(a, K):
 2      seen = {1: 1}
 3      prefix = 0
 4      count = 0
 5      for x in a:
 6          prefix += x
 7          count += seen.get(prefix - K, 0)
 8          seen[prefix] = seen.get(prefix, 0) + 1
 9      return count
```

Exactly one line of this code is wrong (the line numbers on the left are not part of the code). Your fix will be checked automatically on a fixed set of several hundred sample inputs (not shown) that respect the stated input constraints: after replacing the one faulty line by your replacement, the function must return the correct result on every one of them. Do not change the number of lines, and do not touch any other line. Keep the original indentation: write only the replacement code without leading spaces; the indentation of the original line will be re-applied automatically. The replacement must be a single line.

Finish your response with a final line of exactly the form:
ANSWER: <line number> | <replacement line>
For example: ANSWER: 7 | total += x * 2
