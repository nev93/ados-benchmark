A tiny computer has four integer registers A, B, C, D. Before the program runs: A=2, B=5, C=1, D=9. The program is executed one instruction at a time starting at line 1, and stops when execution moves past the last line. The instructions are:

- ADD X k: X = X + k (k is a constant)
- MUL X k: X = X * k (k is a constant)
- ADDR X Y: X = X + Y (Y is a register)
- SUBR X Y: X = X - Y (Y is a register; X may become negative)
- MOD X k: X = X mod k, always giving a result in 0..k-1 (also for negative X)
- DEC X: X = X - 1
- JNZ X L: if X is not 0, the next instruction executed is line L; otherwise continue with the next line
- JEVEN X L: if X is even (0 counts as even; negative numbers use the usual parity), the next instruction executed is line L; otherwise continue with the next line

Program:

1: ADD A 3
2: ADD C 2
3: MOD C 41
4: JEVEN C 6
5: ADD B 9
6: SUBR B A
7: ADD A 9
8: MOD A 41
9: MOD B 41
10: MOD C 41
11: DEC D
12: JNZ D 2

What are the final values of A, B, C and D? Give them as four integers separated by commas, in that order, with no spaces.

Finish your response with a final line of exactly the form:
ANSWER: A,B,C,D
