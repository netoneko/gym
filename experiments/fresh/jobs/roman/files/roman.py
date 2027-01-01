import sys

PARTS = [(1000, "M"), (500, "D"), (400, "CD"), (100, "C"), (50, "L"), (40, "XL"), (10, "X"), (5, "V"), (4, "IV"), (1, "I")]


def roman(n):
    out = ""
    for value, sign in PARTS:
        if n > value:
            out += sign * (n // value)
            n %= value
    return out


print(roman(int(sys.argv[1])))
