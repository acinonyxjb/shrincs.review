#!/usr/bin/env python3
"""Clean-room verification of FND-158020:
Computational and bookkeeping cost of the two OpenPRE FORS reductions
(shrincs_R_fors_dspr / slh_R_fors_dspr and shrincs_R_fors_open_tcr /
slh_R_fors_open_tcr) in SHRINCS/libshrincs (ssprove/shrincs-rom, 8d3798fe).
"""
import math


def sim_mathcomp_uniq_comparisons(seq):
    """Exact comparison count of MathComp's Fixpoint uniq s."""
    cmps = 0
    for i in range(len(seq)):
        x = seq[i]
        for j in range(i + 1, len(seq)):
            cmps += 1
            if x == seq[j]:
                return False, cmps
    return True, cmps


def sim_ascending_fmap_setm_comparisons(n):
    """Exact ordType comparison count inserting 0..n-1 into a sorted list fmap."""
    keys = []
    cmps = 0
    for k in range(n):
        pos = 0
        while pos < len(keys):
            cmps += 1
            if k <= keys[pos]:
                break
            pos += 1
        keys.insert(pos, k)
    return cmps


def sim_descending_slh_fill_comparisons(n):
    """Exact ordType comparison count of Fixpoint slh_fill on an ascending schedule.
    slh_fill recurses to the tail first, inserting keys n-1, n-2, ..., 0.
    Each non-empty insertion compares only against the current head (1 cmp).
    """
    keys = []
    cmps = 0
    for k in range(n - 1, -1, -1):
        if keys:
            cmps += 1
            assert k < keys[0]
        keys.insert(0, k)
    return cmps


def sim_rcons_cons_cells(n):
    """Exact cons cells allocated across n calls to rcons (sizes 0..n-1)."""
    return sum(i + 1 for i in range(n))


def verify_small_scale_recurrences():
    for n in (1, 2, 5, 12, 25):
        ok, u_cmps = sim_mathcomp_uniq_comparisons(list(range(n)))
        assert ok and u_cmps == n * (n - 1) // 2
        assert sim_ascending_fmap_setm_comparisons(n) == n * (n - 1) // 2
        assert sim_descending_slh_fill_comparisons(n) == max(0, n - 1)
        assert sim_rcons_cons_cells(n) == n * (n + 1) // 2


