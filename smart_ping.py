#!/usr/bin/env python3
"""smart-ping – a tiny cross‑platform ping utility.

Usage:
    ./smart_ping.py [-c COUNT] host

Options:
    -c COUNT   Number of echo requests to send (default: 4).
"""

import argparse
import socket
import struct
import sys
import time
from typing import Tuple

# Platform‑specific permission handling – on Windows raw sockets work for admins,
# on Unix we need root privileges.  The script will abort with a helpful message.

ICMP_ECHO_REQUEST = 8
ICMP_ECHO_REPLY = 0
ICMP_CODE = socket.getprotobyname('icmp')

def checksum(source: bytes) -> int:
    """Calculate the ICMP checksum – RFC 1071."""
    sum_ = 0
    count_to = (len(source) // 2) * 2
    for count in range(0, count_to, 2):
        this_val = source[count + 1] * 256 + source[count]
        sum_ += this_val
        sum_ &= 0xffffffff
    if count_to < len(source):
        sum_ += source[-1]
        sum_ &= 0xffffffff
    sum_ = (sum_ >> 16) + (sum_ & 0xffff)
    sum_ += (sum_ >> 16)
    answer = ~sum_ & 0xffff
    answer = socket.htons(answer)
    return answer

def create_packet(id_: int, seq: int) -> bytes:
    """Build an ICMP echo‑request packet with given id and sequence number."""
    header = struct.pack('!BBHHH', ICMP_ECHO_REQUEST, 0, 0, id_, seq)
    data = struct.pack('!d', time.time())  # embed timestamp
    chk = checksum(header + data)
    header = struct.pack('!BBHHH', ICMP_ECHO_REQUEST, 0, chk, id_, seq)
    return header + data

def parse_reply(packet: bytes, time_sent: float) -> float:
    """Extract round‑trip time from an ICMP echo‑reply packet."""
    # Skip IP header (variable length); the first 20 bytes are typical.
    icmp_header = packet[20:28]
    _type, _code, _checksum, _id, _seq = struct.unpack('!BBHHH', icmp_header)
    if _type != ICMP_ECHO_REPLY:
        raise ValueError('Not an echo reply')
    timestamp = struct.unpack('!d', packet[28:28 + 8])[0]
    return (time.time() - timestamp) * 1000  # ms

def colorize(val_ms: float) -> str:
    """Return a color‑coded string based on latency.
    Fast ≤50 ms → green, moderate ≤150 ms → yellow, slow >150 ms → red.
    """
    GREEN = "\033[92m"
    YELLOW = "\033[93m"
    RED = "\033[91m"
    RESET = "\033[0m"
    if val_ms <= 50:
        return f"{GREEN}{val_ms:.2f} ms{RESET}"
    if val_ms <= 150:
        return f"{YELLOW}{val_ms:.2f} ms{RESET}"
    return f"{RED}{val_ms:.2f} ms{RESET}"

def ping(host: str, count: int) -> Tuple[float, float, float]:
    """Send *count* ICMP echo requests to *host* and return (min, avg, max) ms.
    Raises `OSError` if raw sockets cannot be created.
    """
    try:
        dest = socket.gethostbyname(host)
    except socket.gaierror as exc:
        print(f"[✖] Cannot resolve {host}: {exc}", file=sys.stderr)
        sys.exit(1)

    # Create raw socket – may require elevated privileges.
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_RAW, ICMP_CODE)
    except PermissionError:
        print('[✖] Raw sockets require admin/root privileges.', file=sys.stderr)
        sys.exit(1)

    sock.settimeout(2)
    pid = os.getpid() & 0xFFFF
    timings = []
    for seq in range(count):
        packet = create_packet(pid, seq)
        try:
            sock.sendto(packet, (dest, 1))
            start = time.time()
            recv, _ = sock.recvfrom(1024)
            rtt = parse_reply(recv, start)
            timings.append(rtt)
            print(f"reply from {host}: seq={seq} time={colorize(rtt)}")
        except socket.timeout:
            print(f"[⚠] request timed out (seq={seq})")
        except Exception as exc:
            print(f"[✖] error: {exc}")
        time.sleep(1)
    sock.close()
    if not timings:
        print('[✖] No replies received.', file=sys.stderr)
        sys.exit(1)
    mn = min(timings)
    mx = max(timings)
    avg = sum(timings) / len(timings)
    return mn, avg, mx

def main():
    parser = argparse.ArgumentParser(description='smart-ping – tiny ICMP ping utility')
    parser.add_argument('host', help='Hostname or IP address to ping')
    parser.add_argument('-c', '--count', type=int, default=4, help='Number of echo requests (default: 4)')
    args = parser.parse_args()
    mn, avg, mx = ping(args.host, args.count)
    print('\n--- ping statistics ---')
    print(f"{args.count} packets transmitted, {len([mn, avg, mx])} received, {(1 - len([mn, avg, mx])/args.count)*100:.1f}% packet loss")
    print(f"round‑trip min/avg/max = {mn:.2f}/{avg:.2f}/{mx:.2f} ms")

if __name__ == '__main__':
    import os
    main()
