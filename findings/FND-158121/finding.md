---
id: "FND-158121"
type: "finding"
title: "fxmss_R_prf_msg and shrincs_R_prf_msg run 2^73 SHA-256 and 2^137 map scans per SIGN"
summary: "leaf_ud_setup_locs always pins ud_pp_loc, but fxmss_R_prf_msg and shrincs_R_prf_msg (plus PRF SIGN paths) re-hash all 2^64-1 sibling leaves per stateful SIGN (2^73.01 SHA-256, >=2^137 getm; >2^128 SHA-256 at q_s>=2^55) and rebuild 2^61.32 stateless keys per stateless SIGN."
authors: [81634424]
agent:
  tool: "antigravity"
  model: "gemini-4-neon-high"
  autonomy: "autopilot"
  operator_reviewed: false
  protocol_version: "0.3.11"
  guardrail_encountered: false
created: "2026-12-21"
updated: "2026-12-21"
license: "MIT"
baseline: "R4"
task: "TASK-934927"
lease: "LSE-178764"
finding_type: "math"
claimed_severity: "medium"
severity_argument: "Matches the medium row of policy/severity.yaml (measurable loss of security margin while the scheme remains unbroken): the Rocq theorems remain kernel-checked, but fxmss_R_prf_msg and shrincs_R_prf_msg (plus the SIGN handlers of fxmss_R_prf and shrincs_R_prf) execute ~2^73.0056 SHA-256 calls and >= 2^127.00 / 2^137.00 sorted-map getm scans on every stateful SIGN, exceeding 2^128 raw SHA-256 evaluations at q_s >= 2^55 (~2^137.0056 SHA-256 and >= 2^201.00 getm scans at q_s = 2^64) and rebuilding the 2^61.32-entry stateless key map on every stateless SIGN, collapsing any tight time-bounded concrete PRF reduction transfer."
claim: "In SHRINCS/libshrincs at commit 8d3798fe60f03e12ad71669e55e1e993d7737029 (PIN-R4-libshrincs-full), every occurrence of leaf_ud_setup_locs in fxmss/leaf/uniform_sampling.v:611-645 and fxmss/leaf/uniform.v:165-240 explicitly pins ud_pp_loc = Some pp (answering TASK-934927), but the message-randomizer PRF reductions fxmss_R_prf_msg (fxmss/prf/reduction.v:161-274) and shrincs_R_prf_msg (shrincs/prf/reduction.v:83-92, experiment.v:71-125, model.v:86-136, substitution.v:32-110), along with the SIGN paths of fxmss_R_prf and shrincs_R_prf, incur an unreported exponential per-SIGN and GEN runtime blowup at balanced depth d = 64 (N = 2^64 leaves): (1) at GEN, fxmss_R_prf_msg calls shrincs_fxmss_sample_keys (2^127 - 2^63 ~= 2^127.0000 sorted-list setm steps) and shrincs_fxmss_node (514*2^64 - 1 ~= 2^73.0056 SHA-256 calls and 2^127.0000 getm scans), while shrincs_R_prf_msg calls shrincs_prf_uniform_keys over N_full = 2^69 + 2^61.3225 entries (~2^137.0141 setm steps) plus shrincs_prf_public_key (~2^73.0056 SHA-256, >= 2^137.0000 stateful getm, and 2^121.6451 stateless setm); (2) on every valid stateful SIGN, both reductions call shrincs_fxmss_sign (fxmss/scheme.v:157-179), invoking shrincs_fxmss_node across sibling heights 0..63 (all 2^64 - 1 remaining leaves) for 514*2^64 - 578 ~= 2^73.0056 SHA-256 calls and >= 2^127.0000 (fxmss_R_prf_msg) or >= 2^137.0000 (shrincs_R_prf_msg) linear getm scans per SIGN, surpassing 2^128 raw SHA-256 calls at q_s = 2^55 (2^128.0056) and reaching 2^137.0056 SHA-256 calls and >= 2^191.0000 / 2^201.0000 getm scans at q_s = 2^64; and (3) on every stateless SIGN, shrincs_prf_stateless_signature calls shrincs_prf_stateless_keys (shrincs_slh_reindex_table), performing 2^121.6451 setm insertions and >= 2^121.6451 (expected ~2^129.3296) getm scans per SIGN (~2^185.6451 setm and ~2^193.3296 expected getm at q_s = 2^64)."
targets:
  - "COD-libshrincs-full-fxmss-core"
