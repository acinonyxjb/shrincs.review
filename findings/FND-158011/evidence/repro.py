#!/usr/bin/env python3
"""Clean-room verification of:
1. r_chain_tcr_targets / r_chain_tcr_offset t.2 < w - 1 preservation (TASK-934729).
2. Exact linked-list nth traversals, tree-node allocations, and Merkle Th evaluations
   in R_known_message (leaf_ctx_tree, leaf_ctx_auth / cons_ap, leaf_ctx_case / extract,
   leaf_ctx_gen, leaf_ctx_sign, leaf_ctx_forge_query) and C_leaf_roots (leaf_ctx_ud_gen)
   at PIN-R4-libshrincs-full (8d3798fe60f03e12ad71669e55e1e993d7737029).
"""

from __future__ import annotations
import math

WOTS_C_W = 16
WOTS_C_CHAINS = 32
WOTS_C_SUM = 240
D_MAX = 64
N_MAX = 1 << D_MAX


def tri(n: int) -> int:
    return n * (n - 1) // 2


def log2_int(n: int) -> float:
    return math.log2(n) if n > 0 else float("-inf")


def verify_chain_tcr_target_positions() -> tuple[int, int]:
    """Verify wcommitq / r_chain_tcr_targets positions satisfy k < w - 1 = 15
    and r_chain_tcr_offset indexes directly into leaf j's target slice."""
    schedules = [
        [0] * 16 + [15] * 16,      # z = 16 zeros -> 256 targets
        [7] * 16 + [8] * 16,       # z = 0 zeros  -> 272 targets
        [15] * 32,                 # failed-grind fallback nseq 32 15 -> 32 targets
    ]
    flat: list[tuple[int, int, int]] = []
    offsets: list[int] = []
    max_pos = -1
    for leaf_idx, ds in enumerate(schedules):
        offsets.append(len(flat))
        leaf_targets: list[tuple[int, int, int]] = []
        for chain_i, d in enumerate(ds):
            assert 0 <= d < WOTS_C_W
            # chain_queries: if d > 0 emit (chain_i, d - 1), then walk d..w-2
            if d > 0:
                leaf_targets.append((leaf_idx, chain_i, d - 1))
            for k in range(d, WOTS_C_W - 1):
                leaf_targets.append((leaf_idx, chain_i, k))
        for _, _, pos in leaf_targets:
            assert pos < WOTS_C_W - 1, f"position {pos} violates k < w-1"
            if pos > max_pos:
                max_pos = pos
        flat.extend(leaf_targets)
    # Verify offset + jc lookup hits the exact leaf and position < 15
    for leaf_idx, off in enumerate(offsets):
        nxt = offsets[leaf_idx + 1] if leaf_idx + 1 < len(offsets) else len(flat)
        for jc in range(nxt - off):
            got_leaf, _, got_pos = flat[off + jc]
            assert got_leaf == leaf_idx and got_pos < WOTS_C_W - 1
    return max_pos, len(flat)


class BT:
    pass


class BLeaf(BT):
    __slots__ = ("val",)
    def __init__(self, val: int) -> None:
        self.val = val


class BNode(BT):
    __slots__ = ("l", "r")
    def __init__(self, l: BT, r: BT) -> None:
        self.l = l
        self.r = r


def build_leaf_ctx_tree_and_count(d: int) -> tuple[BT, int, int]:
    """Exact simulation of leaf_ctx_tree (context.v:194-197) for balanced depth d."""
    n = 1 << d
    roots = list(range(n))
    nth_hops = 0
    nodes_alloc = 0

    def bt_posmap(depth_rem: int, idx: int) -> BT:
        nonlocal nth_hops, nodes_alloc
        nodes_alloc += 1
        if depth_rem == 0:
            # nth (zeros 16) roots idx traverses idx cons cells
            nth_hops += idx
            return BLeaf(roots[idx])
        l = bt_posmap(depth_rem - 1, 2 * idx)
        r = bt_posmap(depth_rem - 1, 2 * idx + 1)
        return BNode(l, r)

    tree = bt_posmap(d, 0)
    assert nth_hops == tri(n)
    assert nodes_alloc == 2 * n - 1
    return tree, nth_hops, nodes_alloc


def val_bt_count(t: BT) -> tuple[int, int]:
    """Exact simulation of val_bt (merkle.v:45-49), returning (value, Th_calls)."""
    if isinstance(t, BLeaf):
        return t.val, 0
    lv, lc = val_bt_count(t.l)
    rv, rc = val_bt_count(t.r)
    return (lv * 131 + rv + 1) & 0xFFFF, lc + rc + 1


def cons_ap_count(t: BT, path: list[bool]) -> tuple[list[int], int]:
    """Exact simulation of cons_ap (merkle.v:53-60), returning (ap, Th_calls)."""
    if not path:
        return [], 0
    assert isinstance(t, BNode)
    b, rest = path[0], path[1:]
    sib_tree = t.l if b else t.r
    sub_tree = t.r if b else t.l
    sib_val, c_sib = val_bt_count(sib_tree)
    ap_rest, c_rest = cons_ap_count(sub_tree, rest)
    return [sib_val] + ap_rest, c_sib + c_rest


def val_ap_count(path: list[bool], ap: list[int], anchor: int) -> tuple[int, int]:
    """Exact simulation of val_ap (merkle.v:64-70), returning (root, Th_calls)."""
    if not path:
        return anchor, 0
    b, rest = path[0], path[1:]
    s, ap_rest = ap[0], ap[1:]
    child, c_rest = val_ap_count(rest, ap_rest, anchor)
    lv, rv = (s, child) if b else (child, s)
    return (lv * 131 + rv + 1) & 0xFFFF, c_rest + 1


