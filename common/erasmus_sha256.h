#include "mbedtls/sha256.h"
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>

#ifndef ERASMUS_SHA256_H
#define ERASMUS_SHA256_H
#define ERASMUS_SHA256_BLOCK_SIZE 64
#define ERASMUS_SHA256_DIGEST_SIZE 32

typedef struct {
    mbedtls_sha256_context mb;
} erasmus_sha256_ctx;

int erasmus_sha256_init(erasmus_sha256_ctx *ctx);
int erasmus_sha256_update(erasmus_sha256_ctx *ctx, const uint8_t *data,
                          size_t len);
int erasmus_sha256_finish(erasmus_sha256_ctx *ctx,
                          uint8_t out[ERASMUS_SHA256_DIGEST_SIZE]);
int erasmus_sha256(const uint8_t *data, size_t len,
                   uint8_t out[ERASMUS_SHA256_DIGEST_SIZE]);

#endif