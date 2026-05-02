#!/usr/bin/env python3
"""
plot_results.py
Generates all performance analysis graphs from simulation data.
Saves PNG plots to ../sample_data/plots/
Usage: python3 plot_results.py
"""

import json, os, sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.gridspec import GridSpec
import csv

# ── Load data ─────────────────────────────────────────────────────────────────
BASE = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE, '..', 'sample_data')
PLOT_DIR = os.path.join(DATA_DIR, 'plots')
os.makedirs(PLOT_DIR, exist_ok=True)

def load_json():
    p = os.path.join(DATA_DIR, 'simulation_data.json')
    with open(p) as f:
        return json.load(f)

def load_csv():
    p = os.path.join(DATA_DIR, 'timeseries.csv')
    rows = []
    with open(p) as f:
        reader = csv.DictReader(f)
        for row in reader:
            rows.append({k: float(v) for k, v in row.items()})
    return rows

# ── Style ─────────────────────────────────────────────────────────────────────
COLORS = ['#378add','#d85a30','#1d9e75','#ba7517','#7f77dd','#d4537e']
AP_NAMES = ['Library','Cafeteria','Classroom-A','Classroom-B','Lab','Admin']
FLOORS   = ['Floor 1','Floor 1','Floor 2','Floor 2','Floor 3','Floor 3']

plt.rcParams.update({
    'font.family':      'DejaVu Sans',
    'font.size':        10,
    'axes.spines.top':  False,
    'axes.spines.right':False,
    'axes.grid':        True,
    'grid.alpha':       0.3,
    'grid.linestyle':   '--',
    'figure.dpi':       120,
    'savefig.bbox':     'tight',
    'savefig.dpi':      120,
})

def save(fig, name):
    p = os.path.join(PLOT_DIR, name)
    fig.savefig(p, bbox_inches='tight')
    plt.close(fig)
    print(f"  [✓] {name}")

# ═══════════════════════════════════════════════════════════════════════════════
# PLOT 1 — Throughput Comparison (Avg vs Peak)
# ═══════════════════════════════════════════════════════════════════════════════
def plot_throughput(data):
    summary = data['summary']
    avgs  = [summary[str(i)]['avg_throughput']  for i in range(6)]
    peaks = [summary[str(i)]['peak_throughput'] for i in range(6)]

    x = np.arange(6)
    w = 0.35
    fig, ax = plt.subplots(figsize=(9, 5))
    bars1 = ax.bar(x - w/2, avgs,  w, label='Avg Throughput', color='#378add', alpha=0.85, edgecolor='white')
    bars2 = ax.bar(x + w/2, peaks, w, label='Peak Throughput',color='#d85a30', alpha=0.85, edgecolor='white')

    for bar in bars1:
        ax.text(bar.get_x()+bar.get_width()/2, bar.get_height()+0.5,
                f'{bar.get_height():.1f}', ha='center', va='bottom', fontsize=8)
    for bar in bars2:
        ax.text(bar.get_x()+bar.get_width()/2, bar.get_height()+0.5,
                f'{bar.get_height():.1f}', ha='center', va='bottom', fontsize=8)

    ax.set_xticks(x); ax.set_xticklabels(AP_NAMES, rotation=15, ha='right')
    ax.set_ylabel('Throughput (Mbps)'); ax.set_title('AP Throughput: Average vs Peak')
    ax.legend(); ax.set_ylim(0, max(peaks)*1.15)
    save(fig, '01_throughput_comparison.png')

# ═══════════════════════════════════════════════════════════════════════════════
# PLOT 2 — Packet Delivery Ratio per AP
# ═══════════════════════════════════════════════════════════════════════════════
def plot_pdr(data):
    summary = data['summary']
    pdrs = [summary[str(i)]['avg_pdr'] for i in range(6)]

    fig, ax = plt.subplots(figsize=(8, 4))
    bars = ax.bar(AP_NAMES, pdrs, color=COLORS, alpha=0.85, edgecolor='white')
    for bar, val in zip(bars, pdrs):
        ax.text(bar.get_x()+bar.get_width()/2, bar.get_height()+0.1,
                f'{val:.1f}%', ha='center', va='bottom', fontsize=9)

    ax.axhline(y=90, color='red', linestyle='--', alpha=0.5, label='Min acceptable PDR (90%)')
    ax.set_ylim(85, 97); ax.set_ylabel('PDR (%)'); ax.set_title('Packet Delivery Ratio per Access Point')
    ax.legend(fontsize=8)
    save(fig, '02_pdr_per_ap.png')

