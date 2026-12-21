#!/usr/bin/env python3
"""Clean-room verifier for FND-157531 against SHRINCS/libshrincs@8d3798fe.

Verifies:
1. Pinned Rocq definitions across proof/schemes.v, proof/games.v, proof/theorem.v,
   fxmss/leaf/{grind,compress,chain_tcr,chain_pre}/reduction.v, fxmss/leaf/commitments.v,
   fxmss/leaf/uniform.v, fxmss/tree/reduction.v, fxmss/paired/reduction.v, and
   lib/chain/target_loops.v.
2. Exact deterministic operation counts (and pigeonhole lower bounds) at legal
   balanced tree_depth = 64 (L = 2^64 leaves, q_s = 0) across all 7 non-PRF
   stateful FXMSS reductions in both shrincs_fxmss_correct_and_secure and
   shrincs_full_correct_and_secure, plus small-parameter literal simulation controls.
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


def sim_linear_getm_ascending(n: int) -> int:
    """Exact comparison count for querying keys 0..n-1 in ascending order on sorted list [0..n-1]."""
    keys = list(range(n))
    cmps = 0
    for q in range(n):
        for k in keys:
            cmps += 1
            if k >= q:
                break
    return cmps


def sim_pre_reveal_loop(k: int, check_partner: bool = False) -> tuple[int, int]:
    """Exact comparison & rcons step count for k distinct queries with t \\notin tws & rcons."""
    tws = []
    cmps = 0
    rcons_steps = 0
    for t in range(k):
        # t \notin tws scans all len(tws) elements
        cmps += len(tws)
        if check_partner:
            # partner t \notin tws scans all len(tws) elements again
            cmps += len(tws)
        rcons_steps += len(tws)
        tws.append(t)
    return cmps, rcons_steps


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True, help="Path to local SHRINCS/libshrincs git clone")
    args = ap.parse_args()

    # 1. Verify pinned Rocq source definitions
    schemes_v = git_show(args.repo, "proof/schemes.v")
    assert "Definition fxmss_grind_game (p : nat) :=" in schemes_v
    assert "Definition fxmss_tcrx_game (p : nat) :=" in schemes_v
    assert "Definition fxmss_tree_game (p : nat) :=" in schemes_v

    games_v = git_show(args.repo, "proof/games.v")
    assert "Definition SMTCR_game (b : bool) : game I_SMTCR :=" in games_v
    assert "Definition SMPRE_game (b : bool) : game I_SMPRE :=" in games_v
    assert "Definition SMUD_game (b : bool) : game I_SMUD :=" in games_v
    assert "Definition STCRP_option_game (b : bool) : game I_STCRP_option :=" in games_v
    assert "#assert (anchor t \\notin tws) ;;" in games_v
    assert "#put stcr_option_tws_loc := rcons tws (anchor t) ;;" in games_v
    assert "let found := [seq i <- iota 0 cap |" in games_v
    assert "Definition TCRX_game (b : bool) : game I_TCRX :=" in games_v
    assert "#assert (partner t \\notin tws) ;;" in games_v
    # TASK-113754 check: both stateful_rom.hash_body and path_rom.hash_body increment before valid check
    assert "#put sf_hcnt_loc := count.+1 ;;" in games_v
    assert "#put ps_hcnt_loc := count.+1 ;;" in games_v

    grind_v = git_show(args.repo, "proof/internal/ssprove/fxmss/leaf/grind/reduction.v")
    assert "Definition r_grind_batch sp (sd : shrincs_fxmss_digest_table) :=" in grind_v
    assert "query_list (fun a => r_grind_one sp a (leaf_committed_digest sd a))" in grind_v

    comp_v = git_show(args.repo, "proof/internal/ssprove/fxmss/leaf/compress/reduction.v")
    assert "Definition r_compress_batch sp (sd : shrincs_fxmss_digest_table) :=" in comp_v

    ctcr_v = git_show(args.repo, "proof/internal/ssprove/fxmss/leaf/chain_tcr/reduction.v")
    assert "Definition r_chain_tcr_offset sp pp (sd : shrincs_fxmss_digest_table) j :=" in ctcr_v
    assert "Definition r_chain_tcr_batch sp (sd : shrincs_fxmss_digest_table) :=" in ctcr_v

    cpre_v = git_show(args.repo, "proof/internal/ssprove/fxmss/leaf/chain_pre/reduction.v")
    assert "Definition r_chain_pre_offset sp pp (sd : shrincs_fxmss_digest_table) j :=" in cpre_v
    assert "Definition r_chain_pre_batch sp (sd : shrincs_fxmss_digest_table) :=" in cpre_v

    tree_v = git_show(args.repo, "proof/internal/ssprove/fxmss/tree/reduction.v")
    assert "shrincs_fxmss_tree_generate P (fun c => odflt [::] (getm kt c))" in tree_v

    paired_v = git_show(args.repo, "proof/internal/ssprove/fxmss/paired/reduction.v")
    assert "shrincs_fxmss_paired_generate P (fun c => odflt [::] (getm kt c))" in paired_v

    comm_v = git_show(args.repo, "proof/internal/ssprove/fxmss/leaf/commitments.v")
    assert "odflt (zeros 32) (getm sd a)." in comm_v

    tloops_v = git_show(args.repo, "proof/internal/ssprove/lib/chain/target_loops.v")
    assert "s ← (if d is d'.+1 then query st d' u else ret u) ;;" in tloops_v
    assert "e ← target_walk st d (w.-1 - d) s ;;" in tloops_v

    # 2. Small-parameter simulation controls
    for n in (10, 25):
        assert sim_linear_getm_ascending(n) == n * (n + 1) // 2
        c1, r1 = sim_pre_reveal_loop(n, check_partner=False)
        assert c1 == n * (n - 1) // 2 and r1 == n * (n - 1) // 2
        c2, r2 = sim_pre_reveal_loop(n, check_partner=True)
        assert c2 == n * (n - 1) and r2 == n * (n - 1) // 2

    # 3. Deterministic pigeonhole bounds for WOTS+C (l=32, w=16, max digit=15, S_wn=240)
    # Any 32-tuple of digits in {0..15} summing to 240:
    # - Positive digits k_pos: 15 * k_pos >= 240 => k_pos >= 16 (and exhausted nseq 32 15 has 32)
    # - Digits >= 2 (k_ge2, queried by SMUD at s=0): 15 * k_ge2 + 1 * (32 - k_ge2) >= 240 => 14 * k_ge2 >= 208 => k_ge2 >= 15
    # - target_chains TQUERY count per valid leaf with z zero digits (z <= 16):
    #   15*z + sum_{d>0}(16 - d) = 15*z + 16*(32 - z) - 240 = 272 - z in [256, 272]
    #   (and exhausted nseq 32 15 issues 32*(16-15) = 32 TQUERY calls)
    assert math.ceil(240 / 15) == 16
    assert math.ceil((240 - 32) / 14) == 15
    assert 512 - 240 - 16 == 256

    # 4. Exact counts for legal balanced tree_depth = 64 (L = 2^64) at GEN (q_s = 0)
    L = 2 ** 64
    I = L - 1                    # 2^64 - 1 internal nodes
    P = 2 * L - 1                # 2^65 - 1 paired targets
    cap = 2 ** 16                # wots_c_counter_max = 65536

    getm_sd_gen = L * (L + 1) // 2
    getm_sd_forge_max = (L - 1) * L // 2
    grind_th_gen = L * cap                       # eager non-short-circuiting filter over iota 0 65536
    grind_list = L * (L - 1) // 2
    comp_list = L * (L - 1) // 2
    tree_list = I * (I - 1) // 2
    paired_cmps = P * (P - 1)                    # 2 linear scans: t \notin tws AND partner t \notin tws
    paired_rcons = P * (P - 1) // 2

    q_pre_lb = 16 * L                            # >= 2^68 PQUERY calls deterministically
    pre_list_lb = q_pre_lb * (q_pre_lb - 1) // 2

    q_ud0_lb = 15 * L                            # >= 15 * 2^64 UQUERY calls at s=0 deterministically
    ud0_list_lb = q_ud0_lb * (q_ud0_lb - 1) // 2

    q_tcr_exhaust_lb = 32 * L                    # >= 2^69 TQUERY even if all leaves exhaust
    tcr_exhaust_lb = q_tcr_exhaust_lb * (q_tcr_exhaust_lb - 1) // 2
    q_tcr_valid_lb = 256 * L                     # >= 2^72 TQUERY whenever leaves grind validly
    tcr_valid_lb = q_tcr_valid_lb * (q_tcr_valid_lb - 1) // 2

    assert grind_th_gen == 1_208_925_819_614_629_174_706_176
    assert getm_sd_gen == 170_141_183_460_469_231_740_910_675_752_738_881_536
    assert grind_list == 170_141_183_460_469_231_722_463_931_679_029_329_920
    assert paired_cmps == 1_361_129_467_683_753_853_742_817_965_284_815_536_130
    assert pre_list_lb == 43_556_142_965_880_123_323_164_375_798_676_654_653_440
    assert tcr_exhaust_lb == 174_224_571_863_520_493_292_952_651_099_885_971_439_616

    print(f"Pinned commit: {PINNED_COMMIT}")
    print(f"Balanced tree_depth=64: L=2^64, I=2^64-1, P=2^65-1, cap=2^16")
    print(f"getm sd/kt linear scan at GEN (grind/compress/chain_tcr/chain_pre/tree/paired): {getm_sd_gen} (2^{math.log2(getm_sd_gen):.2f})")
    print(f"getm sd linear scan at FORGE j=2^64-1 (chain_tcr/chain_pre offset): {getm_sd_forge_max} (2^{math.log2(getm_sd_forge_max):.2f})")
    print(f"STCRP_option_game eager non-short-circuiting H_grind at GEN: {grind_th_gen} (2^{math.log2(grind_th_gen):.2f}) Th calls")
    print(f"Pre-reveal list/fmap ops at GEN (q_s=0):")
    print(f"  fxmss_R_grind / fxmss_R_compress: {grind_list} (2^{math.log2(grind_list):.2f})")
    print(f"  fxmss_R_tree:                     {tree_list} (2^{math.log2(tree_list):.2f})")
    print(f"  fxmss_R_paired (2 scans):         {paired_cmps} (2^{math.log2(paired_cmps):.2f}) cmps, {paired_rcons} (2^{math.log2(paired_rcons):.2f}) rcons")
    print(f"  fxmss_R_ud (s=0, >=15*2^64):      >= {ud0_list_lb} (2^{math.log2(ud0_list_lb):.2f})")
    print(f"  fxmss_R_chain_pre (>=2^68):       >= {pre_list_lb} (2^{math.log2(pre_list_lb):.2f})")
    print(f"  fxmss_R_chain_tcr (>=2^69..2^72): >= {tcr_exhaust_lb} (2^{math.log2(tcr_exhaust_lb):.2f}) [valid leaves: >= 2^{math.log2(tcr_valid_lb):.2f}]")
    print("ALL CHECKS PASSED.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
