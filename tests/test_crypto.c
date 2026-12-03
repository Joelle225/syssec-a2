#include "erasmus_hmac.h"
#include "erasmus_sha256.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define CHECK(condition)                                                       \
    do {                                                                       \
        if (!(condition)) {                                                    \
            fprintf(stderr, "Line %d: Check failed: %s\n", __LINE__,           \
                    #condition);                                               \
            fails++;                                                           \
        }                                                                      \
    } while (0)

int fails = 0;

static void hex_to_bytes(const char *hex, uint8_t *out, size_t len) {
    for (size_t i = 0; i < len; i++) {
        unsigned int byte;
        sscanf(hex + 2 * i, "%2x", &byte);
        out[i] = (uint8_t)byte;
    }
}

static void check_sha256(const char *name, const uint8_t *msg, size_t len,
                         const char *expected_hex) {
    uint8_t expected[ERASMUS_SHA256_DIGEST_SIZE];
    uint8_t actual[ERASMUS_SHA256_DIGEST_SIZE];
    hex_to_bytes(expected_hex, expected, sizeof(expected));

    CHECK(erasmus_sha256(msg, len, actual) == 0);
    if (memcmp(actual, expected, sizeof(expected)) != 0) {
        fprintf(stderr, "SHA-256 vector '%s' gave the wrong digest\n", name);
        fails++;
    }
}

static void check_hmac(const char *name, const uint8_t *key, size_t key_len,
                       const uint8_t *msg, size_t msg_len,
                       const char *expected_hex, size_t compare_len) {
    uint8_t expected[ERASMUS_HMAC_SHA256_SIZE];
    uint8_t actual[ERASMUS_HMAC_SHA256_SIZE];
    hex_to_bytes(expected_hex, expected, compare_len);

    CHECK(erasmus_hmac_sha256(key, key_len, msg, msg_len, actual) == 0);
    if (memcmp(actual, expected, compare_len) != 0) {
        fprintf(stderr, "HMAC vector '%s' gave the wrong output\n", name);
        fails++;
    }
}

static void test_sha256(void) {
    check_sha256(
        "empty", (const uint8_t *)"", 0,
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855");

    check_sha256(
        "abc", (const uint8_t *)"abc", 3,
        "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad");

    const char *msg448 =
        "abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq"; // 56 bytes:
                                                                    // padding
                                                                    // boundary
    check_sha256(
        "448-bit", (const uint8_t *)msg448, strlen(msg448),
        "248d6a61d20638b8e5c026930c3e6039a33ce45964ff2167f6ecedd419db06c1");

    const char *msg896 =
        "abcdefghbcdefghicdefghijdefghijkefghijklfghijklmghijklmn"
        "hijklmnoijklmnopjklmnopqklmnopqrlmnopqrsmnopqrstnopqrstu"; // 112
                                                                    // bytes:
                                                                    // two
                                                                    // blocks
    check_sha256(
        "896-bit", (const uint8_t *)msg896, strlen(msg896),
        "cf5b16a778af8380036ce59e7b0492370b249b11e8f07a51afac45037afee9d1");
}

static void test_hmac(void) {
    uint8_t key[131];
    uint8_t data[50];

    memset(key, 0x0b, 20);
    check_hmac(
        "RFC 4231 case 1", key, 20, (const uint8_t *)"Hi There", 8,
        "b0344c61d8db38535ca8afceaf0bf12b881dc200c9833da726e9376c2e32cff7", 32);

    const char *msg2 = "what do ya want for nothing?";
    check_hmac(
        "RFC 4231 case 2", (const uint8_t *)"Jefe", 4, (const uint8_t *)msg2,
        strlen(msg2),
        "5bdcc146bf60754e6a042426089575c75a003f089d2739839dec58b964ec3843", 32);

    memset(key, 0xaa, 20);
    memset(data, 0xdd, 50);
    check_hmac(
        "RFC 4231 case 3", key, 20, data, 50,
        "773ea91e36800e46854db8ebd09181a72959098b3ef8c122d9635514ced565fe", 32);

    for (int i = 0; i < 25; i++) {
        key[i] = (uint8_t)(i + 1);
    }
    memset(data, 0xcd, 50);
    check_hmac(
        "RFC 4231 case 4", key, 25, data, 50,
        "82558a389a443c0ea4cc819899f2083a85f0faa3e578f8077a2e3ff46729665b", 32);

    memset(key, 0x0c, 20);
    check_hmac("RFC 4231 case 5", key, 20,
               (const uint8_t *)"Test With Truncation", 20,
               "a3b6167473100ee06e0c796c2955552b", 16);

    memset(key, 0xaa, 131);
    const char *msg6 = "Test Using Larger Than Block-Size Key - Hash Key First";
    check_hmac(
        "RFC 4231 case 6", key, 131, (const uint8_t *)msg6, strlen(msg6),
        "60e431591ee0b67f0d8a26aacbf5b77f8e0bc6213728c5140546040f0ee37f54", 32);

    const char *msg7 =
        "This is a test using a larger than block-size key and a larger than "
        "block-size data. "
        "The key needs to be hashed before being used by the HMAC algorithm.";
    check_hmac(
        "RFC 4231 case 7", key, 131, (const uint8_t *)msg7, strlen(msg7),
        "9b09ffa71b942fcb27635fbcd5b0e944bfdc63644f0713938a7f51535c3a35e2", 32);
}

int main(void) {
    test_sha256();
    test_hmac();

    if (fails == 0) {
        printf("All SHA-256 and HMAC tests passed!\n");
        return 0;
    }
    printf("%d check(s) failed.\n", fails);
    return 1;
}