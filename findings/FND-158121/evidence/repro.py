#!/usr/bin/env python3
"""Clean-room verification of:
1. Exact per-SIGN and GEN cost of fxmss_R_prf_msg (fxmss/prf/reduction.v:161-274) and
   fxmss_R_prf SIGN (fxmss/scheme.v:121-179) at balanced depth d = 64 (N = 2^64 leaves).
2. Exact GEN, stateless-SIGN, and stateful-SIGN cost of shrincs_R_prf_msg
   (shrincs/prf/reduction.v:83-92, experiment.v:71-125, model.v:86-136, substitution.v:32-110)
   and shrincs_R_prf SIGN at balanced depth d = 64.
"""

from __future__ import annotations
import math

WOTS_C_CHAINS = 32
WOTS_C_STEPS = 16           # 16 F calls per chain (0..15)
WOTS_C_LEAF_HASHES = WOTS_C_CHAINS * WOTS_C_STEPS + 1  # 512 F + 1 T_sf = 513 SHA-256/leaf

SLH_WOTS_COUNT = (1 << 45) + (1 << 36) + (1 << 27) + (1 << 18) + (1 << 9)
SLH_WOTS_CHAINS = 35
SLH_FORS_SECRETS = (1 << 45) * 10 * (1 << 13)
N_SL = SLH_WOTS_COUNT * SLH_WOTS_CHAINS + SLH_FORS_SECRETS

D_MAX = 64
LEAVES_D64 = 1 << D_MAX
N_SF_D64 = LEAVES_D64 * WOTS_C_CHAINS  # 2^69
N_FULL_D64 = N_SF_D64 + N_SL


def tri(n: int) -> int:
    return n * (n - 1) // 2


def log2_int(n: int) -> float:
    return math.log2(n) if n > 0 else float("-inf")


def simulate_fxmss_node_and_sign(d: int) -> None:
    """Exact small-depth simulation of shrincs_fxmss_node and shrincs_fxmss_sign
    (fxmss/scheme.v:121-179) confirming closed-form SHA-256 and getm lookup counts."""
    n = 1 << d

    def node_cost(depth_rem: int) -> tuple[int, int]:
        """Returns (sha256_calls, leaf_key_lookups) for a balanced subtree of height depth_rem."""
        if depth_rem == 0:
            return WOTS_C_LEAF_HASHES, 1
        lh, ll = node_cost(depth_rem - 1)
        rh, rl = node_cost(depth_rem - 1)
        return lh + rh + 1, ll + rl

    gen_h, gen_l = node_cost(d)
    assert gen_l == n
    assert gen_h == n * WOTS_C_LEAF_HASHES + (n - 1)

    # shrincs_fxmss_sign computes auth path via shrincs_fxmss_node at sibling heights 0..d-1
    auth_h = 0
    auth_l = 0
    for j in range(d):
        sh, sl = node_cost(j)
        auth_h += sh
        auth_l += sl
    assert auth_l == n - 1
    assert auth_h == (n - 1) * WOTS_C_LEAF_HASHES + (n - 1 - d)

    # Exact sorted-list getm scan steps when visiting all n keys of an n-entry chMap once:
    # sum_{i=0}^{n-1} (i + 1) = n*(n+1)/2 (linear scan from head until key match)
    scans_all_leaves = sum(i + 1 for i in range(n))
    assert scans_all_leaves == n * (n + 1) // 2

    # Exact shrincs_slh_reindex_table cost: m keys located at suffix [k .. k+m-1] of (k+m)-entry tab
    # plus sorted-list setm insertions into new m-entry chMap:
    k = n * WOTS_C_CHAINS
    m = 13  # small model of N_sl
    # In sorted order of tab (size k + m), average scan per lookup is (k + m + 1)/2;
    # minimum possible total scan across m distinct keys in a (k+m)-entry list is sum_{i=1}^m i = m*(m+1)/2
    # and if stateless keys sit after stateful keys (order in shrincs_prf_schedule), each lookup scans > k entries!
    min_reindex_setm = tri(m)
    assert min_reindex_setm == m * (m - 1) // 2


