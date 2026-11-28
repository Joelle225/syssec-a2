#include "erasmus_sha256.h"
#include <stddef.h>
#include <stdint.h>

#ifndef ERASMUS_HMAC_H
#define ERASMUS_HMAC_H

#define ERASMUS_HMAC_SHA256_SIZE ERASMUS_SHA256_DIGEST_SIZE

// Computes HMAC-SHA256 (RFC 2104) of msg under key and writes the 32-byte tag
// to out. Any key length is allowed. Returns 0 on success, or a negative
// mbedTLS error code.
int erasmus_hmac_sha256(const uint8_t *key, size_t key_len, const uint8_t *msg,
                        size_t msg_len, uint8_t out[ERASMUS_HMAC_SHA256_SIZE]);

#endif