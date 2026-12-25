#!/usr/bin/env python3
"""Pack the embedded MARKETS data in index.html into a smaller, lossless form.

Usage: python3 tools/pack_markets.py index.html

The page used to embed `const MARKETS = {...};` as one JSON object per day. This script replaces
that line with `const MARKETS = unpackMarkets({...});`, where each variant stores its days as
columns:

- `day` and `date` are rebuilt from the first day number and date (they step by one day);
- a column with one value for every day is stored once (`{"c": value}`);
- a numeric column is scaled to integers by 10^p, where p is the largest number of decimals in
  the column, then delta coded (`{"p": p, "d": [...]}`), with runs of equal deltas written as
  `[delta, count]` pairs.

Every float in the source is the shortest decimal for its double, and the decoder divides an exact
integer by an exact power of ten, so the decoder gives back the same doubles. `node
tools/check_markets.mjs` proves this against the original data.
"""
import datetime
import json
import sys

PREFIX = "const MARKETS = "


def _decimals(x):
    r = repr(float(x))
    if "e" in r or "E" in r or "inf" in r or "nan" in r:
        return None
    return len(r.split(".")[1].rstrip("0")) if "." in r else 0


def _encode_column(vals):
    if all(v == vals[0] and type(v) is type(vals[0]) for v in vals):
        return {"c": vals[0]}
    if any(isinstance(v, bool) or not isinstance(v, (int, float)) for v in vals):
        return vals
    decs = [_decimals(v) for v in vals]
    if None in decs:
        return vals
    p = max(decs)
    ints = [round(v * 10 ** p) for v in vals]
    if any(abs(i) >= 2 ** 53 for i in ints) or any(i / 10 ** p != v for i, v in zip(ints, vals)):
        return vals
    deltas = [ints[0]] + [b - a for a, b in zip(ints, ints[1:])]
    runs, i = [], 0
    while i < len(deltas):
        j = i
        while j < len(deltas) and deltas[j] == deltas[i]:
            j += 1
        n = j - i
        runs.extend([deltas[i]] * n if n < 3 else [[deltas[i], n]])
        i = j
    return {"p": p, "d": runs}


def pack(markets):
    out = {}
    for mid, m in markets.items():
        mm = {k: v for k, v in m.items() if k != "variants"}
        mm["variants"] = {}
        for vid, v in m["variants"].items():
            days = v["days"]
            head, rest = days[0], days[1:]
            keys = list(rest[0].keys())
            assert all(list(d.keys()) == keys for d in rest), f"{mid}/{vid}: key sets differ"
            day0 = rest[0]["day"]
            date0 = datetime.date.fromisoformat(rest[0]["date"])
            for i, d in enumerate(rest):
                assert d["day"] == day0 + i, f"{mid}/{vid}: day numbers are not consecutive"
                assert d["date"] == (date0 + datetime.timedelta(days=i)).isoformat(), (
                    f"{mid}/{vid}: dates are not consecutive")
            mm["variants"][vid] = {
                "head": head,
                "keys": keys,
                "day0": day0,
                "date0": rest[0]["date"],
                "n": len(rest),
                "cols": {k: _encode_column([d[k] for d in rest])
                         for k in keys if k not in ("day", "date")},
            }
        out[mid] = mm
    return out


def main(path):
    lines = open(path, encoding="utf-8").read().split("\n")
    idx = [i for i, ln in enumerate(lines) if ln.startswith(PREFIX)]
    assert len(idx) == 1, "expected exactly one `const MARKETS = ` line"
    line = lines[idx[0]]
    if line.startswith(PREFIX + "unpackMarkets("):
        sys.exit("index.html is already packed")
    markets = json.loads(line[len(PREFIX):].rstrip().rstrip(";"))
    packed = json.dumps(pack(markets), separators=(",", ":"), ensure_ascii=False)
    lines[idx[0]] = PREFIX + "unpackMarkets(" + packed + ");"
    open(path, "w", encoding="utf-8").write("\n".join(lines))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "index.html")
