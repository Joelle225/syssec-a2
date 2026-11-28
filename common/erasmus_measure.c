#include "erasmus_measure.h"
#include "erasmus_hmac.h"
#include "erasmus_sha256.h"
#include <assert.h>
#include <string.h>

static_assert(ERASMUS_SHA256_DIGEST_SIZE == ERASMUS_HASH_SIZE,
              "SHA-256 digest size does not match the record's hash field");
static_assert(ERASMUS_HMAC_SHA256_SIZE == ERASMUS_HMAC_SIZE,
              "HMAC-SHA256 size does not match the record's hmac field");

int erasmus_measure(const uint8_t *start, uint32_t length, uint32_t seq_nr,
                    uint64_t timestamp_micsec, const uint8_t *key,
                    size_t key_len, struct erasmus_record *out) {
    if (start == NULL || key == NULL || out == NULL || length == 0 ||
        key_len == 0) {
        return ERASMUS_MEASURE_ERR_BAD_ARGS;
    }

    struct erasmus_record record;
    memset(&record, 0, sizeof(record));
    record.sequence_nr = seq_nr;
    record.hashed_len = length;
    record.timestamp_micsec = timestamp_micsec;

    if (erasmus_sha256(start, length, record.hash) != 0) {
        return ERASMUS_MEASURE_ERR_CRYPTO;
    }

    uint8_t wire[ERASMUS_RECORD_SIZE];
    record_serialize(&record, wire);
    if (erasmus_hmac_sha256(key, key_len, wire, ERASMUS_HMAC_INPUT_LENGTH,
                            record.hmac) != 0) {
        return ERASMUS_MEASURE_ERR_CRYPTO;
    }

    *out = record;
    return ERASMUS_MEASURE_OK;
}