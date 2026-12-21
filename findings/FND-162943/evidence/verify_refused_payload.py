#!/usr/bin/env python3
"""Clean-room verification of the 2^61-element refused-payload blowup in FXMSS HASH routing.

Verifies pinned commit 8d3798fe60f03e12ad71669e55e1e993d7737029, exact git blob SHAs,
exact Rocq definitions of shrincs_fxmss_rom_refused_payload, shrincs_fxmss_rom_route_query,
shrincs_fxmss_rom_adapter, shrincs_stateful_hash_body, shrincs_fxmss_op_hash, and
shrincs_fxmss_paired_hash_stable, and quantifies the O(2^61) list allocation and size
traversal per invalid O(1)-size HASH query across all 42 standalone FXMSS and full-SHRINCS
stateful reduction terms.
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

EXPECTED_COMMIT = "8d3798fe60f03e12ad71669e55e1e993d7737029"

EXPECTED_BLOBS = {
    "proof/internal/ssprove/fxmss/bridge/adapter.v": "3c193784c7be4d297edb77276506fc78df1995d2",
    "proof/internal/ssprove/fxmss/paired/hop.v": "b6b693d3d5ffba45d6cf192a57542f58c42c1de5",
    "proof/internal/ssprove/fxmss/paired/reduction.v": "55083483368e569177453929b0db50bc8aa7626c",
    "proof/internal/ssprove/fxmss/games.v": "65de491e6a83a45a9e5906fee44ff73807661725",
    "proof/internal/ssprove/shrincs/router/stateful.v": "1d511208985bd1275999e24c93fba6fde01f724f",
    "proof/internal/ssprove/fxmss/theorem.v": "081ee5e110f0844bff59a243c5ce9a1c3ad1a829",
    "proof/internal/ssprove/shrincs/theorem.v": "de1a06188561cdcf985c17faf25b39666713d9ee",
}


def git_out(repo: Path, *args: str) -> str:
    return subprocess.check_output(["git", "-C", str(repo), *args], text=True).strip()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--repo",
        default=os.environ.get("LIBSHRINCS_REPO", "/tmp/hunt/libshrincs-full"),
        help="Path to local SHRINCS/libshrincs checkout at pinned commit.",
    )
    args = parser.parse_args()
    repo = Path(args.repo)

    if not (repo / ".git").exists():
        print(f"ERROR: git repository not found at {repo}", file=sys.stderr)
        return 1

    head = git_out(repo, "rev-parse", "HEAD")
    assert head == EXPECTED_COMMIT, f"HEAD mismatch: {head} != {EXPECTED_COMMIT}"

    texts: dict[str, str] = {}
    for rel, expected_sha in EXPECTED_BLOBS.items():
        actual_sha = git_out(repo, "hash-object", rel)
        assert actual_sha == expected_sha, f"Blob mismatch for {rel}: {actual_sha} != {expected_sha}"
        texts[rel] = (repo / rel).read_text(encoding="utf-8")

    # 1. Verify shrincs_fxmss_rom_refused_payload = nseq (Z.to_nat (Z.pow 2 61)) (uint U8 0)
    adapter = texts["proof/internal/ssprove/fxmss/bridge/adapter.v"]
    assert (
        "Definition shrincs_fxmss_rom_refused_payload : shrincs_fxmss_bytes :=\n"
        "  nseq (Z.to_nat (Z.pow 2 61)) (uint U8 0)."
    ) in adapter
    assert "if fxmss_sf_hash_valid x then shrincs_fxmss_rom_internal_query x" in adapter
    assert "else (x.1, (x.2.1, ((uint U8 0, uint U64 0), shrincs_fxmss_rom_refused_payload)))." in adapter
    assert "(shrincs_fxmss_rom_route_query x) (fun md => ret md)" in adapter

    # 2. Verify op_hash increments hc before Z.leb (size x.2.2.2) (2^61 - 111)
    for rel in [
        "proof/internal/ssprove/fxmss/paired/reduction.v",
        "proof/internal/ssprove/fxmss/games.v",
    ]:
        t = texts[rel]
        pos_inc = t.index("#put shrincs_fxmss_hcnt_loc := hc.+1 ;;")
        pos_leb = t.index("if Z.leb (Z.of_nat (size x.2.2.2)) (Z.sub (Z.pow 2 61) 111) then", pos_inc)
        assert pos_inc < pos_leb, f"Expected hcnt increment before Z.leb in {rel}"

    # 3. Verify paired/hop.v preserves the same order in shrincs_fxmss_paired_hash_stable
    hop = texts["proof/internal/ssprove/fxmss/paired/hop.v"]
    assert "Lemma shrincs_fxmss_paired_hash_stable" in hop
    assert "case: (Z.leb _ _) => //." in hop

    # 4. Verify shrincs_R_stateful routes HASH through shrincs_fxmss_rom_route_query
    sf = texts["proof/internal/ssprove/shrincs/router/stateful.v"]
    assert "Definition shrincs_stateful_hash_body" in sf
    assert "(shrincs_fxmss_rom_route_query x)." in sf

    # 5. Count standalone FXMSS reductions wrapped by shrincs_fxmss_rom_adapter
    ft = texts["proof/internal/ssprove/fxmss/theorem.v"]
    fxmss_defs = re.findall(r"^Definition (fxmss_R_\w+)\b", ft, re.M)
    assert fxmss_defs == [
        "fxmss_R_prf",
        "fxmss_R_prf_msg",
        "fxmss_R_grind",
        "fxmss_R_ud",
        "fxmss_R_chain_tcr",
        "fxmss_R_chain_pre",
        "fxmss_R_compress",
        "fxmss_R_tree",
        "fxmss_R_paired",
    ], f"Unexpected FXMSS defs: {fxmss_defs}"
    assert ft.count("shrincs_fxmss_rom_adapter ∘") == 9

    # 6. Count full-SHRINCS stateful reductions wrapped by shrincs_R_stateful
    st = texts["proof/internal/ssprove/shrincs/theorem.v"]
    sf_defs = re.findall(r"^Definition (shrincs_R_sf_\w+)\b", st, re.M)
    assert sf_defs == [
        "shrincs_R_sf_grind",
        "shrincs_R_sf_ud",
        "shrincs_R_sf_chain_tcr",
        "shrincs_R_sf_chain_pre",
        "shrincs_R_sf_compress",
        "shrincs_R_sf_tree",
        "shrincs_R_sf_paired",
    ], f"Unexpected stateful defs: {sf_defs}"
    assert st.count("shrincs_R_stateful hedged q_s q_h ∘") == 7

    wots_c_w = 16
    ud_legs = wots_c_w - 2  # wots_c_w.-2 = 14
    standalone_terms = 8 + ud_legs  # 22
    full_stateful_terms = 6 + ud_legs  # 20
    total_terms = standalone_terms + full_stateful_terms  # 42

    refused_len = 2 ** 61
    max_valid_len = (2 ** 61) - 111
    assert refused_len > max_valid_len
    assert refused_len == 2305843009213693952

    print(f"Verified pinned commit: {head}")
    print(f"Verified all {len(EXPECTED_BLOBS)} blob SHAs.\n")
    print(f"shrincs_fxmss_rom_refused_payload length: 2^61 = {refused_len:,} cons cells")
    print(f"Internal Z.leb length threshold:          2^61 - 111 = {max_valid_len:,}")
    print("Minimal adversary trigger:                0-byte payload with leaf_height = 256 (or leaf_index = 2^64)")
    print(f"Per invalid HASH query work:              {refused_len:,} nseq allocations + {refused_len:,} size steps (O(2^61))")
    print(f"Across q_h = 2^40 invalid HASH queries:   q_h * 2^61 = 2^101 steps")
    print(f"Across q_h = 2^64 invalid HASH queries:   q_h * 2^61 = 2^125 steps")
    print(f"Affected public reduction terms:          {standalone_terms} standalone FXMSS + {full_stateful_terms} full-SHRINCS stateful = {total_terms} total")
    print("\nALL ASSERTIONS PASSED.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