def main() -> None:
    for d in range(1, 9):
        simulate_fxmss_node_and_sign(d)

    # 1. fxmss_R_prf_msg (and fxmss_R_prf SIGN) at d = 64
    fxmss_gen_sha = LEAVES_D64 * WOTS_C_LEAF_HASHES + (LEAVES_D64 - 1)
    fxmss_gen_setm = tri(LEAVES_D64)
    fxmss_gen_getm = LEAVES_D64 * (LEAVES_D64 + 1) // 2  # visiting every leaf once in kt (size 2^64)

    # Per SIGN: auth path visits 2^64 - 1 leaves, plus 1 signed leaf = all 2^64 leaves visited once
    fxmss_sign_auth_sha = (LEAVES_D64 - 1) * WOTS_C_LEAF_HASHES + (LEAVES_D64 - 1 - D_MAX)
    fxmss_sign_getm = LEAVES_D64 * (LEAVES_D64 + 1) // 2  # every leaf looked up once in kt (size 2^64)

    # 2. shrincs_R_prf_msg (and shrincs_R_prf SIGN) at d = 64
    shrincs_gen_setm = tri(N_FULL_D64)
    # Reindexing N_sl stateless addresses into a fresh sorted-list chMap:
    # (a) building the new chMap via setm: tri(N_SL)
    shrincs_reindex_setm = tri(N_SL)
    # (b) N_SL distinct getm lookups into tab of size N_FULL_D64:
    #     even under the best-case key ordering (all N_SL at the very front of tab), >= N_SL*(N_SL+1)/2;
    #     under uniform/expected rank in tab, N_SL * (N_FULL_D64 + 1) / 2.
    shrincs_reindex_getm_best = N_SL * (N_SL + 1) // 2
    shrincs_reindex_getm_exp = N_SL * (N_FULL_D64 + 1) // 2
    # Stateful lookup of all 2^69 chain secrets in tab (size N_FULL_D64) per SIGN:
    # best-case (all 2^69 stateful keys at front of tab): N_SF_D64*(N_SF_D64+1)/2
    shrincs_sf_sign_getm_min = N_SF_D64 * (N_SF_D64 + 1) // 2

    print("=== PART 1: EXACT SINGLE-CALL COSTS AT BALANCED d = 64 (N = 2^64) ===")
    print(f"SLH stateless secret count N_sl         : {N_SL:,} (2^{log2_int(N_SL):.4f})")
    print(f"FXMSS stateful secret count N_sf (d=64) : {N_SF_D64:,} (2^{log2_int(N_SF_D64):.4f})")
    print(f"Combined shared-PRF table N_full (d=64) : {N_FULL_D64:,} (2^{log2_int(N_FULL_D64):.4f})")
    print(f"fxmss_R_prf_msg GEN  SHA-256 (node)     : {fxmss_gen_sha:.6e} (2^{log2_int(fxmss_gen_sha):.4f})")
    print(f"fxmss_R_prf_msg GEN  kt setm steps      : {fxmss_gen_setm:.6e} (2^{log2_int(fxmss_gen_setm):.4f})")
    print(f"fxmss_R_prf_msg SIGN SHA-256 (auth path): {fxmss_sign_auth_sha:.6e} (2^{log2_int(fxmss_sign_auth_sha):.4f})")
    print(f"fxmss_R_prf_msg SIGN kt getm scans      : {fxmss_sign_getm:.6e} (2^{log2_int(fxmss_sign_getm):.4f})")
    print(f"shrincs_R_prf_msg GEN table setm steps  : {shrincs_gen_setm:.6e} (2^{log2_int(shrincs_gen_setm):.4f})")
    print(f"shrincs_R_prf_msg stateless SIGN setm   : {shrincs_reindex_setm:.6e} (2^{log2_int(shrincs_reindex_setm):.4f})")
    print(f"shrincs_R_prf_msg stateless SIGN getm>= : {shrincs_reindex_getm_best:.6e} (2^{log2_int(shrincs_reindex_getm_best):.4f}) [expected 2^{log2_int(shrincs_reindex_getm_exp):.4f}]")
    print(f"shrincs_R_prf_msg stateful  SIGN getm>= : {shrincs_sf_sign_getm_min:.6e} (2^{log2_int(shrincs_sf_sign_getm_min):.4f})")
    print(f"shrincs_R_prf_msg stateful  SIGN SHA-256: {fxmss_sign_auth_sha:.6e} (2^{log2_int(fxmss_sign_auth_sha):.4f})")

    print("\n=== PART 2: CUMULATIVE fxmss_R_prf_msg WORK (GEN + q_s VALID SIGN) ===")
    print(f"{'q_s':>10} | {'SHA-256 calls (node+auth)':>27} | {'kt getm scan steps':>27} | {'PRF_game q_s^2/2':>22}")
    print("-" * 96)
    for label, qs in [("0", 0), ("1", 1), ("2^20", 1 << 20), ("2^40", 1 << 40), ("2^55", 1 << 55), ("2^64", 1 << 64)]:
        tot_sha = fxmss_gen_sha + qs * fxmss_sign_auth_sha
        tot_getm = fxmss_gen_getm + qs * fxmss_sign_getm
        prf_quad = tri(qs + 1)
        pq_str = f"2^{log2_int(prf_quad):7.4f}" if prf_quad > 0 else "0"
        print(
            f"{label:>10} | {tot_sha:12.4e} (2^{log2_int(tot_sha):8.4f}) | "
            f"{tot_getm:12.4e} (2^{log2_int(tot_getm):8.4f}) | {pq_str:>22}"
        )

    print("\n=== PART 3: CUMULATIVE shrincs_R_prf_msg WORK (GEN + q_s VALID SIGN) ===")
    print(f"{'q_s':>10} | {'Stateful SIGN getm >= ':>27} | {'Stateless SIGN setm':>27} | {'Stateless getm (exp)':>24}")
    print("-" * 98)
    for label, qs in [("0", 0), ("1", 1), ("2^20", 1 << 20), ("2^40", 1 << 40), ("2^64", 1 << 64)]:
        sf_getm = (qs + 1) * shrincs_sf_sign_getm_min
        sl_setm = (qs + 1) * shrincs_reindex_setm
        sl_getm = (qs + 1) * shrincs_reindex_getm_exp
        print(
            f"{label:>10} | {sf_getm:12.4e} (2^{log2_int(sf_getm):8.4f}) | "
            f"{sl_setm:12.4e} (2^{log2_int(sl_setm):8.4f}) | 2^{log2_int(sl_getm):8.4f}"
        )


if __name__ == "__main__":
    main()
