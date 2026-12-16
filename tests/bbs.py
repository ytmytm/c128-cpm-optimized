"""Offline Hayes and BBS peer attached to the emulated SwiftLink."""

import binascii
import fcntl
import os
import termios
import time


def send(data, delay=0.025):
    for c in data:
        os.write(1, bytes([c]))
        # The host can keep running while VICE is stopped by its monitor.
        # Let VICE consume this byte before starting the inter-byte delay.
        while int.from_bytes(fcntl.ioctl(1, termios.FIONREAD, bytes(4)), 'little'):
            time.sleep(0.001)
        time.sleep(delay)


with open('trace', 'wb', buffering=0) as trace:

    def get():
        c = os.read(0, 1)
        assert c
        trace.write(c)
        return c

    for line, reply in [
        (b'ATDT5550128\r', b'CONNECT 19200\r\nLogin: '),
        (b'GUEST\r', b'Welcome to C128 BBS\r\n'),
    ]:
        assert bytes(get()[0] for _ in line) == line
        send(reply)
    crc = get()
    assert crc in (b'C', b'\x15')
    for number in (1, 2):
        block = bytes(range(128 * (number - 1), 128 * number))
        check = binascii.crc_hqx(block, 0).to_bytes(2, 'big') if crc == b'C' else bytes([sum(block) % 256])
        for _ in range(6):
            send(bytes([1, number, 255 - number]) + block + check, 0.008)
            reply = get()
            if reply == b'\x06':
                break
            assert reply == b'\x15'
        else:
            raise RuntimeError('XMODEM retry limit')
    send(b'\x04')
    assert get() == b'\x06'
    send(b'\r\nTRANSFER OK\r\n')
    while os.read(0, 1):
        pass