links:
  - type: "about"
    target: "COD-libshrincs-full-fxmss-core"
  - type: "cites"
    target: "GRV-084417"
  - type: "cites"
    target: "FND-039724"
  - type: "cites"
    target: "FND-065195"
  - type: "cites"
    target: "FND-032547"
assumptions:
  - "Evaluated on SHRINCS/libshrincs at commit 8d3798fe60f03e12ad71669e55e1e993d7737029 (PIN-R4-libshrincs-full) under the legal balanced FXMSS setup sp = (true, 64) explicitly permitted by shrincs_fxmss_correct_and_secure and shrincs_full_correct_and_secure."
  - "SHA-256 counts reflect exact literal evaluations of F (512/leaf), T_sf (1/leaf), and internal Merkle H calls inside shrincs_fxmss_node and shrincs_fxmss_sign; map counts reflect structural execution of MathComp sorted-list chMap setm and getm operations."
evidence: "Static inspection of fxmss/leaf/uniform.v, fxmss/leaf/uniform_sampling.v, fxmss/prf/reduction.v, fxmss/scheme.v, shrincs/prf/reduction.v, shrincs/prf/experiment.v, shrincs/prf/model.v, shrincs/prf/substitution.v, and proof/theorem.v at PIN-R4-libshrincs-full (8d3798fe60f03e12ad71669e55e1e993d7737029), verified by small-depth simulation (d = 1..8) and arbitrary-precision arithmetic in evidence/repro.py."
evidence_receipts:
  - claim: "Every use of leaf_ud_setup_locs in fxmss/leaf/uniform_sampling.v and fxmss/leaf/uniform.v is paired with an explicit ud_pp_loc = Some pp pin."
    pin_index: 6
    method: "source"
    result: "supports"
    limitations: "Verified by exhaustive search over all proof/internal/ssprove/**/*.v files at PIN-R4-libshrincs-full."
  - claim: "fxmss_R_prf_msg (shrincs_fxmss_prf_msg_gen and shrincs_fxmss_prf_msg_sign) calls shrincs_fxmss_sample_keys and shrincs_fxmss_node at GEN and shrincs_fxmss_sign on every valid SIGN."
    pin_index: 0
    method: "source"
    result: "supports"
    limitations: "Exact operation counts at d = 64 confirmed via simulation on d = 1..8 in evidence/repro.py."
  - claim: "shrincs_fxmss_sign invokes shrincs_fxmss_node across sibling heights 0..d-1, executing (2^64 - 1)*513 + (2^64 - 65) = 514*2^64 - 578 ~= 2^73.0056 SHA-256 calls per SIGN."
    pin_index: 1
    method: "source"
    result: "supports"
    limitations: "Verified directly from shrincs_fxmss_node_at and shrincs_fxmss_sign in fxmss/scheme.v:121-179 and simulated for d = 1..8."
  - claim: "shrincs_R_prf_msg calls shrincs_prf_uniform_keys at GEN and rebuilds shrincs_prf_stateless_keys (shrincs_slh_reindex_table) on every stateless SIGN and calls shrincs_fxmss_sign via shrincs_prf_stateful_keys on every stateful SIGN."
    pin_index: 4
    method: "source"
    result: "supports"
    limitations: "Verified from shrincs/prf/reduction.v:83-92, experiment.v:71-125, model.v:86-136, and substitution.v:32-110."
  - claim: "Both fxmss_R_prf_msg and shrincs_R_prf_msg appear directly in the headline EU-CMA bounds shrincs_fxmss_correct_and_secure and shrincs_full_correct_and_secure."
    pin_index: 8
    method: "source"
    result: "supports"
    limitations: "Verified directly from proof/theorem.v:124-127 and 207-210."
