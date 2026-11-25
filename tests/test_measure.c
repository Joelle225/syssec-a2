#include "erasmus_hmac.h"
#include "erasmus_measure.h"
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

static int fails = 0;

static const uint8_t TEST_KEY[32] = {
    0x00, 0x01, 0x02, 0x03, 0x04, 0x05, 0x06, 0x07, 0x08, 0x09, 0x0a,
    0x0b, 0x0c, 0x0d, 0x0e, 0x0f, 0x10, 0x11, 0x12, 0x13, 0x14, 0x15,
    0x16, 0x17, 0x18, 0x19, 0x1a, 0x1b, 0x1c, 0x1d, 0x1e, 0x1f};

#define BUFFER_SIZE 70000
static uint8_t buffer[BUFFER_SIZE];

static void fill_buffer(void) {
    for (uint32_t i = 0; i < BUFFER_SIZE; i++) {
        buffer[i] = (uint8_t)(i * 31 + 7);
    }
}

int main(void) {
    fill_buffer();
    struct erasmus_record record;

    CHECK(erasmus_measure(buffer, 1000, 42, 0x1122334455667788ULL, TEST_KEY,
                          sizeof(TEST_KEY), &record) == ERASMUS_MEASURE_OK);
    CHECK(record.sequence_nr == 42);
    CHECK(record.hashed_len == 1000);
    CHECK(record.timestamp_micsec == 0x1122334455667788ULL);

    uint8_t expected_hash[ERASMUS_HASH_SIZE];
    CHECK(erasmus_sha256(buffer, 1000, expected_hash) == 0);
    CHECK(memcmp(record.hash, expected_hash, ERASMUS_HASH_SIZE) == 0);

    uint8_t wire[ERASMUS_RECORD_SIZE];
    record_serialize(&record, wire);
    uint8_t expected_hmac[ERASMUS_HMAC_SIZE];
    CHECK(erasmus_hmac_sha256(TEST_KEY, sizeof(TEST_KEY), wire,
                              ERASMUS_HMAC_INPUT_LENGTH, expected_hmac) == 0);
    CHECK(memcmp(record.hmac, expected_hmac, ERASMUS_HMAC_SIZE) == 0);

    struct erasmus_record other;
    CHECK(erasmus_measure(buffer, 1000, 43, 0x1122334455667788ULL, TEST_KEY,
                          sizeof(TEST_KEY), &other) == 0);
    CHECK(memcmp(record.hmac, other.hmac, ERASMUS_HMAC_SIZE) !=
          0); // different seq_nr
    CHECK(erasmus_measure(buffer, 1000, 42, 0x1122334455667789ULL, TEST_KEY,
                          sizeof(TEST_KEY), &other) == 0);
    CHECK(memcmp(record.hmac, other.hmac, ERASMUS_HMAC_SIZE) !=
          0); // different timestamp
    CHECK(erasmus_measure(buffer, 999, 42, 0x1122334455667788ULL, TEST_KEY,
                          sizeof(TEST_KEY), &other) == 0);
    CHECK(memcmp(record.hmac, other.hmac, ERASMUS_HMAC_SIZE) !=
          0); // different length (and hash)

    struct erasmus_record untouched;
    memset(&untouched, 0xAB, sizeof(untouched));
    struct erasmus_record before = untouched;
    CHECK(erasmus_measure(NULL, 1000, 0, 0, TEST_KEY, sizeof(TEST_KEY),
                          &untouched) == ERASMUS_MEASURE_ERR_BAD_ARGS);
    CHECK(erasmus_measure(buffer, 0, 0, 0, TEST_KEY, sizeof(TEST_KEY),
                          &untouched) == ERASMUS_MEASURE_ERR_BAD_ARGS);
    CHECK(erasmus_measure(buffer, 1000, 0, 0, NULL, sizeof(TEST_KEY),
                          &untouched) == ERASMUS_MEASURE_ERR_BAD_ARGS);
    CHECK(erasmus_measure(buffer, 1000, 0, 0, TEST_KEY, 0, &untouched) ==
          ERASMUS_MEASURE_ERR_BAD_ARGS);
    CHECK(erasmus_measure(buffer, 1000, 0, 0, TEST_KEY, sizeof(TEST_KEY),
                          NULL) == ERASMUS_MEASURE_ERR_BAD_ARGS);
    CHECK(memcmp(&untouched, &before, sizeof(untouched)) == 0);

    FILE *file = fopen("tests/test_measure.bin", "wb");
    if (file == NULL) {
        fprintf(stderr, "Failed to open tests/test_measure.bin for writing\n");
        return 1;
    }
    const uint32_t extra_lengths[] = {4096, 65537};
    const uint32_t n_lengths =
        130 + sizeof(extra_lengths) / sizeof(extra_lengths[0]);
    for (uint32_t i = 0; i < n_lengths; i++) {
        uint32_t length = (i < 130) ? i + 1 : extra_lengths[i - 130];
        uint32_t seq_nr = i;
        uint64_t timestamp = 1000000ULL * i + 12345;

        CHECK(erasmus_measure(buffer, length, seq_nr, timestamp, TEST_KEY,
                              sizeof(TEST_KEY), &record) == 0);
        record_serialize(&record, wire);
        if (fwrite(wire, 1, ERASMUS_RECORD_SIZE, file) != ERASMUS_RECORD_SIZE) {
            fprintf(stderr, "Failed to write record %u\n", i);
            fails++;
        }
    }
    fclose(file);

    if (fails == 0) {
        printf("All measure tests passed!\n");
        return 0;
    }
    printf("%d check(s) failed.\n", fails);
    return 1;
}