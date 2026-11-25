# TCP client for talking to the prover. Network code only; keep it thin.
#
# ProverError(Exception): carries the error code from an ERROR reply.
#
# recv_exact(sock, n) -> bytes
#   loop until n bytes are read (TCP may split messages); raise ConnectionError on EOF.
#
# ProverClient(host, port=4242, timeout=...)
#   _request(message) -> (Header, body)
#     send, read the 6-byte header, protocol.parse_header, read body_len bytes;
#     ERROR reply -> raise ProverError(code)
#   set_parameters(hashed_len, interval_ms) -> None    expect ACKNOWLEDGMENT
#   collect(k) -> list[Record]                         expect COLLECTION_RESPONSE
#
# Depends on a team decision: one request per connection or several.
#   (Connecting fresh for each request is the simplest and works either way.)
