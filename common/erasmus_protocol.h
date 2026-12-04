#ifndef ERASMUS_PROTOCOL_H
#define ERASMUS_PROTOCOL_H

#include <stdint.h>
#include <stdbool.h>
#include <assert.h>

// Constants
// Byte offsets for measurement record
#define ERASMUS_RECORD_OFFSET_SEQUENCE_NUMBER 0
#define ERASMUS_RECORD_OFFSET_HASHED_LENGTH 4
#define ERASMUS_RECORD_OFFSET_TIMESTAMP 8
#define ERASMUS_RECORD_OFFSET_HASH 16
#define ERASMUS_RECORD_OFFSET_HMAC 48

// Measurement record
#define ERASMUS_HASH_SIZE   32      // hash
#define ERASMUS_HMAC_SIZE   32      // hmac
#define ERASMUS_HMAC_INPUT_LENGTH  (ERASMUS_RECORD_OFFSET_HMAC) // hmac input length
#define ERASMUS_RECORD_SIZE  (ERASMUS_RECORD_OFFSET_HMAC + ERASMUS_HMAC_SIZE) // record size
#define ERASMUS_MAX_RECORDS_PER_RESPONSE  819 // max records in a response message

// Bytes offsets for message header
#define ERASMUS_MESSAGE_HEADER_OFFSET_MAGIC 0
#define ERASMUS_MESSAGE_HEADER_OFFSET_VERSION 2
#define ERASMUS_MESSAGE_HEADER_OFFSET_TYPE 3
#define ERASMUS_MESSAGE_HEADER_OFFSET_BODY_LENGTH 4

// Message format
#define ERASMUS_MAGIC       0x1092u // magic, unsigned
#define ERASMUS_VERSION     1u      // version 1 of the protocol
#define ERASMUS_HEADER_SIZE 6u      // header size

// Connection
#define ERASMUS_PORT        4242    // default TCP port


// Enum for message types
enum erasmus_message_type {
    ERASMUS_MESSAGE_TYPE_COLLECTION_REQUEST = 1,
    ERASMUS_MESSAGE_TYPE_COLLECTION_RESPONSE = 2,
    ERASMUS_MESSAGE_TYPE_SET_PARAMETERS = 3,
    ERASMUS_MESSAGE_TYPE_ACKNOWLEDGMENT = 4,
    ERASMUS_MESSAGE_TYPE_ERROR = 5,
    ERASMUS_MESSAGE_TYPE_ONDEMAND_REQUEST = 6,
    ERASMUS_MESSAGE_TYPE_ONDEMAND_RESPONSE = 7
};

// Enum for error codes
enum erasmus_error_code {   
    ERASMUS_ERROR_CODE_INVALID_MESSAGE = 1, // Bad version or magic.
    ERASMUS_ERROR_CODE_INVALID_PARAMETERS = 2, // Problem with parameters.
    ERASMUS_ERROR_CODE_UNKNOWN_MESSAGE_TYPE = 3, // Unknown message type.
    ERASMUS_ERROR_CODE_MESSAGE_BODY_MISMATCH = 4 // Mismatch between expected and actual body length.
};

// Structs
struct erasmus_record {
    uint32_t sequence_nr; // Sequence number
    uint32_t hashed_len; // Number of (firmware) bytes hashed
    uint64_t timestamp_micsec; // Timestamp, microseconds since boot
    uint8_t hash[ERASMUS_HASH_SIZE]; // Hash value
    uint8_t hmac[ERASMUS_HMAC_SIZE]; // HMAC value
};

struct erasmus_message_header {
    uint16_t magic; // Magic number
    uint8_t version; // Protocol version
    uint8_t type; // Message type
    uint16_t body_len; // Length of the message body
};


// Function declarations
// Serialize a measurement record into a byte array, for sending over the network. The output array must be ERASMUS_RECORD_SIZE bytes long.
void record_serialize(const struct erasmus_record *record, uint8_t output[ERASMUS_RECORD_SIZE]);

// Parse a measurement record from a byte array received over the network. The input array must be ERASMUS_RECORD_SIZE bytes long.
void record_parse(const uint8_t input[ERASMUS_RECORD_SIZE], struct erasmus_record *record);


// These were deisgned for TCP, which we have not implemented
// Serialize a message header into a byte array, for sending over the network. The output array must be ERASMUS_HEADER_SIZE bytes long.
void message_header_serialize(const struct erasmus_message_header *header, uint8_t output[ERASMUS_HEADER_SIZE]);

// Parse a message header from a byte array received over the network. The input array must be ERASMUS_HEADER_SIZE bytes long.
// Also checks if the magic number and version are valid. Returns true if valid, false otherwise.
bool message_header_parse(const uint8_t input[ERASMUS_HEADER_SIZE], struct erasmus_message_header *header);


// Compile time assertions
// Assert that the record size is as expected
static_assert(ERASMUS_RECORD_SIZE == 80, "Erasmus record size is not 80 bytes as expected.");

//TODO - maybe : Add some assertions for the byte offsets and sizes of the fields in the record struct, to ensure they match the expected values.

#endif // ERASMUS_PROTOCOL_H