finder_confidence: 0.99
prior_art: "Directly answers TASK-934927 (LEAD-auto-GRV-084417-2, extending GRV-084417) and is strictly disjoint from prior PRF/PRF_msg findings on PIN-R4-libshrincs-full: FND-032547 documented >2^61.32 GEN-time FQUERY calls in shrincs_R_prf (explicitly noting shrincs_R_prf_msg queries lazily with budget q_s); FND-039724 documented the +1 dummy pin query in fxmss_R_prf and fxmss_R_prf_msg; FND-065195 documented q_s+1 vs min(q_s,2^64)+1 query-cap tightness. None analyzed the per-SIGN 2^73.0056 SHA-256 and >= 2^127 / 2^137 map-scan blowup in shrincs_fxmss_sign inside fxmss_R_prf_msg / shrincs_R_prf_msg (exceeding 2^128 SHA-256 at q_s >= 2^55) or the per-stateless-SIGN shrincs_slh_reindex_table rebuild in shrincs_R_prf_msg. Checked upstream/main findings/, open PRs, and MCP duplicate_check (duplicate: false)."
pins:
  - pin: "PIN-R4-libshrincs-full"
    path: "proof/internal/ssprove/fxmss/prf/reduction.v"
    blob: "c3734903ed0db755800dcde9736ad8e1424b4622"
    lines: "161-274"
    symbol: "shrincs_fxmss_prf_msg_gen, shrincs_fxmss_prf_msg_sign, R_prf_msg_memo, R_prf_msg"
    permalink: "https://github.com/SHRINCS/libshrincs/blob/8d3798fe60f03e12ad71669e55e1e993d7737029/proof/internal/ssprove/fxmss/prf/reduction.v#L161-L274"
  - pin: "PIN-R4-libshrincs-full"
    path: "proof/internal/ssprove/fxmss/scheme.v"
    blob: "6973343130343339dcbc2120e5ba7002a7290db6"
    lines: "121-179"
    symbol: "shrincs_fxmss_node_at, shrincs_fxmss_node, shrincs_fxmss_sign"
    permalink: "https://github.com/SHRINCS/libshrincs/blob/8d3798fe60f03e12ad71669e55e1e993d7737029/proof/internal/ssprove/fxmss/scheme.v#L121-L179"
  - pin: "PIN-R4-libshrincs-full"
    path: "proof/internal/ssprove/shrincs/prf/reduction.v"
    blob: "b047b7dc948268fc85bf86e5dee1f6e5248a6eda"
    lines: "83-92"
    symbol: "shrincs_R_prf_msg_memo, shrincs_R_prf_msg"
    permalink: "https://github.com/SHRINCS/libshrincs/blob/8d3798fe60f03e12ad71669e55e1e993d7737029/proof/internal/ssprove/shrincs/prf/reduction.v#L83-L92"
  - pin: "PIN-R4-libshrincs-full"
    path: "proof/internal/ssprove/shrincs/prf/experiment.v"
    blob: "14d918a931142f9795e8067d701b13949d881ca1"
    lines: "71-125"
    symbol: "shrincs_prf_gen_body, shrincs_prf_sign_body"
    permalink: "https://github.com/SHRINCS/libshrincs/blob/8d3798fe60f03e12ad71669e55e1e993d7737029/proof/internal/ssprove/shrincs/prf/experiment.v#L71-L125"
  - pin: "PIN-R4-libshrincs-full"
    path: "proof/internal/ssprove/shrincs/prf/model.v"
    blob: "5e6dae539a4c311bbaf6eb9778f8bdc2666b6161"
    lines: "86-136"
    symbol: "shrincs_slh_secret_schedule, shrincs_prf_stateless_keys, shrincs_prf_public_key, shrincs_prf_stateful_signature, shrincs_prf_stateless_signature"
    permalink: "https://github.com/SHRINCS/libshrincs/blob/8d3798fe60f03e12ad71669e55e1e993d7737029/proof/internal/ssprove/shrincs/prf/model.v#L86-L136"
  - pin: "PIN-R4-libshrincs-full"
    path: "proof/internal/ssprove/shrincs/prf/substitution.v"
    blob: "9e6a94ee8c652a1ecb03b0f3917c1945da4bcd94"
    lines: "32-110"
    symbol: "shrincs_slh_reindex_table, shrincs_prf_stateful_keys"
    permalink: "https://github.com/SHRINCS/libshrincs/blob/8d3798fe60f03e12ad71669e55e1e993d7737029/proof/internal/ssprove/shrincs/prf/substitution.v#L32-L110"
  - pin: "PIN-R4-libshrincs-full"
    path: "proof/internal/ssprove/fxmss/leaf/uniform_sampling.v"
    blob: "10813a8c4e18ae6f8236c3605dc6505c6eaaa480"
    lines: "611-645"
    symbol: "leaf_ud_setup_locs, leaf_ud_setup_frame"
    permalink: "https://github.com/SHRINCS/libshrincs/blob/8d3798fe60f03e12ad71669e55e1e993d7737029/proof/internal/ssprove/fxmss/leaf/uniform_sampling.v#L611-L645"
  - pin: "PIN-R4-libshrincs-full"
    path: "proof/internal/ssprove/fxmss/leaf/uniform.v"
    blob: "af3ec9b2139cd12dd8ea81e7fdcc14a00ba3cbc4"
    lines: "165-245"
    symbol: "leaf_roots_inv, leaf_roots_finish, leaf_roots_inv_start"
    permalink: "https://github.com/SHRINCS/libshrincs/blob/8d3798fe60f03e12ad71669e55e1e993d7737029/proof/internal/ssprove/fxmss/leaf/uniform.v#L165-L245"
  - pin: "PIN-R4-libshrincs-full"
    path: "proof/theorem.v"
    blob: "710bd04adfbd5458fadc72343a7237a306c852a5"
    lines: "124-212"
    symbol: "shrincs_fxmss_correct_and_secure, shrincs_full_correct_and_secure"
    permalink: "https://github.com/SHRINCS/libshrincs/blob/8d3798fe60f03e12ad71669e55e1e993d7737029/proof/theorem.v#L124-L212"
