The following Python function is supposed to behave as follows.

SPECIFICATION: solve(intervals) takes a list of closed integer intervals [s, e] (s <= e; the list may be empty, unsorted, and contain duplicates and nested intervals; 0..25 intervals, endpoints in -20..40). Two intervals are in the same group if they can be chained together by intervals that share at least one point (so [1,3] and [3,5] touch and belong to the same group, while [1,3] and [4,5] do not). It returns the number of groups.

```python
 1  def solve(intervals):
 2      if not intervals:
 3          return 0
 4      iv = sorted(intervals)
 5      groups = 1
 6      cur_end = iv[0][1]
 7      for s, e in iv[1:]:
 8          if s >= cur_end:
 9              groups += 1
10              cur_end = e
11          else:
12              cur_end = max(cur_end, e)
13      return groups
```

Exactly one line of this code is wrong (the line numbers on the left are not part of the code). Your fix will be checked automatically on a fixed set of several hundred sample inputs (not shown) that respect the stated input constraints: after replacing the one faulty line by your replacement, the function must return the correct result on every one of them. Do not change the number of lines, and do not touch any other line. Keep the original indentation: write only the replacement code without leading spaces; the indentation of the original line will be re-applied automatically. The replacement must be a single line.

Finish your response with a final line of exactly the form:
ANSWER: <line number> | <replacement line>
For example: ANSWER: 7 | total += x * 2
