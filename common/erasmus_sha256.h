#include <stdint.h>
#include <stddef.h>

#ifndef ERASMUS_SHA256_H
#define ERASMUS_SHA256_H
#define ERASMUS_SHA256_BLOCK_SIZE 64
#define ERASMUS_SHA256_DIGEST_SIZE 32
#endif

typedef struct
{
    uint32_t state[8];                       // Internal state (H0, H1, H2, H3, H4, H5, H6, H7)
    uint64_t bitlen;                         // Total number of bits processed
    uint8_t data[ERASMUS_SHA256_BLOCK_SIZE]; // Data block being processed
    size_t datalen;                          // Current length of data in the block
} erasmus_sha256_ctx;

void erasmus_sha256_init(erasmus_sha256_ctx *ctx);
void erasmus_sha256_update(erasmus_sha256_ctx *ctx, const uint8_t *data, size_t len);
void erasmus_sha256_final(erasmus_sha256_ctx *ctx, uint8_t out[ERASMUS_SHA256_DIGEST_SIZE]);
void erasmus_sha256(const uint8_t *data, size_t len, uint8_t out[ERASMUS_SHA256_DIGEST_SIZE]);