def main():
    verify_small_scale_recurrences()

    # Exact stateless SHRINCS / SLH-DSA parameters (slh/params.v, slh/fors/sim_data.v, sim_keys.v)
    h_xmss = 9
    d_layers = 5
    wots_chains = 35
    fors_k = 10
    fors_a = 13
    q_s = 2 ** 40

    fors_span = fors_k * (2 ** fors_a)                 # 81,920
    fors_instances = (2 ** 36) * (2 ** h_xmss)         # 2^45
    N = fors_instances * fors_span                     # 10 * 2^58

    assert fors_span == 81_920
    assert fors_instances == 2 ** 45
    assert N == 10 * (2 ** 58) == 2_882_303_761_517_117_440

    # WOTS schedule size (slh/fors/sim_keys.v:27-32)
    layer_trees = [2 ** (h_xmss * (d_layers - 1 - layer)) for layer in range(d_layers)]
    layer_wots_keys = [trees * (2 ** h_xmss) * wots_chains for trees in layer_trees]
    M = sum(layer_wots_keys)
    assert layer_trees == [2 ** 36, 2 ** 27, 2 ** 18, 2 ** 9, 1]
    assert M == 1_233_862_911_608_320

    # 1. GEN (q_s = 0): open_pre_dspr.R_capture OQUERY + DSPR_game/SMTCR_game DQUERY/TQUERY
    uniq_cmps = N * (N - 1) // 2
    t_notin_cmps = N * (N - 1) // 2
    rcons_cells = N * (N + 1) // 2
    setm_asc_cmps = N * (N - 1) // 2
    gen_oquery_total = uniq_cmps + t_notin_cmps + rcons_cells + setm_asc_cmps

    assert uniq_cmps == 4_153_837_486_827_862_101_383_245_182_617_518_080
    assert gen_oquery_total == 4 * uniq_cmps + N
    assert gen_oquery_total == 16_615_349_947_311_448_408_415_284_491_987_189_760

    # 2. GEN (q_s = 0): sim_gen_tail evaluates slh_model_root pp (slh_fill slh_wots_sched kW) TWICE
    # Top layer (layer = 4) has 512 * 35 = 17,920 entries at the very tail of slh_wots_sched
    layer4_keys = layer_wots_keys[4]
    prefix_before_layer4 = sum(layer_wots_keys[:4])
    assert layer4_keys == 512 * 35 == 17_920
    # Exact getm comparisons for a single layer-4 lookup at 0-based index idx is idx + 1
    single_root_getm_cmps = sum(prefix_before_layer4 + i + 1 for i in range(layer4_keys))
    double_root_getm_cmps = 2 * single_root_getm_cmps

    # 3. SIGN: 10x OOPEN -> open_pre.target_at (zip + map Some over all N elements)
    oopen_zip_map_per_sign = 10 * (2 * N)              # zip (N) + map Some (N) per OOPEN
    oopen_zip_map_qs = oopen_zip_map_per_sign * q_s

    # 4. SIGN: 10 FORS auth paths -> 10 * (2^13 - 1) = 81,910 calls to slh_sim_leaf -> nth on ys
    leaves_per_sign = fors_k * ((2 ** fors_a) - 1)
    assert leaves_per_sign == 81_910
    # Expected index for uniform I in [0, 2^45 - 1] and average within-span offset (fors_span - 1)/2
    # E[I * fors_span + i] = (N - 1) / 2
    expected_nth_per_sign = leaves_per_sign * (N - 1) // 2
    worst_nth_per_sign = leaves_per_sign * (N - fors_span)
    expected_nth_qs = expected_nth_per_sign * q_s
    worst_nth_qs = worst_nth_per_sign * q_s

    # 5. SIGN: sim_sign_body rebuilds slh_fill slh_wots_sched st.1 + 5-layer hypertree getm scans
    # Layers 1..4 (4 * 17,920 = 71,680 lookups) all lie past all layer-0 entries
    layer0_keys = layer_wots_keys[0]
    layers1to4_lookups = 4 * 512 * 35
    assert layers1to4_lookups == 71_680
    min_ht_getm_per_sign = layers1to4_lookups * layer0_keys
    # Expected total across all 5 layers (uniform leaf in layer 0 => avg index ~ layer0_keys/2)
    exp_layer0_getm = (512 * 35) * (layer0_keys // 2)
    exp_ht_getm_per_sign = exp_layer0_getm + min_ht_getm_per_sign
    exp_ht_getm_qs = exp_ht_getm_per_sign * q_s

    # Sanity bounds on base-2 exponents
    assert 121.63 < math.log2(uniq_cmps) < 121.65
    assert 123.63 < math.log2(gen_oquery_total) < 123.65
    assert 65.25 < math.log2(double_root_getm_cmps) < 65.27
    assert 65.63 < math.log2(oopen_zip_map_per_sign) < 65.65
    assert 105.63 < math.log2(oopen_zip_map_qs) < 105.65
    assert 76.63 < math.log2(expected_nth_per_sign) < 76.65
    assert 116.63 < math.log2(expected_nth_qs) < 116.65
    assert 117.63 < math.log2(worst_nth_qs) < 117.65
    assert 66.25 < math.log2(min_ht_getm_per_sign) < 66.27
    assert 66.42 < math.log2(exp_ht_getm_per_sign) < 66.44
    assert 106.42 < math.log2(exp_ht_getm_qs) < 106.44

    rows = [
        ("FORS leaf schedule N = 10 * 2^58", N),
        ("WOTS secret schedule M", M),
        ("GEN: uniq slh_fors_ts comparisons", uniq_cmps),
        ("GEN: OQUERY + DQUERY/TQUERY total ops (q_s=0)", gen_oquery_total),
        ("GEN: 2x slh_model_root layer-4 getm scans", double_root_getm_cmps),
        ("SIGN (per call): 10x OOPEN target_at zip+map", oopen_zip_map_per_sign),
        ("SIGN (q_s=2^40): 10x OOPEN target_at zip+map", oopen_zip_map_qs),
        ("SIGN (per call): 81,910x slh_sim_leaf expected nth", expected_nth_per_sign),
        ("SIGN (q_s=2^40): 81,910x slh_sim_leaf expected nth", expected_nth_qs),
        ("SIGN (q_s=2^40): 81,910x slh_sim_leaf worst nth", worst_nth_qs),
        ("SIGN (per call): hypertree expected getm scans", exp_ht_getm_per_sign),
        ("SIGN (q_s=2^40): hypertree expected getm scans", exp_ht_getm_qs),
    ]
    print("FND-158020 OpenPRE FORS reduction cost verification (ALL ASSERTIONS PASSED):")
    for label, val in rows:
        print(f"  {label:52s}: {val:>42,d}  (2^{math.log2(val):.2f})")


if __name__ == "__main__":
    main()
