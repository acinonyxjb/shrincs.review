#!/usr/bin/env python3
"""Reproduce FND-152935: fors_pubkey_from_sig and fors_sign omit length checks.

Loads pinned SHRINCS/shrincs-bip impl/shrincs.py (commit aba7b302, blob
414ed01cf03ab909cc4c3e1e248b890a33d9b04b), verifies its Git blob SHA-1, and
demonstrates on direct calls that:
  1. fors_sign and fors_pubkey_from_sig collide 1-byte, 17-byte, and 19-byte
     message digests to byte-identical 2,240-byte signatures and identical
     16-byte FORS public keys because base_2b zero-pads short inputs and
     ignores trailing bytes past 130 bits.
  2. fors_pubkey_from_sig recovers the exact valid FORS public key on a
     2,244-byte oversized signature and silently hashes empty/truncated slices
     on 0-byte and 2,239-byte signatures without raising an error.
"""
import argparse
import hashlib
import importlib.util
import os
import tempfile
import urllib.request

PINNED_URL = (
    "https://raw.githubusercontent.com/SHRINCS/shrincs-bip/"
    "aba7b302fbd97059a52f06c3feb2acde9d3f56e0/impl/shrincs.py"
)
EXPECTED_BLOB = "414ed01cf03ab909cc4c3e1e248b890a33d9b04b"


def git_blob_sha1(data: bytes) -> str:
    return hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()


def load_impl(path: str | None):
    tmp = None
    if path is None:
        fd, tmp = tempfile.mkstemp(suffix="_shrincs.py")
        os.close(fd)
        urllib.request.urlretrieve(PINNED_URL, tmp)
        path = tmp
    with open(path, "rb") as f:
        blob = git_blob_sha1(f.read())
    assert blob == EXPECTED_BLOB, f"blob mismatch: {blob} != {EXPECTED_BLOB}"
    spec = importlib.util.spec_from_file_location("shrincs_pinned", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    if tmp and os.path.exists(tmp):
        os.remove(tmp)
    return mod, blob


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--impl", default=None)
    args = ap.parse_args()

    s, blob = load_impl(args.impl)
    sk_seed = bytes(range(16))
    pk_seed = bytes(range(16, 32))
    md17 = b"\xab" + b"\x00" * 16
    md1 = b"\xab"
    md19 = md17 + b"\xff\xff"

    fsig17 = s.fors_sign(md17, sk_seed, pk_seed, 0, 0, 0)
    fsig1 = s.fors_sign(md1, sk_seed, pk_seed, 0, 0, 0)
    fsig19 = s.fors_sign(md19, sk_seed, pk_seed, 0, 0, 0)
    pk17 = s.fors_pubkey_from_sig(fsig17, md17, pk_seed, 0, 0, 0)

    print(f"blob={blob}")
    print(f"FORS_SIGNATURE_SIZE={s.FORS_SIGNATURE_SIZE} FORS_DIGEST_SIZE={s.FORS_DIGEST_SIZE} len(fsig17)={len(fsig17)}")
    print(f"fsig_17B_equals_1B={fsig17 == fsig1}")
    print(f"fsig_17B_equals_19B={fsig17 == fsig19}")
    print(f"pk_valid_2240B_equals_oversized_2244B={pk17 == s.fors_pubkey_from_sig(fsig17 + b'\xde\xad\xbe\xef', md17, pk_seed, 0, 0, 0)}")
    print(f"pk_valid_2240B_equals_short_1B_md={pk17 == s.fors_pubkey_from_sig(fsig17, md1, pk_seed, 0, 0, 0)}")
    print(f"pk_valid_2240B_equals_over_19B_md={pk17 == s.fors_pubkey_from_sig(fsig17, md19, pk_seed, 0, 0, 0)}")
    print(f"pk_empty_0B_sig={s.fors_pubkey_from_sig(b'', md17, pk_seed, 0, 0, 0).hex()}")
    print(f"pk_short_2239B_sig={s.fors_pubkey_from_sig(fsig17[:2239], md17, pk_seed, 0, 0, 0).hex()}")


if __name__ == "__main__":
    main()
