#!/usr/bin/env python3
"""Reproducible verification for FND-157371 against SHRINCS/libshrincs@8d3798fe.

Verifies pinned Rocq definitions and computes exact GEN/SIGN operation counts for
fxmss_R_prf and fxmss_R_prf_msg in shrincs_fxmss_correct_and_secure:
- proof/internal/ssprove/rom/prf_adaptive.v (adaptive coupling & bound)
- proof/internal/ssprove/fxmss/prf/reduction.v (shrincs_fxmss_prf_gen, shrincs_fxmss_prf_msg_gen, shrincs_fxmss_prf_msg_sign)
- proof/internal/ssprove/fxmss/games.v (G_forge_sampledkey SIGN, shrincs_fxmss_sample_keys)
- proof/internal/ssprove/fxmss/scheme.v (shrincs_fxmss_node, shrincs_fxmss_sign)
- proof/internal/ssprove/lib/games/prf_memo.v (R_prf_memo sorted-list chMap)
- proof/games.v (PRF_game FQUERY linear seq membership & rcons)
- proof/theorem.v (shrincs_fxmss_correct_and_secure L94-127, shrincs_prfs_rom_bound L304-316)
"""
import argparse
import math
import os
import sys


def read_file(root: str, rel: str) -> str:
    with open(os.path.join(root, rel), encoding="utf-8") as f:
        return f.read()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True, help="Path to SHRINCS/libshrincs@8d3798fe checkout")
    args = ap.parse_args()

    prf_adapt = read_file(args.root, "proof/internal/ssprove/rom/prf_adaptive.v")
    assert "Lemma prf_adaptive_couple" in prf_adapt
    assert "Lemma prf_adaptive_bound" in prf_adapt
    assert "completed_couple" in prf_adapt
    assert "completed_good_bound" in prf_adapt

    red = read_file(args.root, "proof/internal/ssprove/fxmss/prf/reduction.v")
    assert "Fixpoint shrincs_fxmss_prf_derive_leaf" in red
    assert "Fixpoint shrincs_fxmss_prf_derive_table" in red
    assert "ret (setm kt a xs)" in red
    assert "shrincs_fxmss_prf_pin" in red
    assert "shrincs_fxmss_prf_derive_table pp setup.1.1 (uint U8 setup.1.2)" in red
    assert "shrincs_fxmss_node shrincs_fxmss_sha256 keys (uint U64 0) (uint U8 255)" in red
    assert "shrincs_fxmss_sample_keys shrincs_fxmss_sha256 (shrincs_fxmss_schedule setup.1)" in red
    assert "shrincs_fxmss_sign shrincs_fxmss_sha256 md keys a.2 a.1 pp" in red
    assert "Definition R_prf Q bit : nom_package :=" in red
    assert "Definition R_prf_msg Q bit : nom_package :=" in red

    scheme = read_file(args.root, "proof/internal/ssprove/fxmss/scheme.v")
    assert "Fixpoint shrincs_fxmss_node_at" in scheme
    assert "Definition shrincs_fxmss_sign" in scheme
    assert "shrincs_fxmss_node keys (wrepr U64 sibling_index) (uint U8 sibling_height)" in scheme
    assert "(range 0 leaf_depth)" in scheme

    fgames = read_file(args.root, "proof/internal/ssprove/fxmss/games.v")
    assert "Fixpoint shrincs_fxmss_sample_keys" in fgames
    assert "ret (setm kt a xs)" in fgames
    assert "match shrincs_fxmss_sign P md keys a.2 a.1 pp" in fgames

    pmemo = read_file(args.root, "proof/internal/ssprove/lib/games/prf_memo.v")
    assert "Definition R_prf_memo" in pmemo
    assert "#put prf_memo_tab_loc := setm tab m y ;;" in pmemo

    games = read_file(args.root, "proof/games.v")
    assert "#assert (m \\notin ms) ;;" in games
    assert "#put prf_qs_loc := rcons ms m ;;" in games

    thm = read_file(args.root, "proof/theorem.v")
    assert "(up to about 2^72 evaluations)" in thm
    assert "AdvOf (PRF_game shrincs_khf_prf (2 ^ 64 * wots_c_chain_count).+1)" in thm
    assert "AdvOf (PRF_game shrincs_khf_prf_msg q_s.+1)" in thm
    assert "Theorem shrincs_prfs_rom_bound" in thm

    # Exact operation counts for legal balanced tree_depth = 64
    d = 64
    leaves = 2 ** d
    chains = 32
    w_minus_1 = 15

    fqueries_gen = leaves * chains + 1  # 2^69 + 1
    assert fqueries_gen == 2**69 + 1

    # Linear membership / rcons comparisons inside PRF_game.FQUERY and R_prf_memo setm:
    seq_comparisons_prf_game = fqueries_gen * (fqueries_gen - 1) // 2
    fmap_steps_kt = leaves * (leaves - 1) // 2

    # Per-leaf WOTS+C pubkey generation: 32 * 15 = 480 F + 1 T_sf = 481 Th calls
    th_per_leaf = chains * w_minus_1 + 1
    assert th_per_leaf == 481

    # Full tree at GEN (shrincs_fxmss_node on root height 255, depth 64):
    th_gen = leaves * th_per_leaf + (leaves - 1)
    assert th_gen == 482 * 2**64 - 1

    # Per-SIGN authentication path (shrincs_fxmss_sign folds j = 0..63):
    # Sibling j has height j -> 2^j leaves and (2^j - 1) internal nodes.
    auth_leaves = sum(2**j for j in range(d))
    auth_internal = sum(2**j - 1 for j in range(d))
    assert auth_leaves == 2**64 - 1
    assert auth_internal == 2**64 - 1 - d
    th_per_sign_auth = auth_leaves * th_per_leaf + auth_internal
    assert th_per_sign_auth == 482 * (2**64 - 1) - 64

    # Control: honest stateful FXMSS with cached/amortized tree or minimal signing needs O(1) PRF queries per leaf signed
    # and O(481) leaf hashes per leaf (no 2^64-leaf rebuild per SIGN).
    # Total Th calls over q_s signatures (GEN + q_s * SIGN auth-path alone, excluding leaf grind/sign):
    for q_s in (0, 1, 2**32, 2**64):
        total_th = th_gen + q_s * th_per_sign_auth
        print(f"q_s={q_s:>20d} -> total_Th >= {total_th} (2^{math.log2(total_th):.4f})")

    print(f"fxmss_R_prf GEN FQUERY calls        : {fqueries_gen} (2^{math.log2(fqueries_gen):.4f})")
    print(f"PRF_game seq membership comparisons : ~2^{math.log2(seq_comparisons_prf_game):.4f}")
    print(f"kt sorted-list fmap setm steps      : ~2^{math.log2(fmap_steps_kt):.4f}")
    print(f"GEN shrincs_fxmss_node Th calls     : {th_gen} (2^{math.log2(th_gen):.4f})")
    print(f"Per-SIGN auth-path Th calls         : {th_per_sign_auth} (2^{math.log2(th_per_sign_auth):.4f})")
    print("ALL CHECKS PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
