#include "erasmus_protocol.h"
#include <stddef.h>
#include <stdint.h>

#ifndef ERASMUS_MEASURE_H
#define ERASMUS_MEASURE_H

#define ERASMUS_MEASURE_OK 0
#define ERASMUS_MEASURE_ERR_BAD_ARGS (-1)
#define ERASMUS_MEASURE_ERR_CRYPTO (-2)

int erasmus_measure(const uint8_t *start, uint32_t length, uint32_t seq_nr,
                    uint64_t timestamp_micsec, const uint8_t *key,
                    size_t key_len, struct erasmus_record *out);

#endif