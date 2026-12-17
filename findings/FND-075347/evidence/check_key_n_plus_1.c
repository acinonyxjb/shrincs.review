#include <stdio.h>
#include <string.h>
#include <wolfssl/options.h>
#include <wolfssl/wolfcrypt/ecc.h>
#include <wolfssl/wolfcrypt/integer.h>

static void bytes(unsigned char *out, const char *s) {
    size_t i;
    for (i = 0; i < strlen(s) / 2; i++) {
        unsigned int v;
        sscanf(s + 2 * i, "%2x", &v);
        out[i] = (unsigned char)v;
    }
}

int main(void) {
    const char *qh =
        "0400c6858e06b70404e9cd9e3ecb662395b4429c648139053fb521f828af606b4d3dbaa14b5e77efe75928fe1dc127a2ffa8de3348b3c1856a429bf97e7e31c2e5bd66"
        "011839296a789a3bc0045c8a5fb42c7d1bd998f54449579b446817afbd17273e662c97ee72995ef42640c550b9013fad0761353c7086a272c24088be94769fd16650";
    /* P-521 group order n plus one. This is a 521-bit scalar. */
    const char *kh =
        "01fffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffa"
        "51868783bf2f966b7fcc0148f709a5d03bb5c9b8899c47aebb6fb71e9138640a";
    unsigned char q[133], k[66];
    ecc_key key;
    int ret;

    bytes(q, qh);
    bytes(k, kh);
    ret = wc_ecc_init(&key);
    if (ret != 0) return 2;
    ret = wc_ecc_import_x963_ex(q, sizeof(q), &key, ECC_SECP521R1);
    printf("import=%d\n", ret);
    if (ret != 0) return 3;

    /* Deliberately populate the public ecc_key structure directly. Ordinary
     * private-key import APIs perform their own range check and are not the
     * subject of this reproducer. */
    ret = mp_read_unsigned_bin(key.k, k, sizeof(k));
    printf("set_k=%d\n", ret);
    key.type = ECC_PRIVATEKEY;
    ret = wc_ecc_check_key(&key);
    printf("check_n_plus_1=%d expected=%d\n", ret, ECC_PRIV_KEY_E);

    /* Equivalent in-range scalar control: [1]G is the same public key. */
    mp_set(key.k, 1);
    ret = wc_ecc_check_key(&key);
    printf("check_one=%d\n", ret);

    wc_ecc_free(&key);
    return 0;
}