# ═══════════════════════════════════════════════════════════════════════════════
# PLOT 3 — Connected Users Over Time (Time Series)
# ═══════════════════════════════════════════════════════════════════════════════
def plot_users_timeseries(rows):
    times = [r['time'] for r in rows]
    fig, ax = plt.subplots(figsize=(10, 5))
    lstyles = ['-','-','--','--',':',':']
    for i in range(6):
        vals = [r[f'ap{i}_connected'] for r in rows]
        ax.plot(times, vals, color=COLORS[i], linestyle=lstyles[i],
                linewidth=1.8, label=AP_NAMES[i])

    ax.set_xlabel('Time (s)'); ax.set_ylabel('Connected Users')
    ax.set_title('User Load per Access Point Over Time')
    ax.legend(loc='upper right', fontsize=8, ncol=2)
    ax.set_xlim(0, max(times))
    save(fig, '03_users_timeseries.png')

# ═══════════════════════════════════════════════════════════════════════════════
# PLOT 4 — Throughput Over Time (all APs)
# ═══════════════════════════════════════════════════════════════════════════════
def plot_throughput_timeseries(rows):
    times = [r['time'] for r in rows]
    fig, ax = plt.subplots(figsize=(10, 5))
    lstyles = ['-','-','--','--',':',':']
    for i in range(6):
        vals = [r[f'ap{i}_throughput'] for r in rows]
        ax.plot(times, vals, color=COLORS[i], linestyle=lstyles[i],
                linewidth=1.8, label=AP_NAMES[i], alpha=0.9)

    ax.set_xlabel('Time (s)'); ax.set_ylabel('Throughput (Mbps)')
    ax.set_title('Throughput per Access Point Over Time')
    ax.legend(loc='upper right', fontsize=8, ncol=2)
    ax.set_xlim(0, max(times))
    save(fig, '04_throughput_timeseries.png')

# ═══════════════════════════════════════════════════════════════════════════════
# PLOT 5 — RSSI Over Time
# ═══════════════════════════════════════════════════════════════════════════════
def plot_rssi_timeseries(rows):
    times = [r['time'] for r in rows]
    fig, ax = plt.subplots(figsize=(10, 5))
    lstyles = ['-','-','--','--',':',':']
    for i in range(6):
        vals = [r[f'ap{i}_rssi'] for r in rows]
        ax.plot(times, vals, color=COLORS[i], linestyle=lstyles[i],
                linewidth=1.8, label=AP_NAMES[i], alpha=0.9)

    ax.axhline(-75, color='red', linestyle='--', alpha=0.4, linewidth=1, label='Weak signal threshold (−75 dBm)')
    ax.set_xlabel('Time (s)'); ax.set_ylabel('RSSI (dBm)')
    ax.set_title('Signal Strength (RSSI) per AP Over Time')
    ax.legend(loc='lower right', fontsize=8, ncol=2)
    ax.set_xlim(0, max(times))
    save(fig, '05_rssi_timeseries.png')

# ═══════════════════════════════════════════════════════════════════════════════
# PLOT 6 — PDR Over Time
# ═══════════════════════════════════════════════════════════════════════════════
def plot_pdr_timeseries(rows):
    times = [r['time'] for r in rows]
    fig, ax = plt.subplots(figsize=(10, 5))
    lstyles = ['-','-','--','--',':',':']
    for i in range(6):
        vals = [r[f'ap{i}_pdr'] for r in rows]
        ax.plot(times, vals, color=COLORS[i], linestyle=lstyles[i],
                linewidth=1.8, label=AP_NAMES[i], alpha=0.9)

    ax.axhline(90, color='red', linestyle='--', alpha=0.4, linewidth=1, label='Min PDR target (90%)')
    ax.set_xlabel('Time (s)'); ax.set_ylabel('PDR (%)')
    ax.set_title('Packet Delivery Ratio per AP Over Time')
    ax.legend(loc='lower right', fontsize=8, ncol=2)
    ax.set_xlim(0, max(times)); ax.set_ylim(80, 100)
    save(fig, '06_pdr_timeseries.png')

# ═══════════════════════════════════════════════════════════════════════════════
# PLOT 7 — RSSI Bar Chart (avg per AP)
# ═══════════════════════════════════════════════════════════════════════════════
def plot_rssi_bar(data):
    summary = data['summary']
    rssis = [summary[str(i)]['avg_rssi'] for i in range(6)]
    bar_colors = ['#639922' if r>-65 else '#ba7517' if r>-75 else '#e24b4a' for r in rssis]

    fig, ax = plt.subplots(figsize=(8, 4))
    bars = ax.bar(AP_NAMES, rssis, color=bar_colors, alpha=0.85, edgecolor='white')
    for bar, val in zip(bars, rssis):
        ax.text(bar.get_x()+bar.get_width()/2, bar.get_height()-0.5,
                f'{val:.1f}', ha='center', va='top', fontsize=9, color='white', fontweight='bold')

    ax.axhline(-65, color='#639922', linestyle='--', alpha=0.6, label='Good signal (>−65 dBm)')
    ax.axhline(-75, color='#e24b4a', linestyle='--', alpha=0.6, label='Weak signal (<−75 dBm)')
    ax.set_ylabel('RSSI (dBm)'); ax.set_title('Average Signal Strength per Access Point')
    ax.legend(fontsize=8); ax.set_ylim(-80, -40)
    save(fig, '07_rssi_bar.png')