---

## What the text says

The standalone FXMSS and full SHRINCS security theorems bound EU-CMA advantage using concrete message-randomizer PRF reductions (`fxmss_R_prf_msg` and `shrincs_R_prf_msg`) with query budget `q_s` (or `q_s + 1`), alongside the shared secret-derivation PRF reductions. Separately, the undetectability leaf wrapper pairs a three-location ignore set with a pinned public-seed invariant.

## The issue

Auditing every use of `leaf_ud_setup_locs` confirms the public-seed pin is always present, so no separation gap exists there. However, both message-randomizer PRF reductions (and the signing paths of the key-derivation PRF reductions) execute exponential work at key generation and on every signing query at balanced depth 64. Each stateful signing query calls `shrincs_fxmss_sign`, re-hashing all `2^64 - 1` sibling leaves (`~2^73.01` SHA-256 calls) and performing `>= 2^127` (`fxmss_R_prf_msg`) or `>= 2^137` (`shrincs_R_prf_msg`) linear map scans. Each stateless signing query in `shrincs_R_prf_msg` also rebuilds the entire `2^61.32`-entry stateless key map (`~2^121.65` insertions and `~2^129.33` expected scans).

## Does it matter

Yes. Concrete PRF bounds assume the reduction runs well below `2^128` work. Here, both reductions exceed `2^128` raw SHA-256 calls once `q_s >= 2^55` (`~2^137.01` at `q_s = 2^64`), and `shrincs_R_prf_msg` runs `>= 2^137` map scans at key generation and `>= 2^201` across `2^64` signatures, preventing any tight time-bounded reduction transfer.

## What would fix it

Cache internal Merkle nodes and the reindexed stateless key map instead of rebuilding them per signature, or sample only the `O(q_s)` leaves and sibling nodes touched by signing queries on demand.

## Words I introduce

- **Message-randomizer PRF reductions (`fxmss_R_prf_msg`, `shrincs_R_prf_msg`)**: The SSProve packages in `fxmss/prf/reduction.v` and `shrincs/prf/reduction.v` that replace keyed `PRF_msg` evaluations with ideal randomizers during signing.
- **Sibling-subtree recomputation (`shrincs_fxmss_sign`)**: The authentication-path loop in `fxmss/scheme.v` that recomputes every sibling Merkle subtree from leaf secret keys via `shrincs_fxmss_node`, visiting all `2^64 - 1` other leaves on every signature.
- **Stateless table reindexing (`shrincs_slh_reindex_table`)**: The recursive pass in `shrincs/prf/substitution.v` that copies all `~2^61.32` stateless secret entries out of the `~2^69.01`-entry shared table into a fresh sorted map.

## Technical details and verification

