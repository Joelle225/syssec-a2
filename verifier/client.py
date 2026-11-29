import socket, time

from . import protocol

class ProverError(Exception):

    def __init__(self, e_code):
        super().__init__(f"prover replied with error code {e_code}")
        self.code = e_code

def fetch_n(socket, n):
    data = b"" # Empty byte seq
    # Continually fetches data from the socket until data is filled with n bytes
    while len(data) < n:
        chunk = socket.recv(n - len(data))
        if not chunk:
            raise ConnectionError("prover closed the connection")
        data += chunk # append fetched data
    return data

class ProverClient:
    def __init__(self, host, port=4242, timeout=5.0):
        self.host = host
        self.port = port
        self.timeout = timeout  # per socket operation, in seconds

    def request(self, message):
        with socket.create_connection((self.host, self.port), timeout=self.timeout) as sock:
            start = time.perf_counter()
            sock.sendall(message)
            header = protocol.parse_header(fetch_n(sock, 6))
            body = fetch_n(sock, header.body_len)
            elapsed_s = time.perf_counter() - start

        if header.type == protocol.MessageType.ERROR:
            raise ProverError(protocol.parse_error(body))
        return header, body, elapsed_s

    def set_parameters(self, hashed_len, interval_ms):
        message = protocol.build_set_parameters(hashed_len, interval_ms)
        header, body, elapsed_s = self.request(message)
        if header.type != protocol.MessageType.ACKNOWLEDGMENT:
            raise ValueError(f"expected ACKNOWLEDGMENT, got type {header.type}")

    def collect(self, k):
        # Ask for k records and returns (records, elapsed_s)
        message = protocol.build_collection_request(k)
        header, body, elapsed_s = self.request(message)
        if header.type != protocol.MessageType.COLLECTION_RESPONSE:
            raise ValueError(f"expected header COLLECTION_RESPONSE but got header type: {header.type}")
        records = protocol.parse_collection_response(body)
        return records, elapsed_s
