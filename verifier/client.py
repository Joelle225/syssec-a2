# TCP client for talking to the prover. Network code only; no checking, no state
# beyond connection settings. Used by Verifier, not by the framework directly.
# Connects fresh for every request (works whether the prover allows one or several).

import socket
import time

from . import protocol

class ProverError(Exception):
    """The prover replied with ERROR. `code` is the error code from the reply."""

    def __init__(self, code):
        super().__init__(f"prover replied with error code {code}")
        self.code = code


def recv_exact(sock, n):
    """Read exactly n bytes. TCP may split a message into several pieces."""
    data = b""
    while len(data) < n:
        chunk = sock.recv(n - len(data))
        if not chunk:
            raise ConnectionError("prover closed the connection")
        data += chunk
    return data


class ProverClient:
    def __init__(self, host, port=4242, timeout=5.0):
        self.host = host
        self.port = port
        self.timeout = timeout  # per socket operation, in seconds

    def _request(self, message):
        """Send one message, return (header, body, elapsed_s).

        elapsed_s runs from sending the request to the last byte of the reply
        (connect time not included).
        """
        with socket.create_connection((self.host, self.port), timeout=self.timeout) as sock:
            start = time.perf_counter()
            sock.sendall(message)
            header = protocol.parse_header(recv_exact(sock, 6))
            body = recv_exact(sock, header.body_len)
            elapsed_s = time.perf_counter() - start

        if header.type == protocol.MessageType.ERROR:
            raise ProverError(protocol.parse_error(body))
        return header, body, elapsed_s

    def set_parameters(self, hashed_len, interval_ms):
        message = protocol.build_set_parameters(hashed_len, interval_ms)
        header, body, elapsed_s = self._request(message)
        if header.type != protocol.MessageType.ACKNOWLEDGMENT:
            raise ValueError(f"expected ACKNOWLEDGMENT, got type {header.type}")

    def collect(self, k):
        """Ask for k records. Returns (records, elapsed_s)."""
        message = protocol.build_collection_request(k)
        header, body, elapsed_s = self._request(message)
        if header.type != protocol.MessageType.COLLECTION_RESPONSE:
            raise ValueError(f"expected COLLECTION_RESPONSE, got type {header.type}")
        records = protocol.parse_collection_response(body)
        return records, elapsed_s
