#!/usr/bin/env python3
"""
Standalone zero-dependency verifier for NIST FIPS 186-5 P-256 and P-384
zero-NOT {AND, XOR, XNOR} canonical prime-field Boolean circuits.

Checks on all 19 circuits in circuits/index.json:
  1. Strict SLP syntax, basis restricted to {AND, XOR, XNOR} (0 NOT gates),
     topological acyclicity, and 0 dead gates.
  2. Exact parity of AND/XOR/XNOR/total gates, gate depth, and AND-depth against
     both circuits/index.json and the filename metric tags.
  3. Bit-parallel functional equivalence against Python exact big-integer
     modular arithmetic over boundary grids + deterministic random canonical
     field elements in [0, p - 1].
  4. Negative control: flipping the final gate in each circuit must trigger a
     verification failure.
"""
import json
import os
import random
import re
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
P_256 = (1 << 256) - (1 << 224) + (1 << 192) + (1 << 96) - 1
P_384 = (1 << 384) - (1 << 128) - (1 << 96) + (1 << 32) - 1
ALLOWED_OPS = {"AND", "XOR", "XNOR"}
TAG_RE = re.compile(r"_a(\d+)_ad(\d+)_g(\d+)_gd(\d+)\.slp$")


def parse_and_check_slp(path):
    ins = outs = None
    gates = []
    with open(path, "r", encoding="utf-8") as f:
        for lineno, raw in enumerate(f, 1):
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            if line.startswith("Inputs:"):
                ins = line.split()[1:]
            elif line.startswith("Outputs:"):
                outs = line.split()[1:]
            else:
                parts = line.split()
                if len(parts) != 4:
                    raise ValueError(f"{path}:{lineno}: malformed gate: {line}")
                op, out, a, b = parts
                if op not in ALLOWED_OPS:
                    raise ValueError(f"{path}:{lineno}: disallowed op {op!r}")
                gates.append((op, out, a, b))
    if ins is None or outs is None:
        raise ValueError(f"{path}: missing Inputs/Outputs header")

    gd = {w: 0 for w in ins}
    ad = {w: 0 for w in ins}
    used = set(outs)
    counts = {"AND": 0, "XOR": 0, "XNOR": 0}
    idx_map = {w: i for i, w in enumerate(ins)}
    g_idx = []

    for op, out, a, b in gates:
        if out in gd:
            raise ValueError(f"{path}: duplicate wire definition {out}")
        if a not in gd or b not in gd:
            raise ValueError(f"{path}: undefined operand in {op} {out} {a} {b}")
        counts[op] += 1
        gd[out] = max(gd[a], gd[b]) + 1
        ad[out] = max(ad[a], ad[b]) + (1 if op == "AND" else 0)
        idx_map[out] = len(idx_map)
        g_idx.append((op, idx_map[out], idx_map[a], idx_map[b]))

    for op, out, a, b in reversed(gates):
        if out in used:
            used.add(a)
            used.add(b)
    dead = sum(1 for _, out, _, _ in gates if out not in used)
    if dead != 0:
        raise ValueError(f"{path}: found {dead} dead gates")

    stats = {
        "inputs": len(ins),
        "outputs": len(outs),
        "and": counts["AND"],
        "xor": counts["XOR"],
        "xnor": counts["XNOR"],
        "total_gates": len(gates),
        "gate_depth": max((gd[o] for o in outs), default=0),
        "and_depth": max((ad[o] for o in outs), default=0),
    }
    out_idx = [idx_map[o] for o in outs]
    return len(ins), out_idx, g_idx, stats


def eval_batch(n_in, out_idx, g_idx, vecs):
    n = len(vecs)
    all_ones = (1 << n) - 1
    vals = [0] * (n_in + len(g_idx))
    for bit in range(n_in):
        acc = 0
        for k, v in enumerate(vecs):
            if (v >> bit) & 1:
                acc |= 1 << k
        vals[bit] = acc

    for op, oi, ai, bi in g_idx:
        va = vals[ai]
        vb = vals[bi]
        if op == "AND":
            vals[oi] = va & vb
        elif op == "XOR":
            vals[oi] = va ^ vb
        else:
            vals[oi] = (va ^ vb) ^ all_ones

    outs = [0] * n
    for bit, oi in enumerate(out_idx):
        w = vals[oi]
        for k in range(n):
            if (w >> k) & 1:
                outs[k] |= 1 << bit
    return outs


