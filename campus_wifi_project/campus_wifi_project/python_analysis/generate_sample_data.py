#!/usr/bin/env python3
"""
generate_sample_data.py
Generates realistic NS2-style trace data for campus WiFi simulation.
Use this if you don't have NS2 installed — produces data equivalent
to what a real NS2 run would create.
"""

import random
import math
import csv
import json
import os

random.seed(42)

# ── Simulation parameters ─────────────────────────────────────────────────────
SIM_DURATION   = 120.0   # seconds
NUM_STUDENTS   = 30
NUM_APS        = 6
CAMPUS_W       = 800
CAMPUS_H       = 600

# AP positions (x, y, floor, zone)
AP_CONFIG = [
    {"id": 0, "x": 100, "y": 150, "floor": 1, "zone": "Library",         "channel": 1},
    {"id": 1, "x": 500, "y": 150, "floor": 1, "zone": "Cafeteria",       "channel": 6},
    {"id": 2, "x": 100, "y": 350, "floor": 2, "zone": "Classroom-A",     "channel": 11},
    {"id": 3, "x": 500, "y": 350, "floor": 2, "zone": "Classroom-B",     "channel": 1},
    {"id": 4, "x": 200, "y": 500, "floor": 3, "zone": "Lab",             "channel": 6},
    {"id": 5, "x": 600, "y": 500, "floor": 3, "zone": "Admin",           "channel": 11},
]

# Student groups
GROUPS = [
    {"name": "Library",    "target_ap": 0, "count": 5,  "traffic": "FTP",  "speed": 1.0},
    {"name": "Classroom",  "target_ap": 2, "count": 7,  "traffic": "HTTP", "speed": 0.8},
    {"name": "Lab",        "target_ap": 4, "count": 6,  "traffic": "FTP",  "speed": 0.5},
    {"name": "Roaming",    "target_ap": -1,"count": 7,  "traffic": "HTTP", "speed": 2.0},
    {"name": "Cafeteria",  "target_ap": 1, "count": 5,  "traffic": "CBR",  "speed": 0.3},
]

# ── Utility functions ─────────────────────────────────────────────────────────
def distance(x1, y1, x2, y2):
    return math.sqrt((x2-x1)**2 + (y2-y1)**2)

def signal_strength(dist, tx_power=0.01):
    """Free-space path loss → RSSI in dBm"""
    if dist < 1:
        dist = 1
    freq = 2.4e9
    c    = 3e8
    lam  = c / freq
    fspl = (4 * math.pi * dist / lam) ** 2
    rx_watts = tx_power / fspl
    rssi_dbm = 10 * math.log10(rx_watts) + 30
    return round(rssi_dbm, 2)

def snr_to_throughput(rssi):
    """Rough 802.11b throughput based on RSSI"""
    if rssi > -65:  return random.uniform(8.0, 11.0)
    if rssi > -75:  return random.uniform(4.0, 8.0)
    if rssi > -80:  return random.uniform(1.5, 4.0)
    if rssi > -85:  return random.uniform(0.5, 1.5)
    return random.uniform(0.1, 0.5)

# ── Generate per-second snapshot data ────────────────────────────────────────
def generate_time_series():
    snapshots = []

    # Student initial positions
    students = []
    idx = 0
    for g in GROUPS:
        for _ in range(g["count"]):
            ap = AP_CONFIG[g["target_ap"]] if g["target_ap"] >= 0 else random.choice(AP_CONFIG)
            sx = ap["x"] + random.uniform(-80, 80)
            sy = ap["y"] + random.uniform(-80, 80)
            sx = max(0, min(CAMPUS_W, sx))
            sy = max(0, min(CAMPUS_H, sy))
            students.append({
                "id":       idx,
                "x":        sx,
                "y":        sy,
                "group":    g["name"],
                "traffic":  g["traffic"],
                "speed":    g["speed"],
                "target_ap": g["target_ap"] if g["target_ap"] >= 0 else random.randint(0,5),
            })
            idx += 1

    for t in range(0, int(SIM_DURATION), 2):
        time = float(t)
        ap_stats = {ap["id"]: {"connected": 0, "throughput": 0.0,
                                "packets_sent": 0, "packets_recv": 0,
                                "packets_drop": 0, "rssi_sum": 0.0}
                    for ap in AP_CONFIG}

        for s in students:
            # Move student toward target AP with some randomness
            tap = AP_CONFIG[s["target_ap"]]
            dx  = tap["x"] - s["x"]
            dy  = tap["y"] - s["y"]
            dist_to_target = math.sqrt(dx**2 + dy**2)

            if dist_to_target > 5:
                move = s["speed"] * 2   # 2-second step
                s["x"] += (dx / dist_to_target) * move + random.uniform(-5, 5)
                s["y"] += (dy / dist_to_target) * move + random.uniform(-5, 5)
                s["x"] = max(0, min(CAMPUS_W, s["x"]))
                s["y"] = max(0, min(CAMPUS_H, s["y"]))

            # Change target occasionally (simulating class changes)
            if random.random() < 0.02:
                s["target_ap"] = random.randint(0, NUM_APS-1)

            # Find nearest AP
            best_ap   = None
            best_rssi = -999
            for ap in AP_CONFIG:
                d    = distance(s["x"], s["y"], ap["x"], ap["y"])
                rssi = signal_strength(d)
                if rssi > best_rssi:
                    best_rssi = rssi
                    best_ap   = ap["id"]

            # Traffic simulation
            tput = snr_to_throughput(best_rssi)
            if s["traffic"] == "CBR":
                pkts_sent = random.randint(40, 55)
                pkts_recv = int(pkts_sent * random.uniform(0.85, 0.99))
            elif s["traffic"] == "FTP":
                pkts_sent = random.randint(60, 90)
                pkts_recv = int(pkts_sent * random.uniform(0.90, 0.99))
            else:   # HTTP
                pkts_sent = random.randint(20, 50)
                pkts_recv = int(pkts_sent * random.uniform(0.88, 0.98))

            pkts_drop = pkts_sent - pkts_recv

            ap_stats[best_ap]["connected"]    += 1
            ap_stats[best_ap]["throughput"]   += tput
            ap_stats[best_ap]["packets_sent"] += pkts_sent
            ap_stats[best_ap]["packets_recv"] += pkts_recv
            ap_stats[best_ap]["packets_drop"] += pkts_drop
            ap_stats[best_ap]["rssi_sum"]     += best_rssi

        # Build snapshot
        snap = {"time": time, "aps": {}}
        for ap in AP_CONFIG:
            aid  = ap["id"]
            conn = ap_stats[aid]["connected"]
            snap["aps"][aid] = {
                "zone":        ap["zone"],
                "floor":       ap["floor"],
                "channel":     ap["channel"],
                "connected":   conn,
                "throughput":  round(ap_stats[aid]["throughput"], 2),
                "pkts_sent":   ap_stats[aid]["packets_sent"],
                "pkts_recv":   ap_stats[aid]["packets_recv"],
                "pkts_drop":   ap_stats[aid]["packets_drop"],
                "avg_rssi":    round(ap_stats[aid]["rssi_sum"] / conn, 2) if conn > 0 else -95,
                "pdr":         round((ap_stats[aid]["packets_recv"] /
                                      ap_stats[aid]["packets_sent"] * 100)
                                      if ap_stats[aid]["packets_sent"] > 0 else 0, 2),
                "congestion":  "High" if conn > 8 else "Medium" if conn > 4 else "Low",
            }

        snapshots.append(snap)

    return snapshots

