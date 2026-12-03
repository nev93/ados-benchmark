The following Python function is supposed to behave as follows.

SPECIFICATION: solve(n, edges, src, dst): an undirected weighted graph has vertices 0..n-1 (1 <= n <= 8) and edges given as a list of [u, v, w] with integer weights 1 <= w <= 20 (possibly parallel edges; no self-loops). A route from src to dst may use ONE edge (at most one, anywhere on the route, chosen freely) at half price, where the half price of weight w is w // 2 (integer division). solve returns the minimum possible total cost of a route from src to dst, or -1 if dst is unreachable.

```python
 1  import heapq
 2  
 3  def solve(n, edges, src, dst):
 4      adj = [[] for _ in range(n)]
 5      for u, v, w in edges:
 6          adj[u].append((v, w))
 7          adj[v].append((u, w))
 8      INF = float('inf')
 9      dist = [[INF, INF] for _ in range(n)]
10      dist[src][0] = 0
11      pq = [(0, src, 0)]
12      while pq:
13          d, u, used = heapq.heappop(pq)
14          if d > dist[u][used]:
15              continue
16          for v, w in adj[u]:
17              if d + w < dist[v][used]:
18                  dist[v][used] = d + w
19                  heapq.heappush(pq, (d + w, v, used))
20              if used == 0 and d + w // 2 < dist[v][1]:
21                  dist[v][1] = d + w // 2
22                  heapq.heappush(pq, (d + w // 3, v, 1))
23      best = min(dist[dst])
24      return best if best != INF else -1
```

Exactly one line of this code is wrong (the line numbers on the left are not part of the code). Your fix will be checked automatically on a fixed set of several hundred sample inputs (not shown) that respect the stated input constraints: after replacing the one faulty line by your replacement, the function must return the correct result on every one of them. Do not change the number of lines, and do not touch any other line. Keep the original indentation: write only the replacement code without leading spaces; the indentation of the original line will be re-applied automatically. The replacement must be a single line.

Finish your response with a final line of exactly the form:
ANSWER: <line number> | <replacement line>
For example: ANSWER: 7 | total += x * 2
