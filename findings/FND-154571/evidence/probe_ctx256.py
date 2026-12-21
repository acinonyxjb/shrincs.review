#!/usr/bin/env python3
"""Standalone probe for ctx length 255/256 across shrincs_sign, shrincs_verify,
slh_dsa_sign, and slh_dsa_verify in SHRINCS/shrincs-bip (commit aba7b302)."""

import os
import subprocess
import sys

BIP_DIR = sys.argv[1] if len(sys.argv) > 1 else "/tmp/src-cache/shrincs-bip"

PROBE_CODE = r"""
import sys
sys.path.insert(0, sys.argv[1])
import impl.shrincs as S

mode = "python3 -O (optimized)" if not __debug__ else "python3 (normal)"
print(f"=== Mode: {mode} ===")

seed = bytes(range(48))
kp = S.shrincs_keygen(seed, bytes([S.FXMSS_SHAPE_UNBALANCED, 3]))
assert not isinstance(kp, S.Err), kp
sk, pk = kp
sk_seed, sk_prf, pk_seed, sl_root, sf_root = sk[0:16], sk[16:32], sk[32:48], sk[48:64], sk[66:82]

ctx255 = b"A" * 255
ctx256 = b"A" * 256
msg = b"hello"

sig_sf_255 = S.shrincs_sign(msg, ctx255, sk, 0, None)
sig_sl_255 = S.shrincs_sign(msg, ctx255, sk, None, None)
assert not isinstance(sig_sf_255, S.Err) and not isinstance(sig_sl_255, S.Err)

print("ctx=255 shrincs_verify(sf):", S.shrincs_verify(msg, sig_sf_255, ctx255, pk))
print("ctx=255 shrincs_verify(sl):", S.shrincs_verify(msg, sig_sl_255, ctx255, pk))
print("ctx=255 slh_dsa_verify(sl):", S.slh_dsa_verify(sf_root + msg, sig_sl_255[1:], ctx255, pk_seed, sl_root))

print("ctx=256 shrincs_sign(sf):", S.shrincs_sign(msg, ctx256, sk, 0, None))
print("ctx=256 shrincs_sign(sl):", S.shrincs_sign(msg, ctx256, sk, None, None))
print("ctx=256 shrincs_verify(sf):", S.shrincs_verify(msg, sig_sf_255, ctx256, pk))
print("ctx=256 shrincs_verify(sl):", S.shrincs_verify(msg, sig_sl_255, ctx256, pk))

for label, fn in [
    ("slh_dsa_sign(ctx=256)", lambda: S.slh_dsa_sign(msg, ctx256, sk_seed, sk_prf, pk_seed, sl_root, None)),
    ("slh_dsa_verify(ctx=256, valid_sl_sig)", lambda: S.slh_dsa_verify(sf_root + msg, sig_sl_255[1:], ctx256, pk_seed, sl_root)),
    ("slh_dsa_verify(ctx=256, empty_sig)", lambda: S.slh_dsa_verify(msg, b"", ctx256, pk_seed, sl_root)),
]:
    try:
        res = fn()
        print(f"{label}: returned {res!r}")
    except Exception as exc:
        print(f"{label}: raised {type(exc).__name__}: {exc}")
"""

def main() -> None:
    for flags in ([], ["-O"]):
        proc = subprocess.run(
            [sys.executable, *flags, "-c", PROBE_CODE, BIP_DIR],
            check=True,
            capture_output=True,
            text=True,
        )
        print(proc.stdout, end="")

    # Inspect tools/gen_test_vectors.py fixture contexts
    sys.path.insert(0, BIP_DIR)
    import tools.gen_test_vectors as G
    ctxs = [len(v.ctx) for v in G.SIGNATURES_VALID_TEST_VEC_INPUTS]
    print(f"=== gen_test_vectors.py ===")
    print(f"valid_signature_fixtures={len(ctxs)}, ctx_lengths={ctxs}, negative_vector_tables=0")

if __name__ == "__main__":
    main()
