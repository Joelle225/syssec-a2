#include "erasmus_protocol.h"

#include <stdint.h>
#include <stdbool.h>
#include <assert.h>
#include <string.h>

// Copies byte order as received, since little-endian is specified in docs/formats.md
void record_serialize(const struct erasmus_record *record, uint8_t output[ERASMUS_RECORD_SIZE]) {
    assert(record != NULL);
    assert(output != NULL);

    // Serialize the fields of the record into the output array
    memcpy(output + ERASMUS_RECORD_OFFSET_SEQUENCE_NUMBER, &record->sequence_nr, sizeof(record->sequence_nr));
    memcpy(output + ERASMUS_RECORD_OFFSET_HASHED_LENGTH, &record->hashed_len, sizeof(record->hashed_len));
    memcpy(output + ERASMUS_RECORD_OFFSET_TIMESTAMP, &record->timestamp_micsec, sizeof(record->timestamp_micsec));

    // Remember, array name = pointer to first element, so we can use memcpy directly
    memcpy(output + ERASMUS_RECORD_OFFSET_HASH, record->hash, ERASMUS_HASH_SIZE);
    memcpy(output + ERASMUS_RECORD_OFFSET_HMAC, record->hmac, ERASMUS_HMAC_SIZE);
}

void record_parse(const uint8_t input[ERASMUS_RECORD_SIZE], struct erasmus_record *record) {
    assert(record != NULL);
    assert(input != NULL);

    // Parse the fields of the record from the input array
    memcpy(&record->sequence_nr, input + ERASMUS_RECORD_OFFSET_SEQUENCE_NUMBER, sizeof(record->sequence_nr));
    memcpy(&record->hashed_len, input + ERASMUS_RECORD_OFFSET_HASHED_LENGTH, sizeof(record->hashed_len));
    memcpy(&record->timestamp_micsec, input + ERASMUS_RECORD_OFFSET_TIMESTAMP, sizeof(record->timestamp_micsec));

    // Remember, array name = pointer to first element, so we can use memcpy directly
    memcpy(record->hash, input + ERASMUS_RECORD_OFFSET_HASH, ERASMUS_HASH_SIZE);
    memcpy(record->hmac, input + ERASMUS_RECORD_OFFSET_HMAC, ERASMUS_HMAC_SIZE);
}

void message_header_serialize(const struct erasmus_message_header *header, uint8_t output[ERASMUS_HEADER_SIZE]) {
    assert(header != NULL);
    assert(output != NULL);

    // Serialize the fields of the header into the output array
    memcpy(output + ERASMUS_MESSAGE_HEADER_OFFSET_MAGIC, &header->magic, sizeof(header->magic));
    memcpy(output + ERASMUS_MESSAGE_HEADER_OFFSET_VERSION, &header->version, sizeof(header->version));
    memcpy(output + ERASMUS_MESSAGE_HEADER_OFFSET_TYPE, &header->type, sizeof(header->type));
    memcpy(output + ERASMUS_MESSAGE_HEADER_OFFSET_BODY_LENGTH, &header->body_len, sizeof(header->body_len));
}

bool message_header_parse(const uint8_t input[ERASMUS_HEADER_SIZE], struct erasmus_message_header *header) {
    assert(header != NULL);
    assert(input != NULL);

    // Parse the fields of the header from the input array
    memcpy(&header->magic, input + ERASMUS_MESSAGE_HEADER_OFFSET_MAGIC, sizeof(header->magic));
    memcpy(&header->version, input + ERASMUS_MESSAGE_HEADER_OFFSET_VERSION, sizeof(header->version));
    memcpy(&header->type, input + ERASMUS_MESSAGE_HEADER_OFFSET_TYPE, sizeof(header->type));
    memcpy(&header->body_len, input + ERASMUS_MESSAGE_HEADER_OFFSET_BODY_LENGTH, sizeof(header->body_len));

    // Validate the magic number and version
    if (header->magic != ERASMUS_MAGIC || header->version != ERASMUS_VERSION) {
        return false; // Invalid message
    }

    return true; // Valid message
}