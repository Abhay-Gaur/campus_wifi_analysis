#!/usr/bin/env python3
"""
analyze_trace.py
Parses NS2 .tr trace file and computes all performance metrics.
Usage: python3 analyze_trace.py campus_wifi.tr
"""

import sys, os, re, json
from collections import defaultdict

def parse_trace(filepath):
    """Parse NS2 new-format trace file line by line."""
    events = []
    with open(filepath, 'r') as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            parts = line.split()
            if len(parts) < 8:
                continue
            events.append(parts)
    return events

def analyze(events):
    sent     = defaultdict(int)   # per-node sent count
    recv     = defaultdict(int)
    dropped  = defaultdict(int)
    fwd      = defaultdict(int)

    send_time   = {}     # seq -> time
    pkt_size    = {}     # seq -> size
    delays      = []
    bytes_recv  = 0

    traffic_types = defaultdict(int)
    drop_reasons  = defaultdict(int)

    sim_start = float('inf')
    sim_end   = 0.0

    for parts in events:
        ev   = parts[0]   # s/r/d/f
        time = float(parts[1])
        node = parts[2]
        ptype = parts[6] if len(parts) > 6 else 'unk'
        size  = int(parts[7]) if len(parts) > 7 else 0
        seq   = parts[5] if len(parts) > 5 else '0'

        if time < sim_start: sim_start = time
        if time > sim_end:   sim_end   = time

        traffic_types[ptype] += 1

        if ev == 's':
            sent[node] += 1
            send_time[seq] = time
            pkt_size[seq]  = size

        elif ev == 'r':
            recv[node] += 1
            bytes_recv += size
            if seq in send_time:
                delay = time - send_time[seq]
                if delay >= 0:
                    delays.append(delay)
                del send_time[seq]

        elif ev == 'd':
            dropped[node] += 1
            reason = parts[4] if len(parts) > 4 else 'unknown'
            drop_reasons[reason] += 1

        elif ev == 'f':
            fwd[node] += 1

    sim_dur = sim_end - sim_start if sim_end > sim_start else 1.0
    total_sent = sum(sent.values())
    total_recv = sum(recv.values())
    total_drop = sum(dropped.values())

    pdr = (total_recv / total_sent * 100) if total_sent > 0 else 0
    plr = (total_drop / total_sent * 100) if total_sent > 0 else 0
    avg_delay    = (sum(delays) / len(delays) * 1000) if delays else 0
    throughput   = (bytes_recv * 8) / sim_dur / 1000   # Kbps

    return {
        'sim_duration':  round(sim_dur, 2),
        'total_sent':    total_sent,
        'total_recv':    total_recv,
        'total_drop':    total_drop,
        'pdr':           round(pdr, 2),
        'plr':           round(plr, 2),
        'avg_delay_ms':  round(avg_delay, 4),
        'throughput_kbps': round(throughput, 2),
        'bytes_recv':    bytes_recv,
        'delay_samples': len(delays),
        'per_node_sent': dict(sent),
        'per_node_recv': dict(recv),
        'per_node_drop': dict(dropped),
        'traffic_types': dict(traffic_types),
        'drop_reasons':  dict(drop_reasons),
    }

def print_report(r):
    SEP = "=" * 55
    print(SEP)
    print("  CAMPUS WIFI NS2 TRACE ANALYSIS REPORT")
    print(SEP)
    print(f"\n  Simulation Duration   : {r['sim_duration']} s")
    print(f"\n  --- PACKET STATISTICS ---")
    print(f"  Packets Sent          : {r['total_sent']:,}")
    print(f"  Packets Received      : {r['total_recv']:,}")
    print(f"  Packets Dropped       : {r['total_drop']:,}")
    print(f"\n  --- KEY METRICS ---")
    print(f"  Packet Delivery Ratio : {r['pdr']} %")
    print(f"  Packet Loss Rate      : {r['plr']} %")
    print(f"  Avg End-to-End Delay  : {r['avg_delay_ms']} ms")
    print(f"  Throughput            : {r['throughput_kbps']} Kbps")
    print(f"  Total Data Received   : {r['bytes_recv']/1024:.2f} KB")
    print(f"\n  --- TRAFFIC TYPES ---")
    for t, c in sorted(r['traffic_types'].items(), key=lambda x:-x[1]):
        print(f"  {t:<20}: {c:,} packets")
    print(f"\n  --- DROP REASONS ---")
    for reason, c in sorted(r['drop_reasons'].items(), key=lambda x:-x[1]):
        print(f"  {reason:<20}: {c:,} drops")
    print(f"\n  --- TOP 5 SENDERS ---")
    top = sorted(r['per_node_sent'].items(), key=lambda x:-x[1])[:5]
    for node, cnt in top:
        print(f"  Node {node:<12}: {cnt:,} pkts sent")
    print(f"\n  --- TOP 5 RECEIVERS ---")
    top = sorted(r['per_node_recv'].items(), key=lambda x:-x[1])[:5]
    for node, cnt in top:
        print(f"  Node {node:<12}: {cnt:,} pkts recv")
    print(f"\n{SEP}")

if __name__ == '__main__':
    trace_file = sys.argv[1] if len(sys.argv) > 1 else 'campus_wifi.tr'
    if not os.path.exists(trace_file):
        print(f"[!] Trace file not found: {trace_file}")
        print("    Run NS2 first:  ns campus_wifi.tcl")
        sys.exit(1)
    print(f"[+] Parsing: {trace_file}")
    events = parse_trace(trace_file)
    print(f"[+] Events : {len(events):,}")
    result = analyze(events)
    print_report(result)
    out = trace_file.replace('.tr', '_metrics.json')
    with open(out, 'w') as f:
        json.dump(result, f, indent=2)
    print(f"[+] JSON saved: {out}")
