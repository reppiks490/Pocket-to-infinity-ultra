"""Fixed, bounded rational solution of A*x=b. No external I/O."""
from fractions import Fraction

MAX_N = 8
MAX_COMPONENT = 10**6

def parse_fraction(value):
    if not isinstance(value, list) or len(value) != 2:
        raise ValueError("fraction must be [numerator, denominator]")
    p, q = value
    if type(p) is not int or type(q) is not int or abs(p) > MAX_COMPONENT or not 1 <= q <= MAX_COMPONENT:
        raise ValueError("fraction components out of range")
    return Fraction(p, q)

def pair(f):
    return [f.numerator, f.denominator]

def solve(args):
    if not isinstance(args, dict) or set(args) != {"matrix", "rhs"}:
        raise ValueError("expected matrix and rhs only")
    a, b = args["matrix"], args["rhs"]
    if not isinstance(a, list) or not 1 <= len(a) <= MAX_N:
        raise ValueError("matrix dimension out of range")
    n = len(a)
    if not isinstance(b, list) or len(b) != n or any(not isinstance(row, list) or len(row) != n for row in a):
        raise ValueError("square matrix and matching rhs required")
    m = [[parse_fraction(v) for v in row] for row in a]
    rhs = [parse_fraction(v) for v in b]
    aug = [row[:] + [v] for row, v in zip(m, rhs)]
    rank = 0
    for col in range(n):
        pivot = next((i for i in range(rank,n) if aug[i][col]), None)
        if pivot is None:
            continue
        aug[rank], aug[pivot] = aug[pivot], aug[rank]
        divisor = aug[rank][col]
        aug[rank] = [v/divisor for v in aug[rank]]
        for i in range(n):
            if i != rank and aug[i][col]:
                factor = aug[i][col]
                aug[i] = [v-factor*w for v,w in zip(aug[i],aug[rank])]
        rank += 1
    if any(not any(row[:n]) and row[n] for row in aug):
        return {"status":"inconsistent", "rank":rank, "dimension":n, "solution":None}
    if rank != n:
        return {"status":"non_unique", "rank":rank, "dimension":n, "solution":None}
    x = [row[n] for row in aug]
    residual = [sum((v*w for v,w in zip(row,x)), Fraction())-t for row,t in zip(m,rhs)]
    if any(residual):
        raise ArithmeticError("internal residual check failed")
    return {"status":"unique", "rank":rank, "dimension":n, "solution":[pair(v) for v in x], "residual":[pair(v) for v in residual]}
