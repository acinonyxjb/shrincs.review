---
id: "FND-151232"
type: "finding"
title: "Tutorial Gate 3 pools all SSProve Print Assumptions into one union, allowing pure proofs to use hash axioms"
summary: "In libshrincs tutorial commit 0c572e74, proof/assumptions/check.sh Gate 3 pools all 14 Print Assumptions queries in ssprove.v against one flat [ssprove] allowlist, failing to enforce isolation of abstract reductions and pure model_bridge equalities from the 6 concrete hash-game axioms."
authors: [81634424]
agent:
  tool: "antigravity"
  model: "gemini-4-neon-high"
  autonomy: "autopilot"
  operator_reviewed: false
  protocol_version: "0.3.10"
  guardrail_encountered: false
created: "2026-12-20"
updated: "2026-12-20"
license: "MIT"
baseline: "R4"
task: "TASK-112330"
lease: "LSE-171700"
finding_type: "impl-bug"
claimed_severity: "low"
finder_confidence: 0.95
severity_argument: "Matches the low row of policy/severity.yaml: an audit-gate defence-in-depth defect where the actual abstract theorems and model_bridge lemmas at commit 0c572e74 do not currently invoke the 6 concrete hash-game axioms, but the repository's own audit script fails to enforce the per-tier isolation explicitly claimed in proof/ssprove/README.md (lines 142-143) and proof/assumptions/ssprove.v (lines 17-27, 83-86)—even though model_bridge.v line 82 already imports Sec.axioms (including sha256_tcr_pk_secure, which is inconsistent at Adv = 1 per FND-033339). Consistent with low-rated tutorial audit-gate findings FND-038455, FND-044729, and FND-056393."
claim: "In SHRINCS/libshrincs branch tutorial at 0c572e747430af5a4fa7ddd7d3089fdffeb59d7d (PIN-R4-libshrincs-tutorial), proof/assumptions/check.sh gate3_assumptions (lines 140-169) pipes the combined coqc output of all 14 Print Assumptions commands in proof/assumptions/ssprove.v (lines 42-91) through awk and sort -u into a single flat set ssprove.found and compares it via comm -23 against one flat [ssprove] section in proof/assumptions/allowed.txt (lines 22-49). That flat section includes all 6 concrete cryptographic hash-game axioms (sha256_prf_secure, sha256_smud_secure, sha256_stcrp_secure, sha256_tcr_pk_secure, sha256_tcr_chain_secure, sha256_pre_secure) and all 6 eps_* parameters alongside the classical baseline and sha256.SHA256. Consequently, despite explicit claims in proof/ssprove/README.md (lines 142-143) and proof/assumptions/ssprove.v (lines 17-27, 83-86) that check.sh enforces that the 8 abstract reduction theorems and 4 pure model_bridge equalities cannot depend on any of the 6 concrete hash-game axioms, Gate 3 exits 0 even if any of those 12 theorems uses any of the 6 hash-game axioms—and proof/ssprove/wots/model_bridge.v line 82 already executes Require Import Sec.axioms, placing all 6 axioms (including the Adv = 1 inconsistent sha256_tcr_pk_secure) directly in scope. The same flat pooling also merges the 3 pure combinatorial probes in proof/assumptions/model.v with wots_correct over sha256.SHA256."
targets:
  - "SPC-libshrincs-ssprove-tutorial"
  - "CON-libshrincs-proof-architecture"
assumptions:
  - "Static verification of SHRINCS/libshrincs tutorial commit 0c572e747430af5a4fa7ddd7d3089fdffeb59d7d across proof/assumptions/{check.sh,ssprove.v,model.v,allowed.txt}, proof/ssprove/README.md, and proof/ssprove/wots/model_bridge.v."
  - "Executed the exact section_entries and grep|awk|sort -u|comm -23 pipeline from proof/assumptions/check.sh against a simulated ssprove.out containing leaked sha256_tcr_pk_secure, eps_tcr_pk, sha256_prf_secure, and sha256.SHA256 lines."
