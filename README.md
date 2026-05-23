# smart‑ping

A **single‑file** Python utility that pings a host and reports latency with a clean, color‑coded output.

## Features
- Works on Windows, macOS, and Linux.
- Uses only the Python standard library – no `pip install` required.
- Handles IPv4 and IPv6.
- Shows min/avg/max round‑trip times.
- Color hints: ✅ fast (≤ 50 ms), ⚠️ moderate (≤ 150 ms), ❌ slow (> 150 ms).

## Installation
```bash
# Just download the script
curl -O https://raw.githubusercontent.com/yourusername/smart-ping/main/smart_ping.py
chmod +x smart_ping.py
```

## Usage
```bash
# Basic check
./smart_ping.py example.com

# Specify number of probes (default 4)
./smart_ping.py -c 10 8.8.8.8
```

## How it works
1. Resolve the host to an IP address.
2. Open a raw ICMP socket (requires admin/root on most OSes).
3. Send echo requests and wait for replies.
4. Compute round‑trip times and display the summary.

## License
MIT – see the `LICENSE` file if you add one later.
