#include "erasmus_protocol.h"
#include <stddef.h>
#include <stdint.h>

#ifndef ERASMUS_MEASURE_H
#define ERASMUS_MEASURE_H

// Return codes of erasmus_measure()
#define ERASMUS_MEASURE_OK 0
#define ERASMUS_MEASURE_ERR_BAD_ARGS                                           \
    (-1) // NULL pointer, length == 0 or key_len == 0
#define ERASMUS_MEASURE_ERR_CRYPTO (-2) // SHA-256 or HMAC failed

// Takes one self-measurement and produces a signed record:
//   1. hashes `length` bytes starting at `start` with SHA-256,
//   2. fills in seq_nr, length, timestamp and the hash,
//   3. HMACs the first 48 serialized bytes (seq || len || timestamp || hash)
//   with `key`,
//      i.e. exactly the bytes the verifier receives (see docs/formats.md).
//
// On the Pico, start is (const uint8_t *)XIP_BASE to hash the flash. The caller
// must make sure [start, start + length) is readable, and provides seq_nr (its
// counter) and timestamp_micsec (time the measurement started, microseconds
// since boot).
//
// Returns ERASMUS_MEASURE_OK and fills *out on success. On failure *out is left
// untouched.
int erasmus_measure(const uint8_t *start, uint32_t length, uint32_t seq_nr,
                    uint64_t timestamp_micsec, const uint8_t *key,
                    size_t key_len, struct erasmus_record *out);

#endif