# ═══════════════════════════════════════════════════════════════════════════════
# PLOT 8 — User Load Distribution (Pie)
# ═══════════════════════════════════════════════════════════════════════════════
def plot_user_distribution(data):
    summary = data['summary']
    avgs = [summary[str(i)]['avg_connected'] for i in range(6)]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 5))
    wedges, texts, autotexts = ax1.pie(
        avgs, labels=AP_NAMES, colors=COLORS, autopct='%1.1f%%',
        startangle=140, wedgeprops={'edgecolor':'white','linewidth':1.5})
    for at in autotexts: at.set_fontsize(8)
    ax1.set_title('User Distribution Across APs')

    peaks = [summary[str(i)]['peak_connected'] for i in range(6)]
    x = np.arange(6)
    ax2.bar(x, avgs,  label='Average', color=[c+'cc' for c in COLORS], edgecolor='white')
    ax2.bar(x, peaks, alpha=0.35, label='Peak', color=COLORS, edgecolor='white')
    ax2.set_xticks(x); ax2.set_xticklabels(AP_NAMES, rotation=15, ha='right')
    ax2.set_ylabel('Users'); ax2.set_title('Avg vs Peak Connected Users')
    ax2.legend(fontsize=8)
    save(fig, '08_user_distribution.png')

# ═══════════════════════════════════════════════════════════════════════════════
# PLOT 9 — Campus Heatmap (2D layout)
# ═══════════════════════════════════════════════════════════════════════════════
def plot_campus_heatmap(data):
    summary = data['summary']

    ap_pos = [(100,150),(500,150),(100,350),(500,350),(200,500),(600,500)]
    ap_users = [summary[str(i)]['avg_connected'] for i in range(6)]

    fig, ax = plt.subplots(figsize=(10, 7))
    ax.set_xlim(0,700); ax.set_ylim(0,620); ax.set_aspect('equal')
    ax.set_facecolor('#f8f7f3')

    # Draw floors
    floor_rects = [
        (20, 30, 660, 170, 'Floor 1 (Library + Cafeteria)'),
        (20, 210, 660, 170, 'Floor 2 (Classrooms)'),
        (20, 390, 660, 180, 'Floor 3 (Lab + Admin)'),
    ]
    for x,y,w,h,label in floor_rects:
        rect = mpatches.FancyBboxPatch((x,y), w, h,
               boxstyle="round,pad=2", linewidth=1,
               edgecolor='#bbb', facecolor='white', alpha=0.8)
        ax.add_patch(rect)
        ax.text(x+8, y+h-12, label, fontsize=8, color='#888', va='top')

    # Heatmap blobs
    from matplotlib.colors import LinearSegmentedColormap
    cmap_high = LinearSegmentedColormap.from_list('h', ['#faeeda','#f09595','#e24b4a'], N=100)
    cmap_med  = LinearSegmentedColormap.from_list('m', ['#faeeda','#fac775','#ba7517'], N=100)
    cmap_low  = LinearSegmentedColormap.from_list('l', ['#eaf3de','#c0dd97','#639922'], N=100)

    for i,(px,py) in enumerate(ap_pos):
        u = ap_users[i]
        r = 80 + u*8
        norm_u = min(u/10, 1.0)
        if u >= 7:     col = cmap_high(norm_u)
        elif u >= 4:   col = cmap_med(norm_u)
        else:          col = cmap_low(norm_u)
        circle = plt.Circle((px, 620-py), r, color=col, alpha=0.4)
        ax.add_patch(circle)

    # AP icons
    for i,(px,py) in enumerate(ap_pos):
        cy = 620-py
        circle = plt.Circle((px,cy), 12, color='#185fa5', zorder=5)
        ax.add_patch(circle)
        ax.text(px, cy, 'AP', ha='center', va='center',
                color='white', fontsize=7, fontweight='bold', zorder=6)
        ax.text(px, cy-20, AP_NAMES[i], ha='center', va='top', fontsize=8, color='#333', zorder=6)
        ax.text(px, cy-30, f'{ap_users[i]:.1f} users', ha='center', va='top',
                fontsize=7, color='#666', zorder=6)

    # Signal range circles (dashed)
    for px,py in ap_pos:
        circle = plt.Circle((px, 620-py), 120, fill=False,
                             edgecolor='#185fa5', linestyle='--', linewidth=0.7, alpha=0.3)
        ax.add_patch(circle)

    ax.set_title('Campus WiFi Coverage Map — User Density Heatmap', fontsize=12, pad=10)
    ax.set_xlabel('Campus Width (m)'); ax.set_ylabel('Campus Depth (m)')
    ax.set_xticks(range(0,701,100)); ax.set_yticks(range(0,621,100))

    patches = [mpatches.Patch(color='#e24b4a',alpha=0.5,label='High density (>7)'),
               mpatches.Patch(color='#ba7517',alpha=0.5,label='Medium (4–7)'),
               mpatches.Patch(color='#639922',alpha=0.5,label='Low (<4)')]
    ax.legend(handles=patches, loc='upper right', fontsize=8)
    save(fig, '09_campus_heatmap.png')

