#####################
##
## This file is mostly no longer in use. The only exception is the ProverError class.
##
#####################

import time

import serial
from serial.tools import list_ports

from . import protocol

PICO2_USB_VENDOR_ID = 0x2E8A  # Yoinked from the internet: Raspberry Pi USB vendor ID

class ProverError(Exception):
    def __init__(self, e_code):
        super().__init__(f"prover sent the following error code: {e_code}")
        self.code = e_code

class ProverClient:
    """port is optional, if left out it will auto-detect, timeout is per read or write measured in seconds"""
    def __init__(self, port=None, timeout=5.0):
        # Keep port open because when reopening repeatedly, the Pico sees the host DC
        self.serial = serial.Serial(
            port if port is not None else find_pico_port(), # Determine if auto-resolve
            timeout=timeout, 
            write_timeout=timeout)

    def close_connection(self):
        self.serial.close()

    # A short read (timeout) or malformed reply raises a construct ConstructError.
    def request(self, msg_type, **body):
        """Send single message, return (reply, elapsed_seconds)"""
        self.serial.reset_input_buffer()  # drops buffered frames from any failed exchanges
        start = time.perf_counter()
        self.serial.write(protocol.Message.build(dict(type=msg_type, body=body)))
        # serial.read(n) waits for n bytes or the timeout; construct can't parse the nested body
        # from a serial port directly (it needs stream.tell()), so read header then body.
        header = self.serial.read(protocol.HEADER_SIZE)
        body_len = protocol.Header.parse(header).body_len
        reply = protocol.Message.parse(header + self.serial.read(body_len))
        elapsed_s = time.perf_counter() - start

        if reply.type == protocol.MessageType.ERROR:
            raise ProverError(reply.body.code)
        return reply, elapsed_s

    def set_parameters(self, hashed_len, interval_ms):
        reply, _ = self.request(protocol.MessageType.SET_PARAMETERS, hashed_len=hashed_len, interval_ms=interval_ms)
        if reply.type != protocol.MessageType.ACKNOWLEDGMENT:
            raise ValueError(f"expected ACKNOWLEDGMENT, got type {reply.type}")

    def collect(self, k):
        """# Queries k records, returns (records, elapsed_s)"""
        reply, elapsed_s = self.request(protocol.MessageType.COLLECTION_REQUEST, k=k)
        if reply.type != protocol.MessageType.COLLECTION_RESPONSE:
            raise ValueError(f"expected header COLLECTION_RESPONSE but got header type: {reply.type}")
        return reply.body.records, elapsed_s

def find_pico_port():
    """This will find the path in the filesystem to the first USB connected Pico device, e.g. /dev/ttyACM0"""
    for p in list_ports.comports():
        if p.vid == PICO2_USB_VENDOR_ID: # compare if expected R_Pi vendor ID present
            return p.device
    raise serial.SerialException("no Pico found: USB")