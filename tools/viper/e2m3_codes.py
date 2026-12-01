"""Viper V2: are all 32 KIVI5 integer codes exactly representable as E2M3 via f=(q-16)/4?"""
def e2m3(code):  # 1 sign, 2 exp (bias 1), 3 mantissa; no inf/nan
    s, e, m = (code >> 5) & 1, (code >> 3) & 3, code & 7
    v = m / 8 if e == 0 else (1 + m / 8) * 2 ** (e - 1)
    return -v if s else v
table = {}
for c in range(64):
    table.setdefault(e2m3(c), c)
bad = [q for q in range(32) if (q - 16) / 4 not in table]
print("E2M3 distinct values:", len(table), "max", max(table))
print("codes not exactly representable:", bad or "none")
print("q->E2M3 code:", {q: format(table[(q - 16) / 4], "06b") for q in range(32)})