# ═══════════════════════════════════════════════════════════════════════════════
# PLOT 10 — Summary Dashboard (4-panel)
# ═══════════════════════════════════════════════════════════════════════════════
def plot_dashboard(data, rows):
    summary = data['summary']
    times   = [r['time'] for r in rows]

    fig = plt.figure(figsize=(14, 9))
    gs  = GridSpec(2, 2, figure=fig, hspace=0.38, wspace=0.28)

    # Panel A: Throughput bar
    ax1 = fig.add_subplot(gs[0,0])
    avgs  = [summary[str(i)]['avg_throughput']  for i in range(6)]
    peaks = [summary[str(i)]['peak_throughput'] for i in range(6)]
    x = np.arange(6); w=0.35
    ax1.bar(x-w/2, avgs,  w, color='#378add', alpha=0.85, label='Avg')
    ax1.bar(x+w/2, peaks, w, color='#d85a30', alpha=0.85, label='Peak')
    ax1.set_xticks(x); ax1.set_xticklabels([n[:6] for n in AP_NAMES], fontsize=8)
    ax1.set_ylabel('Mbps'); ax1.set_title('A. Throughput per AP')
    ax1.legend(fontsize=7)

    # Panel B: PDR over time
    ax2 = fig.add_subplot(gs[0,1])
    lstyles = ['-','-','--','--',':',':']
    for i in range(6):
        vals = [r[f'ap{i}_pdr'] for r in rows]
        ax2.plot(times, vals, color=COLORS[i], linestyle=lstyles[i], linewidth=1.4, label=AP_NAMES[i])
    ax2.axhline(90, color='red', linestyle='--', alpha=0.4, linewidth=1)
    ax2.set_xlabel('Time (s)'); ax2.set_ylabel('PDR (%)'); ax2.set_title('B. PDR Over Time')
    ax2.legend(fontsize=6, ncol=2, loc='lower right'); ax2.set_ylim(80,100)

    # Panel C: Connected users over time
    ax3 = fig.add_subplot(gs[1,0])
    for i in range(6):
        vals = [r[f'ap{i}_connected'] for r in rows]
        ax3.plot(times, vals, color=COLORS[i], linestyle=lstyles[i], linewidth=1.4, label=AP_NAMES[i])
    ax3.set_xlabel('Time (s)'); ax3.set_ylabel('Users'); ax3.set_title('C. Connected Users Over Time')
    ax3.legend(fontsize=6, ncol=2, loc='upper right')

    # Panel D: RSSI bar
    ax4 = fig.add_subplot(gs[1,1])
    rssis = [summary[str(i)]['avg_rssi'] for i in range(6)]
    bar_colors = ['#639922' if r>-65 else '#ba7517' if r>-75 else '#e24b4a' for r in rssis]
    ax4.bar(AP_NAMES, rssis, color=bar_colors, alpha=0.85, edgecolor='white')
    ax4.axhline(-75, color='red', linestyle='--', alpha=0.5, linewidth=1)
    ax4.set_ylabel('dBm'); ax4.set_title('D. Avg RSSI per AP')
    ax4.set_xticklabels(AP_NAMES, rotation=20, ha='right', fontsize=8)
    ax4.set_ylim(-80, -40)

    fig.suptitle('Campus WiFi Network — Performance Analysis Dashboard', fontsize=13, fontweight='500', y=1.01)
    save(fig, '10_summary_dashboard.png')

# ── Main ──────────────────────────────────────────────────────────────────────
if __name__ == '__main__':
    print("Loading simulation data...")
    try:
        data = load_json()
        rows = load_csv()
    except FileNotFoundError:
        print("[!] Data not found. Run generate_sample_data.py first.")
        sys.exit(1)

    print("Generating plots...")
    plot_throughput(data)
    plot_pdr(data)
    plot_users_timeseries(rows)
    plot_throughput_timeseries(rows)
    plot_rssi_timeseries(rows)
    plot_rssi_bar(data)
    plot_user_distribution(data)
    plot_campus_heatmap(data)
    plot_dashboard(data, rows)

    print(f"\n[✓] All 10 plots saved to: {PLOT_DIR}")
