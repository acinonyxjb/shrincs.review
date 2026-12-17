"""Reproducer: EllipticCurvePublicNumbers.public_key() accepts SECP521R1 coordinates >= p.

Self-contained (only needs the `cryptography` package under test). Exit code 1 = behaviour reproduced
(an out-of-range coordinate was accepted), 0 = all out-of-range coordinates rejected.
"""
import sys
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives import hashes

P = 2**521 - 1  # SECP521R1 field prime
C = ec.SECP521R1()
sk = ec.derive_private_key(0x1234567890ABCDEF, C)
canon = sk.public_key().public_numbers()
x, y = canon.x, canon.y

# Contrast: the SEC 1 encoded-point path rejects the same out-of-range x.
try:
    ec.EllipticCurvePublicKey.from_encoded_point(C, b"\x04" + (x + P).to_bytes(66, "big") + y.to_bytes(66, "big"))
    print("from_encoded_point(x+p): accepted")
except ValueError as e:
    print("from_encoded_point(x+p): rejected (%s)" % e)

sig = sk.sign(b"message", ec.ECDSA(hashes.SHA512()))
reproduced = False
for label, (xx, yy) in {"x+p": (x + P, y), "y+p": (x, y + P), "x+2p": (x + 2 * P, y)}.items():
    nums = ec.EllipticCurvePublicNumbers(xx, yy, C)
    try:
        key = nums.public_key()
    except ValueError as e:
        print("%s: rejected (%s)" % (label, e))
        continue
    reproduced = True
    rt = key.public_numbers()
    key.verify(sig, b"message", ec.ECDSA(hashes.SHA512()))  # raises if not the same key
    print("%s: ACCEPTED; public_numbers() round-trip equals input: %s; equals canonical: %s; verifies signature of original key: yes"
          % (label, rt == nums, rt == canon))
    try:
        ec.EllipticCurvePrivateNumbers(sk.private_numbers().private_value, nums).private_key()
        print("   EllipticCurvePrivateNumbers(d, %s).private_key(): ACCEPTED" % label)
    except ValueError as e:
        print("   EllipticCurvePrivateNumbers(d, %s).private_key(): rejected (%s)" % (label, e))
sys.exit(1 if reproduced else 0)