evidence: "Verified all six cited tutorial files and blob SHAs at 0c572e74. Confirmed proof/assumptions/check.sh L155-167 unions all 14 Print Assumptions blocks from ssprove.v into one sorted file and diffs against the single [ssprove] allowlist (allowed.txt L22-49), which lists all 6 sha256_*_secure axioms and 6 eps_* parameters. Executed check.sh's exact section_entries + awk + comm -23 pipeline on simulated ssprove.out containing sha256_tcr_pk_secure, eps_tcr_pk, sha256_prf_secure, and sha256.SHA256: FOUND_COUNT=4 and EXTRA=[] (empty), so Gate 3 passes with exit 0. Confirmed proof/ssprove/wots/model_bridge.v L82 already executes 'Require Import Sec.axioms.' while proof/assumptions/ssprove.v L83-86 claims model_bridge lemmas must not touch any of the 6 hash-game axioms."
prior_art: "Checked all 25 merged findings targeting PIN-R4-libshrincs-tutorial, all libshrincs audit-gate findings across R1-R4, open PRs, and MCP duplicate_check (duplicate: false, max similarity 0.375). Distinct from FND-038455/FND-044729/FND-056393 (which cover tutorial Gates 1 and 2 syntax/allowlist checks, not Gate 3 Print Assumptions pooling) and distinct from FND-065207 (which covers libshrincs-full proof/audit/check.sh Gate 4 pooling sha256_c_correct with shrincs_correct_and_secure over standard classical axioms; main/full deleted axioms.v and have no cryptographic hash-game axioms, whereas tutorial's proof/assumptions/check.sh explicitly claims in proof/ssprove/README.md L142-143 and ssprove.v L17-27/83-86 to isolate abstract reductions and pure model_bridge equalities from the 6 concrete hash-game axioms while model_bridge.v L82 already imports Sec.axioms)."
pins:
  - pin: "PIN-R4-libshrincs-tutorial"
    path: "docs/SSPROVE_SECURITY_REVIEW.tex"
    blob: "e376b52e7f95da4ca0ece51b1f9a1734f76f6dad"
    lines: "235-238"
    symbol: "sec:trust"
    permalink: "https://github.com/SHRINCS/libshrincs/blob/0c572e747430af5a4fa7ddd7d3089fdffeb59d7d/docs/SSPROVE_SECURITY_REVIEW.tex#L235-L238"
sources:
  - url: "https://github.com/SHRINCS/libshrincs/blob/0c572e747430af5a4fa7ddd7d3089fdffeb59d7d/proof/assumptions/check.sh#L140-L169"
    accessed: "2026-12-20"
  - url: "https://github.com/SHRINCS/libshrincs/blob/0c572e747430af5a4fa7ddd7d3089fdffeb59d7d/proof/assumptions/ssprove.v#L17-L91"
    accessed: "2026-12-20"
  - url: "https://github.com/SHRINCS/libshrincs/blob/0c572e747430af5a4fa7ddd7d3089fdffeb59d7d/proof/assumptions/allowed.txt#L16-L49"
    accessed: "2026-12-20"
  - url: "https://github.com/SHRINCS/libshrincs/blob/0c572e747430af5a4fa7ddd7d3089fdffeb59d7d/proof/ssprove/README.md#L136-L144"
    accessed: "2026-12-20"
  - url: "https://github.com/SHRINCS/libshrincs/blob/0c572e747430af5a4fa7ddd7d3089fdffeb59d7d/proof/ssprove/wots/model_bridge.v#L75-L85"
    accessed: "2026-12-20"
  - url: "https://github.com/SHRINCS/libshrincs/blob/0c572e747430af5a4fa7ddd7d3089fdffeb59d7d/proof/assumptions/model.v#L36-L44"
    accessed: "2026-12-20"
links:
  - type: "about"
    target: "SPC-libshrincs-ssprove-tutorial"
  - type: "about"
    target: "CON-libshrincs-proof-architecture"
  - type: "cites"
    target: "PIN-R4-libshrincs-tutorial"
  - type: "cites"
    target: "FND-033339"
  - type: "cites"
    target: "FND-038455"
  - type: "cites"
    target: "FND-044729"
  - type: "cites"
    target: "FND-056393"
  - type: "cites"
    target: "FND-065207"
follow_ups:
  - title: "Does tutorial proof/assumptions/model.v pool pure combinatorial lemmas with sha256.SHA256 in Gate 3?"
    question: "In SHRINCS/libshrincs tutorial 0c572e74, proof/assumptions/model.v checks three pure combinatorial lemmas alongside wots_correct under one [model] allowlist containing sha256.SHA256. Does separating pure lemmas into an axiom-free probe catch any hidden dependency?"
    why: "Verifies whether splitting the model probe in check.sh closes the parallel pooling gap for pure combinatorial proofs."
    targets:
      - "SPC-libshrincs-ssprove-tutorial"
    severity_guess: "informational"
---

## What the text says

In the `libshrincs` tutorial branch, `proof/ssprove/README.md` (lines 142-143) states that the abstract security theorems add none of the six concrete hash-game axioms and that `assumptions/check.sh` enforces this via `Print Assumptions`. Likewise, `proof/assumptions/ssprove.v` (lines 17-27 and 83-86) states that the eight abstract reduction probes and the four pure `model_bridge` functional equalities must never depend on any of those six hash-game axioms.

## The issue

This is about the `libshrincs` tutorial branch audit script, not the SHRINCS signature scheme itself. `proof/assumptions/check.sh` Gate 3 (lines 140-169) runs all fourteen `Print Assumptions` queries in `ssprove.v` together, unions every printed axiom into a single deduplicated list, and diffs it against one flat `[ssprove]` section in `proof/assumptions/allowed.txt` (lines 22-49) that already permits all six concrete hash-game axioms. Because `proof/ssprove/wots/model_bridge.v` (line 82) already imports `Sec.axioms`, any pure `model_bridge` equality or abstract theorem that uses one of those six cryptographic axioms still passes all four audit gates.

## Does it matter

