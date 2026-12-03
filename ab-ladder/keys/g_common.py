import random, itertools, re, json, math
from fractions import Fraction

FOOT = {
 'int':  "Finish your response with a final line of exactly the form:\nANSWER: <integer>\n(digits only, no units, no commas).",
 'num':  "Finish your response with a final line of exactly the form:\nANSWER: <number>\n(an integer, a decimal, or a fraction a/b in lowest terms; no units).",
 'str':  "Finish your response with a final line of exactly the form:\nANSWER: <{what}>",
}
def foot(kind, what=''):
    return FOOT[kind].format(what=what)

class Task:
    def __init__(self, tid, ttype, prompt, kind, answer, verified_by, meta=None):
        self.tid, self.ttype, self.prompt, self.kind, self.answer = tid, ttype, prompt, kind, answer
        self.verified_by, self.meta = verified_by, meta or {}
