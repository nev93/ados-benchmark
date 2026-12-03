A robot moves on this grid ('#' = wall, '.' = empty floor, 'S' = start, 'E' = exit). Rows are listed top to bottom.

......B...S
.#..b......
...#..#.C..
..#....#.##
.......#Ea.
.#.#.##....
.....#D...#
..A#..#####
d.#####..##
..#.c...#..
.........#.

Each move takes the robot one cell up, down, left or right (no diagonals) onto a non-wall cell. Lowercase letters ('a', 'b', 'c', 'd') are keys: the robot picks a key up automatically the first time it steps onto that cell and keeps it forever. Uppercase letters ('A', 'B', 'C', 'D') are doors: door 'A' can only be entered if the robot already holds key 'a', door 'B' needs key 'b', and so on; a door cell that has been unlocked stays passable. Keys and doors do not take extra moves.

What is the minimum number of moves for the robot to get from S to E? (A move onto a cell counts even if the cell is a key, a door or E.)

Finish your response with a final line of exactly the form:
ANSWER: <integer>
(digits only, no units, no commas).