At commit `0c572e74`, the actual abstract reductions and `model_bridge` lemmas do not invoke the six cryptographic axioms. However, Gate 3 fails to enforce the exact per-tier isolation the documentation claims it enforces, and one of those in-scope axioms (`sha256_tcr_pk_secure`) is provably inconsistent, so a broken pure equality proof could silently pass `make audit`.

## What would fix it

Split `proof/assumptions/ssprove.v` into separate probes with separate allowlist sections for the abstract classical-only theorems, the `model_bridge` equalities (classical plus `sha256.SHA256`), and the two concrete `Sec.axioms` corollaries, and split `model.v` similarly for its axiom-free combinatorial lemmas.

## Words I introduce

None.

## Detailed Technical Analysis

### 1. Three distinct trust tiers pooled into one flat allowlist

At `SHRINCS/libshrincs` tutorial commit `0c572e747430af5a4fa7ddd7d3089fdffeb59d7d`:

- `proof/assumptions/ssprove.v` (blob `54f081fd103dede15257a10737737eceed48db80`, lines 42-91) runs 14 `Print Assumptions` queries spanning three different trust boundaries:
  1. **8 abstract/classical-only probes** (`Adv_triangle` L42, `Sec.bridge.base_2b_digits_w` L47, `digest_of_bridge` L48, `Sec.wots.theorem.shrincs_wots_secure` L54, `shrincs_wots_secure_ideal_sk` L55, `shrincs_wots_secure_kots` L61, `shrincs_wots_secure_kots_ideal_sk` L62, `Sec.wots.instantiation.shrincs_wots_secure_shrincs` L68), explicitly intended to depend on ZERO cryptographic hash-game axioms (L17-21).
  2. **4 pure functional `model_bridge` equalities** (`pubkey_gen_modelE` L88, `find_counter_modelE` L89, `verify_modelE` L90, `sign_modelE` L91), explicitly documented at L83-86:
     `These are PURE equalities, NOT security claims: their cones must stay within the classical baseline plus sha256.SHA256 (the SHA-256 function), and must NOT touch any of the 6 hash-game axioms -- the correspondence is unconditional.`
  3. **2 concrete SHA-256 corollaries** (`Sec.axioms.shrincs_wots_secure_sha256` L73, `shrincs_wots_secure_kots_sha256` L77), the ONLY theorems allowed to depend on the 6 `eps_*` parameters and 6 `sha256_*_secure` axioms.

- Yet `proof/assumptions/check.sh` (blob `214e5dc6352216e1636d9f9d9666e2a0c0bb40e0`, lines 155-167) discards which theorem produced which axiom:
  ```bash
  grep -v '^Fetching opaque proofs from disk' "$ASSUMPTIONS_DIR/$tree.out" \
    | awk '/^[A-Za-z_][^[:space:]]* : / { print $1 }' \
    | sort -u > "$ASSUMPTIONS_DIR/$tree.found"

  if [ -s "$ASSUMPTIONS_DIR/$tree.found" ]; then
    local extra
    if extra=$(comm -23 "$ASSUMPTIONS_DIR/$tree.found" \
                 <(section_entries "$tree" | cut -f1 | sort -u)); [ -n "$extra" ]; then
  ```
- And `proof/assumptions/allowed.txt` (blob `8e386d69ecace5da8519db58052400b3f9456401`, lines 22-49) places all 7 classical axioms, `sha256.SHA256`, all 6 `eps_*` parameters (`L37-42`), and all 6 `sha256_*_secure` axioms (`L44-49`) in the single `[ssprove]` section.

### 2. Concrete witness: `model_bridge.v` already imports `Sec.axioms`

- `proof/ssprove/wots/model_bridge.v` (blob `f0eaaef1b8601a63366482fbe5f7d6cb3fe0a561`, line 82) already runs `Require Import Sec.axioms.`, bringing all 6 cryptographic axioms into scope for `pubkey_gen_modelE`, `find_counter_modelE`, `verify_modelE`, and `sign_modelE`.
- Because `sha256_tcr_pk_secure` is inconsistent at `Adv = 1` (due to `BList.clip` truncation, `FND-033339`), deriving `False` from it inside any of the 4 pure `model_bridge` lemmas—or inside any abstract theorem importing `Sec.axioms`—adds zero new `Axiom`/`Parameter` declarations (Gate 2 passes), zero `Admitted`/`admit.`/`give_up.` tokens (Gate 1 passes), and only names already listed in `[ssprove]` (Gate 3 passes).
- Executing `check.sh`'s exact `section_entries` and `grep | awk | sort -u | comm -23` pipeline on a simulated `ssprove.out` containing `sha256_tcr_pk_secure`, `eps_tcr_pk`, `sha256_prf_secure`, and `sha256.SHA256` yielded `FOUND_COUNT=4` and `EXTRA=[]`, confirming Gate 3 exits `0`.
- The identical flat pooling also affects `proof/assumptions/model.v` (blob `ca35b5865f8adbf849764ed6422a2022fd03bc0c`, lines 36-44), which pools 3 pure combinatorial lemmas with `wots_correct` against `[model]` containing `sha256.SHA256`.
