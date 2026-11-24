#include "erasmus_hmac.h"
#include "mbedtls/md.h"

int erasmus_hmac_sha256(const uint8_t *key, size_t key_len, const uint8_t *msg,
                        size_t msg_len, uint8_t out[ERASMUS_HMAC_SHA256_SIZE]) {
    const mbedtls_md_info_t *sha256 =
        mbedtls_md_info_from_type(MBEDTLS_MD_SHA256);
    if (sha256 == NULL) {
        return MBEDTLS_ERR_MD_FEATURE_UNAVAILABLE;
    }
    return mbedtls_md_hmac(sha256, key, key_len, msg, msg_len, out);
}