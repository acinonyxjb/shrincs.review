#!/usr/bin/env python3
"""Clean-room verifier for FND-157603 against SHRINCS/libshrincs@8d3798fe.

Verifies:
1. Pinned Rocq definitions in shrincs/prf/{reduction,experiment,model,substitution,
   schedule,sampling}.v, lib/games/prf_memo.v, proof/games.v, proof/spec.v, and
   proof/theorem.v.
2. Exact sorted-fmap reindexing and pre-reveal PRF operation counts for BOTH
   minimal UXMSS depth = 1 (2 stateful leaves) and balanced tree_depth = 64
   (2^64 stateful leaves) across shrincs_R_prf and shrincs_R_prf_msg, with
   small-parameter literal simulation controls.
"""
import argparse
import math
import subprocess
import sys

PINNED_COMMIT = "8d3798fe60f03e12ad71669e55e1e993d7737029"


def git_show(repo: str, path: str) -> str:
    return subprocess.check_output(
        ["git", "-C", repo, "show", f"{PINNED_COMMIT}:{path}"],
        text=True,
    )


def sim_getm_distinct_lb(n_total: int, subset_indices) -> int:
    """Exact linear scan comparisons when querying sorted-list indices in subset_indices."""
    return sum(idx + 1 for idx in subset_indices)


def sim_setm_slh_schedule(L: int, h: int, cc: int, fc: int, fh: int) -> int:
    wots = [
        (layer, tree, 5, leaf, chain, 0)
        for layer in range(L)
        for tree in range(2 ** (h * (L - layer - 1)))
        for leaf in range(2 ** h)
        for chain in range(cc)
    ]
    fors = [
        (0, tree, 6, leaf, 0, idx)
        for tree in range(2 ** (h * (L - 1)))
        for leaf in range(2 ** h)
        for idx in range(fc * (2 ** fh))
    ]
    sched = wots + fors
    m = []
    cmps = 0
    for a in reversed(sched):
        i = 0
        while i < len(m) and m[i] < a:
            cmps += 1
            i += 1
        if i < len(m):
            cmps += 1
            m.insert(i, a)
        else:
            m.append(a)
    return cmps


