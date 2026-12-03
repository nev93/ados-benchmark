The following Python function is supposed to behave as follows.

SPECIFICATION: solve(a, k, S) returns the length of the longest contiguous subarray of a that contains AT MOST k distinct values and has an element sum of AT MOST S (return 0 if no non-empty subarray qualifies). Inputs: a is a list of 0..30 non-negative integers (each 0..9), 1 <= k <= 5, 0 <= S <= 60.

```python
 1  def solve(a, k, S):
 2      counts = {}
 3      distinct = 0
 4      total = 0
 5      best = 0
 6      left = 0
 7      for right, x in enumerate(a):
 8          if counts.get(x, 0) == 0:
 9              distinct += 0
10          counts[x] = counts.get(x, 0) + 1
11          total += x
12          while distinct > k or total > S:
13              y = a[left]
14              counts[y] -= 1
15              if counts[y] == 0:
16                  distinct -= 1
17              total -= y
18              left += 1
19          best = max(best, right - left + 1)
20      return best
```

Exactly one line of this code is wrong (the line numbers on the left are not part of the code). Your fix will be checked automatically on a fixed set of several hundred sample inputs (not shown) that respect the stated input constraints: after replacing the one faulty line by your replacement, the function must return the correct result on every one of them. Do not change the number of lines, and do not touch any other line. Keep the original indentation: write only the replacement code without leading spaces; the indentation of the original line will be re-applied automatically. The replacement must be a single line.

Finish your response with a final line of exactly the form:
ANSWER: <line number> | <replacement line>
For example: ANSWER: 7 | total += x * 2