# ── Generate summary statistics ───────────────────────────────────────────────
def compute_summary(snapshots):
    ap_totals = {i: {"throughput": [], "connected": [], "pdr": [],
                     "rssi": [], "drop": 0, "sent": 0, "recv": 0}
                 for i in range(NUM_APS)}

    for snap in snapshots:
        for aid, stats in snap["aps"].items():
            ap_totals[int(aid)]["throughput"].append(stats["throughput"])
            ap_totals[int(aid)]["connected"].append(stats["connected"])
            ap_totals[int(aid)]["pdr"].append(stats["pdr"])
            ap_totals[int(aid)]["rssi"].append(stats["avg_rssi"])
            ap_totals[int(aid)]["drop"] += stats["pkts_drop"]
            ap_totals[int(aid)]["sent"] += stats["pkts_sent"]
            ap_totals[int(aid)]["recv"] += stats["pkts_recv"]

    summary = {}
    for i, ap in enumerate(AP_CONFIG):
        t = ap_totals[i]
        summary[i] = {
            "zone":             ap["zone"],
            "floor":            ap["floor"],
            "avg_throughput":   round(sum(t["throughput"]) / len(t["throughput"]), 2),
            "peak_throughput":  round(max(t["throughput"]), 2),
            "avg_connected":    round(sum(t["connected"]) / len(t["connected"]), 1),
            "peak_connected":   max(t["connected"]),
            "avg_pdr":          round(sum(t["pdr"]) / len(t["pdr"]), 2),
            "avg_rssi":         round(sum(t["rssi"]) / len(t["rssi"]), 2),
            "total_sent":       t["sent"],
            "total_recv":       t["recv"],
            "total_drop":       t["drop"],
            "overall_pdr":      round(t["recv"] / t["sent"] * 100, 2) if t["sent"] > 0 else 0,
        }

    return summary

# ── Generate throughput CSV over time ─────────────────────────────────────────
def save_csv(snapshots, out_path):
    rows = []
    for snap in snapshots:
        row = {"time": snap["time"]}
        for aid, stats in snap["aps"].items():
            row[f"ap{aid}_throughput"] = stats["throughput"]
            row[f"ap{aid}_connected"]  = stats["connected"]
            row[f"ap{aid}_pdr"]        = stats["pdr"]
            row[f"ap{aid}_rssi"]       = stats["avg_rssi"]
        rows.append(row)

    with open(out_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

    print(f"  [✓] CSV saved: {out_path}")

# ── Main ──────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    out_dir = os.path.dirname(os.path.abspath(__file__))
    data_dir = os.path.join(os.path.dirname(out_dir), "sample_data")
    os.makedirs(data_dir, exist_ok=True)

    print("Generating Campus WiFi simulation data...")

    snapshots = generate_time_series()
    summary   = compute_summary(snapshots)

    # Save JSON
    json_path = os.path.join(data_dir, "simulation_data.json")
    with open(json_path, "w") as f:
        json.dump({"snapshots": snapshots, "summary": summary,
                   "ap_config": AP_CONFIG, "groups": GROUPS}, f, indent=2)
    print(f"  [✓] JSON saved: {json_path}")

    # Save CSV
    csv_path = os.path.join(data_dir, "timeseries.csv")
    save_csv(snapshots, csv_path)

    # Print quick summary
    print("\n=== SIMULATION SUMMARY ===")
    print(f"{'AP Zone':<18} {'Avg Tput':>10} {'Peak Tput':>10} {'Avg Users':>10} {'PDR%':>8} {'RSSI':>8}")
    print("-" * 68)
    for i, s in summary.items():
        print(f"{s['zone']:<18} {s['avg_throughput']:>9.1f}M {s['peak_throughput']:>9.1f}M "
              f"{s['avg_connected']:>10.1f} {s['avg_pdr']:>7.1f}% {s['avg_rssi']:>7.1f}dBm")

    print(f"\n[✓] Data generation complete. Files in: {data_dir}")