def make_vecs(P, W, rng):
    edges = [
        0, 1, 2, 3, (1 << 32) - 1, 1 << 32, (1 << 96) - 1, 1 << 96,
        (1 << 128) - 1, 1 << 128, P - 1, P - 2, P // 2, (P + 1) // 2,
    ]
    edges = [x % P for x in edges]
    v1 = list(edges) + [rng.randrange(0, P) for _ in range(256)]
    v2 = [a | (b << W) for a in edges for b in edges] + [
        rng.randrange(0, P) | (rng.randrange(0, P) << W) for _ in range(256)
    ]
    return v1, v2


def expected_outputs(prim, vecs):
    if prim.startswith("p256_"):
        P, W = P_256, 256
    elif prim.startswith("p384_"):
        P, W = P_384, 384
    else:
        raise ValueError(f"Unknown primitive {prim}")
    M = (1 << W) - 1
    op = prim.split("_", 1)[1]
    if op == "add":
        return [((v & M) + ((v >> W) & M)) % P for v in vecs]
    if op == "sub":
        return [((v & M) - ((v >> W) & M)) % P for v in vecs]
    if op == "neg":
        return [(-v) % P for v in vecs]
    if op == "sqr":
        return [(v * v) % P for v in vecs]
    if op == "mul":
        return [((v & M) * ((v >> W) & M)) % P for v in vecs]
    raise ValueError(f"Unknown op {op}")


def main():
    idx_path = os.path.join(ROOT, "circuits", "index.json")
    with open(idx_path, "r", encoding="utf-8") as f:
        index = json.load(f)

    rng = random.Random(20261212)
    v1_256, v2_256 = make_vecs(P_256, 256, rng)
    v1_384, v2_384 = make_vecs(P_384, 384, rng)

    for rec in index:
        rel = rec["file"]
        full = os.path.join(ROOT, rel)
        n_in, out_idx, g_idx, st = parse_and_check_slp(full)

        # 1. Exact index.json & filename parity check
        for k in ("inputs", "outputs", "and", "xor", "xnor", "total_gates", "gate_depth", "and_depth"):
            if st[k] != rec[k]:
                raise AssertionError(f"{rel}: stat mismatch on {k}: parsed={st[k]} vs index={rec[k]}")
        m = TAG_RE.search(rel)
        if not m:
            raise AssertionError(f"{rel}: missing metric tags in filename")
        fa, fad, fg, fgd = map(int, m.groups())
        if (fa, fad, fg, fgd) != (st["and"], st["and_depth"], st["total_gates"], st["gate_depth"]):
            raise AssertionError(f"{rel}: filename tag mismatch")

        # 2. Functional equivalence check
        prim = rec["primitive"]
        if prim.startswith("p256_"):
            vecs = v1_256 if n_in == 256 else v2_256
        else:
            vecs = v1_384 if n_in == 384 else v2_384
        if rec.get("verification") != f"{len(vecs)} vecs":
            raise AssertionError(f"{rel}: verification count mismatch: {rec.get('verification')} vs {len(vecs)}")
        exp = expected_outputs(prim, vecs)
        got = eval_batch(n_in, out_idx, g_idx, vecs)
        if got != exp:
            for k, (g, e) in enumerate(zip(got, exp)):
                if g != e:
                    raise AssertionError(f"{rel}: vector {k} mismatch: got={hex(g)} exp={hex(e)}")

        # 3. Negative mutation control: flip last gate op (XOR<->XNOR or AND->XOR)
        mut = list(g_idx)
        op, oi, ai, bi = mut[-1]
        mut[-1] = ("XNOR" if op == "XOR" else ("XOR" if op == "XNOR" else "XOR"), oi, ai, bi)
        got_mut = eval_batch(n_in, out_idx, mut, vecs[:32])
        if got_mut == exp[:32]:
            raise AssertionError(f"{rel}: negative mutation control failed to detect last-gate flip")

        print(
            f"[PASS] {rec['name']:18s} | A={st['and']:6d} AD={st['and_depth']:4d} "
            f"G={st['total_gates']:6d} GD={st['gate_depth']:4d} | {len(vecs)} vecs + neg-ctrl OK"
        )

    print(f"\nALL {len(index)} NIST P-256 & P-384 CIRCUITS VERIFIED (0 errors, 0 NOT, 0 dead gates).")


if __name__ == "__main__":
    main()