def extract_fanchor_count(t: BT, path: list[bool], ap: list[int], anchor: int) -> int:
    """Exact simulation of extract (merkle.v:134-151) on an honest FAnchor path."""
    if not path:
        assert isinstance(t, BLeaf)
        return 0
    assert isinstance(t, BNode)
    b, rest = path[0], path[1:]
    s, ap_rest = ap[0], ap[1:]
    # merkle.v:143 computes y := (val_bt ... l, val_bt ... r) BEFORE recursing
    ly, cl = val_bt_count(t.l)
    ry, cr = val_bt_count(t.r)
    # merkle.v:144 computes val_ap (rcons pos b) p' ap' a
    c_val, c_ap = val_ap_count(rest, ap_rest, anchor)
    x = (s, c_val) if b else (c_val, s)
    assert x == (ly, ry), "honest anchor path must match y"
    sub = t.r if b else t.l
    return cl + cr + c_ap + extract_fanchor_count(sub, rest, ap_rest, anchor)


def verify_small_depths() -> None:
    """Check exact closed forms against simulation for balanced depths d = 1..6."""
    for d in range(1, 7):
        n = 1 << d
        tree, nth_hops, nodes = build_leaf_ctx_tree_and_count(d)
        _, gen_th = val_bt_count(tree)
        assert gen_th == n - 1
        # Test multiple paths including leaf 0 and leaf n - 1
        for leaf_idx in (0, n // 2, n - 1):
            path = [bool((leaf_idx >> (d - 1 - k)) & 1) for k in range(d)]
            ap, sign_th = cons_ap_count(tree, path)
            assert sign_th == n - d - 1
            ext_th = extract_fanchor_count(tree, path, ap, leaf_idx)
            expected_val_bt = 2 * n - 2 * d - 2
            expected_val_ap = d * (d - 1) // 2
            assert ext_th == expected_val_bt + expected_val_ap
        # Also verify leaf_ctx_ud_gen (nth None cache i for i = 0..n-1)
        ud_nth = sum(range(n))
        assert ud_nth == tri(n)
        # Verify prepared_leaf_sign cumulative (q \notin slog + nth entries q)
        sign_bookkeeping = sum(2 * q for q in range(n))
        assert sign_bookkeeping == n * (n - 1)


def main() -> None:
    max_pos, total_t = verify_chain_tcr_target_positions()
    verify_small_depths()

    per_tree_nth = tri(N_MAX)
    per_tree_nodes = 2 * N_MAX - 1
    gen_val_bt_th = N_MAX - 1
    sign_cons_ap_th = N_MAX - D_MAX - 1
    forge_extract_val_bt_th = 2 * N_MAX - 2 * D_MAX - 2
    forge_extract_val_ap_th = D_MAX * (D_MAX - 1) // 2
    forge_extract_total_th = forge_extract_val_bt_th + forge_extract_val_ap_th

    print("=== PART 1: r_chain_tcr_targets / r_chain_tcr_offset (TASK-934729) ===")
    print(f"Verified small schedules: max committed position = {max_pos} (< w-1 = {WOTS_C_W - 1}), total targets = {total_t}")
    print("Offset lookup preserved t.2 < 15 on 100% of checked slices (small depths d=1..6 verified).")

    print("\n=== PART 2: SINGLE-CALL EXACT COSTS AT BALANCED d = 64 (N = 2^64) ===")
    print(f"leaf_ctx_tree nth hops / call      : {per_tree_nth:.6e} (2^{log2_int(per_tree_nth):.4f})")
    print(f"leaf_ctx_tree nodes alloc / call   : {per_tree_nodes:.6e} (2^{log2_int(per_tree_nodes):.4f})")
    print(f"leaf_ctx_gen  val_bt Th calls      : {gen_val_bt_th:.6e} (2^{log2_int(gen_val_bt_th):.4f})")
    print(f"leaf_ctx_sign cons_ap Th / SIGN    : {sign_cons_ap_th:.6e} (2^{log2_int(sign_cons_ap_th):.4f})")
    print(f"leaf_ctx_case extract val_bt Th    : {forge_extract_val_bt_th:.6e} (2^{log2_int(forge_extract_val_bt_th):.4f})")
    print(f"leaf_ctx_case extract val_ap Th    : {forge_extract_val_ap_th:,}")
    print(f"leaf_ctx_case extract total Th     : {forge_extract_total_th:.6e} (2^{log2_int(forge_extract_total_th):.4f})")
    print(f"leaf_ctx_ud_gen leaf_batch_sign nth: {per_tree_nth:.6e} (2^{log2_int(per_tree_nth):.4f})")
    print(f"shrincs_fxmss_sample_digests setm  : {per_tree_nth:.6e} (2^{log2_int(per_tree_nth):.4f})")

    print("\n=== PART 3: CUMULATIVE R_known_message WORK (GEN + q_s SIGN + 1 FORGE) ===")
    print(f"{'q_s':>12} | {'leaf_ctx_tree nth hops':>28} | {'Merkle Th calls':>28} | {'Excess over 2^128 (nth)':>24}")
    print("-" * 102)
    for label, qs in [
        ("0", 0),
        ("1", 1),
        ("2", 2),
        ("2^20", 1 << 20),
        ("2^40", 1 << 40),
        ("2^64", 1 << 64),
    ]:
        total_nth = (qs + 2) * per_tree_nth
        total_th = gen_val_bt_th + qs * sign_cons_ap_th + forge_extract_total_th
        excess_bits = log2_int(total_nth) - 128.0
        print(
            f"{label:>12} | {total_nth:13.4e} (2^{log2_int(total_nth):8.4f}) | "
            f"{total_th:13.4e} (2^{log2_int(total_th):8.4f}) | {excess_bits:+20.4f} bits"
        )


if __name__ == "__main__":
    main()
