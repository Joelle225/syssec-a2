# TCP client for talking to the prover. Network code only; no checking, no state
# beyond connection settings. Used by Verifier, not by the framework directly.
#
# ProverError(Exception): carries the error code from an ERROR reply.
#
# recv_exact(sock, n) -> bytes
#   loop until n bytes are read (TCP may split messages, much more often over Wi-Fi);
#   raise ConnectionError on EOF.
#
# ProverClient(host, port=4242, timeout=5.0)
#   timeout is per socket operation; keep it generous for Wi-Fi.
#   _request(message) -> (Header, body, elapsed_s)
#     connect, then start the timer (time.perf_counter), send, read the 6-byte header,
#     protocol.parse_header, read body_len bytes, stop the timer.
#     elapsed_s = request-to-response time: from sending the request to the last byte
#     of the response, connect time not included.
#     ERROR reply -> raise ProverError(code). Network problems -> OSError / ConnectionError.
#   set_parameters(hashed_len, interval_ms) -> None              expect ACKNOWLEDGMENT
#   collect(k) -> tuple[list[Record], float]                     records, elapsed_s
#     expect COLLECTION_RESPONSE
#
# Depends on a team decision: one request per connection or several.
#   (Connecting fresh for each request is the simplest and works either way.)
