#!/usr/bin/env python3
"""Clean-room verifier for FND-157380 against SHRINCS/libshrincs@8d3798fe.

Verifies:
1. Pinned Rocq definitions in slh/games.v, slh/bridge/table.v, slh/sampling/hop.v,
   slh/fors/leaf_hop.v, slh/fors/cover.v, slh/ud/{reduction,final,pre,ptcr,tables}.v,
   shrincs/theorem.v, proof/games.v, proof/theorem.v, and wots/theorem.v.
2. Exact closed-form comparison counts for sorted-fmap setm/getm and linear list
   membership/rcons operations, cross-checked against a literal simulation on small
   parameters before evaluating the SHRINCS stateless parameters (L=5, h=9, cc=35,
   fc=10, fh=13, w=16).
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


def build_sched(L: int, h: int, cc: int, fc: int, fh: int):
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
    return wots + fors


def build_ud_sched(L: int, h: int, cc: int, m_pos: int):
    chains = [
        (layer, tree, leaf, chain)
        for layer in range(L)
        for tree in range(2 ** (h * (L - layer - 1)))
        for leaf in range(2 ** h)
        for chain in range(cc)
    ]
    return [
        (layer, tree, 7, leaf, chain, pos)
        for pos in range(1, m_pos + 1)
        for (layer, tree, leaf, chain) in chains
    ]


def sim_sorted_setm(base_sorted, addrs):
    """Exact simulation of tail-first Fixpoint setm into extructures.fmap sorted list."""
    m = list(base_sorted)
    cmps = 0
    for a in reversed(addrs):
        i = 0
        while i < len(m) and m[i] < a:
            cmps += 1
            i += 1
        if i < len(m):
            cmps += 1
            if m[i] == a:
                m[i] = a
            else:
                m.insert(i, a)
        else:
            m.append(a)
    return m, cmps


def sim_sorted_getm(sorted_keys, queries):
    """Exact simulation of linear sorted-list getm lookup."""
    cmps = 0
    for q in queries:
        for k in sorted_keys:
            cmps += 1
            if k >= q:
                break
    return cmps


def closed_form_sample_keys_cmps(L: int, h: int, cc: int, fc: int, fh: int) -> int:
    T0 = 2 ** (h * (L - 1))
    M = 2 ** h
    S = fc * (2 ** fh)
    F = T0 * M * S
    W_0 = T0 * M * cc
    W_upper = sum((2 ** (h * (L - layer))) * cc for layer in range(1, L))
    phase2_lt = W_upper * F
    phase3_lt = M * cc * M * S * (T0 * (T0 - 1) // 2)
    return phase2_lt + phase3_lt + (F - 1) + (W_upper - 1) + W_0


def closed_form_fors_getm_cmps(L: int, h: int, cc: int, fc: int, fh: int) -> int:
    T0 = 2 ** (h * (L - 1))
    M = 2 ** h
    S = fc * (2 ** fh)
    F = T0 * M * S
    return (
        M * S * M * (cc + S) * (T0 * (T0 - 1) // 2)
        + F * (M * cc)
        + T0 * (M * S * (M * S - 1) // 2)
        + F
    )


def closed_form_root_getm_cmps(L: int, h: int, cc: int, fc: int, fh: int) -> int:
    T0 = 2 ** (h * (L - 1))
    M = 2 ** h
    S = fc * (2 ** fh)
    F = T0 * M * S
    W = sum((2 ** (h * (L - layer))) * cc for layer in range(L))
    before_top = F + (W - M * cc)
    top = M * cc
    return top * before_top + top * (top + 1) // 2


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True, help="Path to local SHRINCS/libshrincs git clone")
    args = ap.parse_args()

    # 1. Verify pinned Rocq source definitions
    slh_games = git_show(args.repo, "proof/internal/ssprove/slh/games.v")
    assert "Definition slh_secret_schedule : seq shrincs_slh_secret_address :=" in slh_games
    assert "Fixpoint slh_sample_keys (addresses : seq shrincs_slh_secret_address) :" in slh_games
    assert "ret (setm keys a key)" in slh_games
    assert "Definition slh_model_sign (keys : shrincs_slh_secret_table)" in slh_games
    assert "Definition slh_model_root pp keys : bytes 16 :=" in slh_games

    slh_table = git_show(args.repo, "proof/internal/ssprove/slh/bridge/table.v")
    assert "slh_prf := fun _ keys a => odflt (zeros 16) (getm keys a);" in slh_table

    slh_hop = git_show(args.repo, "proof/internal/ssprove/slh/sampling/hop.v")
    assert "keys ← slh_sample_keys slh_secret_schedule ;;" in slh_hop
    assert "_ ← hop_univ hop keys ;;" in slh_hop

    slh_leaf = git_show(args.repo, "proof/internal/ssprove/slh/fors/leaf_hop.v")
    assert "Definition slh_fors_leaf_univ" in slh_leaf
    assert "slh_fors_secret keys a i" in slh_leaf

    slh_cover = git_show(args.repo, "proof/internal/ssprove/slh/fors/cover.v")
    assert "Definition slh_itsr_reduction" in slh_cover
    assert "[ slh_GEN ] : { 'unit ~> slh_public_key } (_) { slh_gen_body };" in slh_cover

    ud_red = git_show(args.repo, "proof/internal/ssprove/slh/ud/reduction.v")
    assert "keys ← slh_sample_keys (slh_secret_schedule ++ slh_ud_schedule s) ;;" in ud_red
    assert "let keys' := ud_install s keys out.2 in" in ud_red

    ud_fin = git_show(args.repo, "proof/internal/ssprove/slh/ud/final.v")
    assert "Definition ud_fcap : nat := size ud_chains * ud_fpos." in ud_fin
    assert "keys0 ← slh_sample_keys slh_secret_schedule ;;" in ud_fin
    assert "ud_fk out.1 (keys_stack (slh_ud_schedule ud_fpos) out.2 keys0)." in ud_fin

    ud_pre = git_show(args.repo, "proof/internal/ssprove/slh/ud/pre.v")
    assert "[ slh_GEN ] : { 'unit ~> slh_public_key } (_) { slh_final_red_gen };" in ud_pre

    ud_ptcr = git_show(args.repo, "proof/internal/ssprove/slh/ud/ptcr.v")
    assert "keys0 ← slh_sample_keys slh_secret_schedule ;;" in ud_ptcr
    assert "ud_fk pp (ud_fkeys true pp xs keys0)." in ud_ptcr

    ud_tables = git_show(args.repo, "proof/internal/ssprove/slh/ud/tables.v")
    assert "Fixpoint keys_stack" in ud_tables
    assert "| a :: rest, k :: ks' => setm (keys_stack rest ks' base) a k" in ud_tables

    games_v = git_show(args.repo, "proof/games.v")
    assert "#assert (t \\notin tws) ;;" in games_v
    assert "#put tcr_tgts_loc := setm tgts (size tws) (t, m) ;;" in games_v
    assert "#put tcr_tws_loc := rcons tws t ;;" in games_v
    assert "#put pre_tgts_loc := setm tgts (size tws) (t, x) ;;" in games_v
    assert "#put pre_tws_loc := rcons tws t ;;" in games_v
    assert "#put ud_tws_loc := rcons tws t ;;" in games_v

    wots_thm = git_show(args.repo, "proof/internal/ssprove/wots/theorem.v")
    assert "Theorem shrincs_wots_secure" in wots_thm
    assert "Adv (G_forge_keyed P K PRF dK true) (G_forge_sampledkey P true) A" in wots_thm
    assert "Adv (G_forge_sampledkey P false) (G_forge_keyed P K PRF dK false) A" in wots_thm

    # 2. Control test: cross-check closed forms against literal simulation on small parameters
    Ls, hs, ccs, fcs, fhs, ms = 3, 1, 2, 2, 1, 3
    sched_s = build_sched(Ls, hs, ccs, fcs, fhs)
    m_s, sim_sample = sim_sorted_setm([], sched_s)
    assert sim_sample == closed_form_sample_keys_cmps(Ls, hs, ccs, fcs, fhs)

    fors_s = [a for a in sched_s if a[2] == 6]
    assert sim_sorted_getm(m_s, fors_s) == closed_form_fors_getm_cmps(Ls, hs, ccs, fcs, fhs)

    top_s = [a for a in sched_s if a[0] == Ls - 1 and a[2] == 5]
    assert sim_sorted_getm(m_s, top_s) == closed_form_root_getm_cmps(Ls, hs, ccs, fcs, fhs)

    ud_s = build_ud_sched(Ls, hs, ccs, ms)
    _, sim_stack = sim_sorted_setm(m_s, ud_s)
    T0s, Ms, Ss = 2 ** (hs * (Ls - 1)), 2 ** hs, fcs * (2 ** fhs)
    Fs, W0s = T0s * Ms * Ss, T0s * Ms * ccs
    Wus = sum((2 ** (hs * (Ls - l))) * ccs for l in range(1, Ls))
    lb_stack_s = ms * (Ms * ccs * Ms * (ccs + Ss) * (T0s * (T0s + 1) // 2) + Wus * (Fs + W0s))
    assert sim_stack >= lb_stack_s

    # 3. Exact SHRINCS stateless parameters (proof/internal/ssprove/slh/params.v)
    L, h, cc, fc, fh, fpos = 5, 9, 35, 10, 13, 15
    T0 = 2 ** (h * (L - 1))            # 2^36
    M = 2 ** h                         # 512
    S = fc * (2 ** fh)                 # 81920
    slh_wots_count = sum(2 ** (h * (L - l)) for l in range(L))
    W = slh_wots_count * cc
    F = T0 * M * S
    N = W + F
    U = W * fpos
    W0 = T0 * M * cc
    Wu = W - W0

    sample_cmps = closed_form_sample_keys_cmps(L, h, cc, fc, fh)
    fors_getm = closed_form_fors_getm_cmps(L, h, cc, fc, fh)
    root_getm = closed_form_root_getm_cmps(L, h, cc, fc, fh)
    stack15_lb = fpos * (M * cc * M * (cc + S) * (T0 * (T0 + 1) // 2) + Wu * (F + W0))
    sign_upper_lb = 4 * M * cc * (F + W0)

    q_ud = W * (W - 1) // 2
    q_fcap = U * (U - 1) // 2
    q_fors = F * (F - 1) // 2
    q_roots = (2 ** 45) * (2 ** 45 - 1) // 2
    q_comp = slh_wots_count * (slh_wots_count - 1) // 2

    assert slh_wots_count == 35_253_226_045_952
    assert W == 1_233_862_911_608_320
    assert F == 2_882_303_761_517_117_440
    assert N == 2_883_537_624_428_725_760
    assert U == 18_507_943_674_124_800
    assert sample_cmps == 1_781_656_870_979_779_604_792_407_290_037_758
    assert fors_getm == 4_155_612_197_668_207_450_869_347_521_994_424_320
    assert root_getm == 51_672_994_229_762_605_064_960
    assert stack15_lb == 26_736_271_154_549_679_444_581_205_147_648_000
    assert sign_upper_lb == 206_691_804_178_243_439_820_800

    print(f"Pinned commit: {PINNED_COMMIT}")
    print(f"Small-parameter literal simulation control: PASSED (exact match)")
    print(f"Schedule sizes: slh_wots_count={slh_wots_count} (2^{math.log2(slh_wots_count):.2f}), "
          f"W={W} (2^{math.log2(W):.2f}), F={F} (2^{math.log2(F):.2f}), N={N} (2^{math.log2(N):.2f}), "
          f"ud_fcap={U} (2^{math.log2(U):.2f})")
    print(f"slh_sample_keys (ALL 22 non-OpenPRE stateless reductions at GEN): {sample_cmps} (2^{math.log2(sample_cmps):.2f}) setm cmps")
    print(f"keys_stack m=15 (ud_final/chain_pre/chain_tcr at GEN): >= {stack15_lb} (2^{math.log2(stack15_lb):.2f}) setm cmps")
    print(f"slh_fors_leaf_univ (fors_leaf_tcr at GEN): {fors_getm} (2^{math.log2(fors_getm):.2f}) getm cmps")
    print(f"slh_model_root (GEN): {root_getm} (2^{math.log2(root_getm):.2f}) getm cmps")
    print(f"slh_model_sign (per SIGN, layers 1..4 alone): >= {sign_upper_lb} (2^{math.log2(sign_upper_lb):.2f}) getm cmps")
    print(f"Pre-reveal list/fmap ops (t \\notin tws, rcons, setm tgts):")
    print(f"  sl_compress: {q_comp} (2^{math.log2(q_comp):.2f})")
    print(f"  fors_roots:  {q_roots} (2^{math.log2(q_roots):.2f})")
    print(f"  sl_ud leg:   {q_ud} (2^{math.log2(q_ud):.2f})")
    print(f"  ud_final/chain_pre/chain_tcr: {q_fcap} (2^{math.log2(q_fcap):.2f})")
    print(f"  fors_leaf_tcr: {q_fors} (2^{math.log2(q_fors):.2f})")
    print("ALL CHECKS PASSED.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
