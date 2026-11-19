# Measurement record
| Field | Data type | Nr. bytes | Reason |
|-------|-----------|-----------|--------|
| sequence_nr | uint32_t | 4 | A counter that increments by one each time the device measures itself, tells the verifier wether a record is missing. Resets on reboot. |
| hashed_len |  uint32_t | 4 | Counts how many bytes were hashed, tells verifier how many bytes to hash |
<!-- TODO: Verifier needs a way to check weather the Pico's been rebooted. If both the sequence_nr and the timestamp are 0, the device has likely been rebooted.-->
| timestamp_micsec | uint64_t | 8 | When the measurement was taken in microseconds since boot. Allows verifier to check timing |
| hash | uint8_t[32] | 32 | Array of 32 bytes. SHA-256 of Pico's firmware |
| hmac | uint8_t[32] | 32 | Array of 32 bytes. HMAC (SHA-256) of the four above fields using the hard-coded shared secret. Used by the verifier to check if the record has been tampered with. 

Total of 80 bytes.

# TCP as the communication protocol
Obviously need a header in front of each message, but I think this will save us some time since it'll just send all the packets and ensure that everything arrives.