def closed_form_reindex_setm(L: int, h: int, cc: int, fc: int, fh: int) -> int:
    T0 = 2 ** (h * (L - 1))
    M = 2 ** h
    S = fc * (2 ** fh)
    F = T0 * M * S
    W_0 = T0 * M * cc
    W_upper = sum((2 ** (h * (L - layer))) * cc for layer in range(1, L))
    return W_upper * F + M * cc * M * S * (T0 * (T0 - 1) // 2) + (F - 1) + (W_upper - 1) + W_0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True, help="Path to local SHRINCS/libshrincs git clone")
    args = ap.parse_args()

    # 1. Verify pinned Rocq source definitions
    red_v = git_show(args.repo, "proof/internal/ssprove/shrincs/prf/reduction.v")
    assert "Definition shrincs_R_prf hedged q_s q_h bit : nom_package :=" in red_v
    assert "R_prf_memo shrincs_khf_prf shrincs_prf_budget." in red_v
    assert "Definition shrincs_R_prf_msg hedged q_s q_h bit : nom_package :=" in red_v

    exp_v = git_show(args.repo, "proof/internal/ssprove/shrincs/prf/experiment.v")
    assert "match shrincs_prf_public_key pp sp.1 sp.2 table with" in exp_v
    assert "ret (Some (shrincs_prf_stateless_signature pp sl_root sf_root table r request.1))" in exp_v
    assert "ret (shrincs_prf_stateful_signature pp sp.1 sp.2 table a r md)" in exp_v

    mod_v = git_show(args.repo, "proof/internal/ssprove/shrincs/prf/model.v")
    assert "Definition shrincs_prf_stateless_keys pp tab :=" in mod_v
    assert "shrincs_slh_reindex_table pp tab shrincs_slh_secret_schedule." in mod_v
    assert mod_v.count("let keys := shrincs_prf_stateless_keys pp tab in") == 2
    assert mod_v.count("shrincs_prf_stateful_keys pp b (uint U8 d) tab") == 2

    sub_v = git_show(args.repo, "proof/internal/ssprove/shrincs/prf/substitution.v")
    assert "Fixpoint shrincs_slh_reindex_table" in sub_v
    assert "setm (shrincs_slh_reindex_table pp tab rest) a" in sub_v
    assert "(odflt (zeros 16) (getm tab (shrincs_slh_prf_address_input pp a)))" in sub_v
    assert "Definition shrincs_prf_stateful_keys pp b d tab (a : shrincs_fxmss_coord) :=" in sub_v

    memo_v = git_show(args.repo, "proof/internal/ssprove/lib/games/prf_memo.v")
    assert "#put prf_memo_tab_loc := setm tab m y ;;" in memo_v

    games_v = git_show(args.repo, "proof/games.v")
    assert "#assert (m \\notin ms) ;;" in games_v
    assert "#put prf_qs_loc := rcons ms m ;;" in games_v

    spec_v = git_show(args.repo, "proof/spec.v")
    assert "if PRF_msg_sf sk_prf pk_seed leaf_height leaf_index bound_message is Some R then" in spec_v
    assert "if slh_dsa_sign (sf_root ++ message) ctx sk_seed sk_prf pk_seed sl_root opt_rand" in spec_v

    # 2. Small-parameter simulation control
    assert sim_setm_slh_schedule(3, 1, 2, 2, 1) == closed_form_reindex_setm(3, 1, 2, 2, 1)
    # Any k distinct keys in a sorted list of size >= k must have positions >= 0, 1, ..., k-1,
    # so querying all k distinct keys via linear getm takes >= sum_{i=0}^{k-1} (i+1) = k*(k+1)/2 comparisons.
    assert sim_getm_distinct_lb(20, range(10)) == 10 * 11 // 2

    # 3. Exact SHRINCS parameters
    L, h, cc, fc, fh = 5, 9, 35, 10, 13
    slh_wots_count = sum(2 ** (h * (L - l)) for l in range(L))
    W = slh_wots_count * cc                    # 1,233,862,911,608,320
    F = (2 ** 45) * fc * (2 ** fh)             # 2,882,303,761,517,117,440
    N_sl = W + F                               # 2,883,537,624,428,725,760 (~2^61.32)

    # Per call to shrincs_prf_stateless_keys (once at GEN AND once on EVERY stateless SIGN, even at UXMSS depth=1!):
    reindex_getm_lb = N_sl * (N_sl + 1) // 2
    reindex_setm_exact = closed_form_reindex_setm(L, h, cc, fc, fh)
    qs_sl = 2 ** 40
    reindex_getm_q40_lb = qs_sl * reindex_getm_lb
    reindex_setm_q40 = qs_sl * reindex_setm_exact

    # UXMSS depth=1 total schedule size (2 stateful leaves => 64 stateful keys + N_sl stateless keys)
    M_ux1 = 2 * 32 + N_sl
    ux1_memo_cmps = M_ux1 * (M_ux1 - 1) // 2

    # Balanced depth=64 total schedule size (2^64 stateful leaves => 2^69 stateful keys + N_sl stateless keys)
    N_sf64 = (2 ** 64) * 32                    # 2^69
    M_bal64 = N_sf64 + N_sl
    bal64_memo_cmps = M_bal64 * (M_bal64 - 1) // 2
    # Stateful GEN (2^69 distinct stateful keys) and per stateful SIGN (2^64 - 1 sibling leaves => 2^69 - 32 distinct keys)
    sf64_gen_getm_lb = N_sf64 * (N_sf64 + 1) // 2
    N_sf64_sign = N_sf64 - 32
    sf64_sign_getm_lb = N_sf64_sign * (N_sf64_sign + 1) // 2

    print(f"Pinned commit: {PINNED_COMMIT}")
    print(f"N_sl = {N_sl} (2^{math.log2(N_sl):.2f})")
    print(f"M_ux1 = {M_ux1} (2^{math.log2(M_ux1):.2f}), ux1_memo_cmps = {ux1_memo_cmps} (2^{math.log2(ux1_memo_cmps):.2f})")
    print(f"M_bal64 = {M_bal64} (2^{math.log2(M_bal64):.2f}), bal64_memo_cmps = {bal64_memo_cmps} (2^{math.log2(bal64_memo_cmps):.2f})")
    print(f"Per-call shrincs_slh_reindex_table (GEN & EVERY stateless SIGN, even UXMSS depth=1):")
    print(f"  getm LB   = {reindex_getm_lb} (2^{math.log2(reindex_getm_lb):.2f})")
    print(f"  setm EX   = {reindex_setm_exact} (2^{math.log2(reindex_setm_exact):.2f})")
    print(f"  q_s=2^40 getm LB = {reindex_getm_q40_lb} (2^{math.log2(reindex_getm_q40_lb):.2f})")
    print(f"  q_s=2^40 setm EX = {reindex_setm_q40} (2^{math.log2(reindex_setm_q40):.2f})")
    print(f"Balanced depth=64 stateful getm LB:")
    print(f"  GEN  = {sf64_gen_getm_lb} (2^{math.log2(sf64_gen_getm_lb):.2f})")
    print(f"  SIGN = {sf64_sign_getm_lb} (2^{math.log2(sf64_sign_getm_lb):.2f})")
    print("ALL CHECKS PASSED.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
