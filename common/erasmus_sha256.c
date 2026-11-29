#include "erasmus_sha256.h"
#include <stdio.h>

int erasmus_sha256_init(erasmus_sha256_ctx *ctx) {
    mbedtls_sha256_init(&ctx->mb);
    if (mbedtls_sha256_starts(&ctx->mb, 0)) {
        mbedtls_sha256_free(&ctx->mb);
        perror("Failed to initialize SHA256 context");
        return -1;
    }
    return 0;
}

int erasmus_sha256_update(erasmus_sha256_ctx *ctx, const uint8_t *data,
                          size_t len) {
    if (mbedtls_sha256_update(&ctx->mb, data, len)) {
        mbedtls_sha256_free(&ctx->mb);
        perror("Failed to update SHA256 context");
        return -1;
    }
    return 0;
}

int erasmus_sha256_finish(erasmus_sha256_ctx *ctx,
                          uint8_t out[ERASMUS_SHA256_DIGEST_SIZE]) {
    if (mbedtls_sha256_finish(&ctx->mb, out)) {
        mbedtls_sha256_free(&ctx->mb);
        perror("Failed to finish SHA256 context");
        return -1;
    }
    return 0;
}

int erasmus_sha256(const uint8_t *data, size_t len,
                   uint8_t out[ERASMUS_SHA256_DIGEST_SIZE]) {
    erasmus_sha256_ctx ctx;
    if (erasmus_sha256_init(&ctx) || erasmus_sha256_update(&ctx, data, len) ||
        erasmus_sha256_finish(&ctx, out)) {
        return -1;
    }
    return 0;
}