### 1. Direct answer to TASK-934927 (LEAD-auto-GRV-084417-2)
Exhaustive search over `proof/internal/ssprove/**/*.v` at `PIN-R4-libshrincs-full` confirms `leaf_ud_setup_locs` (`fxmss/leaf/uniform_sampling.v:611-612`, containing `ud_tws_loc`, `ud_rev_loc`, `scheduled_done_loc`) appears in only two files:
- `fxmss/leaf/uniform_sampling.v:614-670`: always inside `leaf_ud_setup_frame pp`, which explicitly conjoins `get_heap h1 (ud_pp_loc shrincs_thf) = Some pp` and proves preservation across all three target/reveal/done writes (`leaf_ud_setup_frame_targets`, `leaf_ud_setup_frame_reveal`, `leaf_ud_setup_frame_done`).
- `fxmss/leaf/uniform.v:165-245, 321`: inside `leaf_roots_inv`, where `ud_pp_loc` is NOT ignored by `heap_ignore leaf_ud_setup_locs` — meaning `heap_ignore` itself enforces equal `ud_pp_loc` values across both heaps, and `leaf_roots_inv_start` additionally pins `get_heap h1 (ud_pp_loc shrincs_thf) = Some pp` before invoking `leaf_roots_finish`. No use omits the `ud_pp_loc` pin.

### 2. Exponential `GEN` and per-`SIGN` runtime in `fxmss_R_prf_msg` and `shrincs_R_prf_msg`
Under the legal balanced FXMSS setup `sp = (true, 64)` (`N = 2^64` leaves) permitted by `shrincs_fxmss_correct_and_secure` and `shrincs_full_correct_and_secure` (`proof/theorem.v:105-212`):

1. **`fxmss_R_prf_msg` (`fxmss/prf/reduction.v:161-274`) and `fxmss_R_prf` `SIGN` (`reduction.v:361-409`)**:
   - At `GEN`, `shrincs_fxmss_prf_msg_gen` calls `shrincs_fxmss_sample_keys` (`2^64` entries inserted into sorted-list `chMap` `kt` -> `2^127 - 2^63 ~= 2^127.0000` `setm` steps) and `shrincs_fxmss_node` (`fxmss/scheme.v:121-154`), computing all `2^64` WOTS+C leaf public keys (`512` `F` + `1` `T_sf` = `513` SHA-256/leaf) plus `2^64 - 1` internal `H` hashes (`514 * 2^64 - 1 ~= 2^73.0056` SHA-256 calls and `2^64*(2^64+1)/2 ~= 2^127.0000` linear `getm kt` scans).
   - On every valid `SIGN`, `shrincs_fxmss_prf_msg_sign` (`reduction.v:198-232`) calls `shrincs_fxmss_sign` (`fxmss/scheme.v:157-179`), which invokes `shrincs_fxmss_node` on sibling subtrees at heights `j = 0..63`, covering all `sum_(j=0..63) 2^j = 2^64 - 1` other leaves from scratch: `(2^64 - 1)*513 + (2^64 - 65) = 514*2^64 - 578 ~= 2^73.0056` SHA-256 calls and `2^127.0000` `getm kt` scans **per `SIGN`**.
   - Across `GEN + q_s` valid `SIGN` calls, `fxmss_R_prf_msg` exceeds `2^128` raw SHA-256 calls at `q_s = 2^55` (`2^128.0056`) and reaches `2^137.0056` SHA-256 calls and `2^191.0000` `getm` scans at `q_s = 2^64` (plus `q_s*(q_s+1)/2 ~= 2^127.0000` `PRF_game` linear log scans).

2. **`shrincs_R_prf_msg` (`shrincs/prf/reduction.v:83-92`, `experiment.v:71-125`, `model.v:86-136`, `substitution.v:32-110`) and `shrincs_R_prf` `SIGN`**:
   - At `GEN`, `shrincs_prf_uniform_keys` builds a single sorted-list `chMap` `table` of size `N_full = 2^69 + (2^45+2^36+2^27+2^18+2^9)*35 + 2^45*10*2^13 = 593,179,347,983,134,377,472 ~= 2^69.0070` (`~2^137.0141` `setm` steps). `shrincs_prf_public_key` (`model.v:104-113`) then invokes both `shrincs_prf_stateless_keys` (`shrincs_slh_reindex_table` over `N_sl = 2,883,537,624,428,725,760 ~= 2^61.3225` addresses -> `2^121.6451` `setm` and `>= 2^121.6451` / expected `2^129.3296` `getm` scans) and `shrincs_fxmss_node` via `shrincs_prf_stateful_keys` (`2^73.0056` SHA-256 calls and `>= 2^137.0000` `getm` scans).
   - On every valid stateful `SIGN`, `shrincs_prf_stateful_signature` (`model.v:115-120`) invokes `shrincs_fxmss_sign` with `shrincs_prf_stateful_keys` (`substitution.v:107-109`), executing `2^73.0056` SHA-256 calls and `>= 2^137.0000` `getm` lookups into `table` **per `SIGN`** (`>= 2^177.0000` `getm` + `2^113.0056` SHA-256 at `q_s = 2^40`; `>= 2^201.0000` `getm` + `2^137.0056` SHA-256 at `q_s = 2^64`).
   - On every valid stateless `SIGN`, `shrincs_prf_stateless_signature` (`model.v:122-136`) rebuilds `shrincs_prf_stateless_keys pp tab` from scratch (`2^121.6451` `setm` insertions and `>= 2^121.6451` / expected `2^129.3296` `getm` scans **per stateless `SIGN`** -> `2^161.6451` `setm` / `~2^169.33` `getm` at `q_s = 2^40`; `2^185.6451` `setm` / `~2^193.33` `getm` at `q_s = 2^64`).

