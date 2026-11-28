#include "mbedtls/sha256.h"
#include <stddef.h>
#include <stdint.h>

#ifndef ERASMUS_SHA256_H
#define ERASMUS_SHA256_H
#define ERASMUS_SHA256_BLOCK_SIZE                                              \
    64 // SHA-256 processes input in 64-byte blocks
#define ERASMUS_SHA256_DIGEST_SIZE 32 // SHA-256 output size in bytes

// SHA-256 behind our own interface, so the backend (currently mbedTLS) can be
// swapped without changing callers. All functions return 0 on success and -1 on
// failure.

// Hashing state. Declare one on the stack; don't touch its fields directly.
typedef struct {
    mbedtls_sha256_context mb;
} erasmus_sha256_ctx;

// Starts a new hash computation in ctx.
int erasmus_sha256_init(erasmus_sha256_ctx *ctx);

// Feeds the next len bytes of input into the hash.
int erasmus_sha256_update(erasmus_sha256_ctx *ctx, const uint8_t *data,
                          size_t len);

// Completes the hash and writes the 32-byte digest to out.
int erasmus_sha256_finish(erasmus_sha256_ctx *ctx,
                          uint8_t out[ERASMUS_SHA256_DIGEST_SIZE]);

// One-shot: hashes len bytes at data and writes the 32-byte digest to out.
int erasmus_sha256(const uint8_t *data, size_t len,
                   uint8_t out[ERASMUS_SHA256_DIGEST_SIZE]);

#endif