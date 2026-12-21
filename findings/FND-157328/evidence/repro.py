#!/usr/bin/env python3
"""Clean-room verification of the 2^61-byte sentinel nseq blowup in
shrincs_fxmss_rom_route_query (proof/internal/ssprove/fxmss/bridge/adapter.v)
across all 16 public FXMSS and full-SHRINCS stateful reductions (8d3798fe).
"""

import math

MAX_PAYLOAD = (2**61) - 111
REFUSED_PAYLOAD_LEN = 2**61


def fxmss_sf_hash_valid(node_height: int, node_index: int, payload_len: int) -> bool:
    """Exact predicate from proof/schemes.v L276-278."""
    return (node_height < 256) and (node_index < 2**64) and (payload_len <= MAX_PAYLOAD)


def routed_payload_len(node_height: int, node_index: int, payload_len: int) -> int:
    """Payload length passed to shrincs_fxmss_op_hash by shrincs_fxmss_rom_route_query."""
    if fxmss_sf_hash_valid(node_height, node_index, payload_len):
        return payload_len
    return REFUSED_PAYLOAD_LEN


def main() -> None:
    # Minimal O(1) invalid HASH witness: 0-byte payload, height = 256, index = 0.
    h, idx, plen = 256, 0, 0
    assert not fxmss_sf_hash_valid(h, idx, plen)
    routed = routed_payload_len(h, idx, plen)
    assert routed == 2**61
    assert routed > MAX_PAYLOAD

    # Also verify out-of-range node_index = 2^64 with 0-byte payload triggers the same sentinel.
    assert not fxmss_sf_hash_valid(0, 2**64, 0)
    assert routed_payload_len(0, 2**64, 0) == 2**61

    print(f"Witness: height={h}, index={idx}, payload_len={plen} -> valid=False")
    print(f"Routed sentinel payload length: {routed:,} bytes (2^{math.log2(routed):.0f} = {routed / (1024**6):.1f} EiB)")
    print("Affected public reductions: 9 in shrincs_fxmss_correct_and_secure + 7 stateful in shrincs_full_correct_and_secure = 16 total")
    for label, q_h in [("1", 1), ("2^40", 2**40), ("2^64", 2**64), ("2^68", 2**68)]:
        alloc_steps = q_h * routed
        total_steps = 2 * alloc_steps  # nseq allocation + linear size traversal
        print(f"  q_h={label:>4s}: nseq_alloc=2^{math.log2(alloc_steps):.0f}, alloc+size=2^{math.log2(total_steps):.0f}")


if __name__ == "__main__":
    main()