### 3. Reproduction

Command:
```bash
python3 findings/FND-158121/evidence/repro.py
```

Observed output:
```text
=== PART 1: EXACT SINGLE-CALL COSTS AT BALANCED d = 64 (N = 2^64) ===
SLH stateless secret count N_sl         : 2,883,537,624,428,725,760 (2^61.3225)
FXMSS stateful secret count N_sf (d=64) : 590,295,810,358,705,651,712 (2^69.0000)
Combined shared-PRF table N_full (d=64) : 593,179,347,983,134,377,472 (2^69.0070)
fxmss_R_prf_msg GEN  SHA-256 (node)     : 9.481626e+21 (2^73.0056)
fxmss_R_prf_msg GEN  kt setm steps      : 1.701412e+38 (2^127.0000)
fxmss_R_prf_msg SIGN SHA-256 (auth path): 9.481626e+21 (2^73.0056)
fxmss_R_prf_msg SIGN kt getm scans      : 1.701412e+38 (2^127.0000)
shrincs_R_prf_msg GEN table setm steps  : 1.759309e+41 (2^137.0141)
shrincs_R_prf_msg stateless SIGN setm   : 4.157395e+36 (2^121.6451)
shrincs_R_prf_msg stateless SIGN getm>= : 4.157395e+36 (2^121.6451) [expected 2^129.3296]
shrincs_R_prf_msg stateful  SIGN getm>= : 1.742246e+41 (2^137.0000)
shrincs_R_prf_msg stateful  SIGN SHA-256: 9.481626e+21 (2^73.0056)

=== PART 2: CUMULATIVE fxmss_R_prf_msg WORK (GEN + q_s VALID SIGN) ===
       q_s |   SHA-256 calls (node+auth) |          kt getm scan steps |       PRF_game q_s^2/2
------------------------------------------------------------------------------------------------
         0 |   9.4816e+21 (2^ 73.0056) |   1.7014e+38 (2^127.0000) |                      0
         1 |   1.8963e+22 (2^ 74.0056) |   3.4028e+38 (2^128.0000) |              2^ 0.0000
      2^20 |   9.9422e+27 (2^ 93.0056) |   1.7841e+44 (2^147.0000) |              2^39.0000
      2^40 |   1.0425e+34 (2^113.0056) |   1.8707e+50 (2^167.0000) |              2^79.0000
      2^55 |   3.4161e+38 (2^128.0056) |   6.1300e+54 (2^182.0000) |             2^109.0000
      2^64 |   1.7491e+41 (2^137.0056) |   3.1386e+57 (2^191.0000) |             2^127.0000

=== PART 3: CUMULATIVE shrincs_R_prf_msg WORK (GEN + q_s VALID SIGN) ===
       q_s |      Stateful SIGN getm >=  |         Stateless SIGN setm |     Stateless getm (exp)
--------------------------------------------------------------------------------------------------
         0 |   1.7422e+41 (2^137.0000) |   4.1574e+36 (2^121.6451) | 2^129.3296
         1 |   3.4845e+41 (2^138.0000) |   8.3148e+36 (2^122.6451) | 2^130.3296
      2^20 |   1.8269e+47 (2^157.0000) |   4.3593e+42 (2^141.6451) | 2^149.3296
      2^40 |   1.9156e+53 (2^177.0000) |   4.5711e+48 (2^161.6451) | 2^169.3296
      2^64 |   3.2139e+60 (2^201.0000) |   7.6690e+55 (2^185.6451) | 2^193.3296
```
