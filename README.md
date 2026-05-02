# Campus WiFi Network Performance Analysis
### Performance Engineering Lab Project

---

## Project Structure

```
campus_wifi_project/
├── ns2_scripts/
│   ├── campus_wifi.tcl        # NS2 simulation (30 users, 6 APs, 3 floors)
│   └── parse_trace.awk        # AWK trace file parser
├── python_analysis/
│   ├── generate_sample_data.py  # Generate simulation data (no NS2 needed)
│   ├── analyze_trace.py         # Parse real NS2 .tr trace file
│   ├── plot_results.py          # Generate all 10 performance graphs
│   └── weka_analysis.py         # Classification analysis (WEKA-equivalent)
├── sample_data/
│   ├── simulation_data.json     # Full simulation output
│   ├── timeseries.csv           # Per-AP time-series data
│   ├── campus_wifi.arff         # WEKA dataset (72 samples, 10 features)
│   └── plots/                   # All generated PNG graphs
└── README.md
```

---

## Setup

```bash
# Python dependencies
pip install matplotlib numpy scikit-learn --break-system-packages
```

---

## How to Run

### Option A — With NS2 installed

```bash
# Step 1: Run NS2 simulation
cd ns2_scripts/
ns campus_wifi.tcl

# Step 2: Parse trace with AWK
awk -f parse_trace.awk campus_wifi.tr > results.txt
cat results.txt

# Step 3: Deeper Python analysis on trace
cd ../python_analysis/
python3 analyze_trace.py ../ns2_scripts/campus_wifi.tr
```

### Option B — Without NS2 (use generated data)

```bash
cd python_analysis/

# Step 1: Generate simulation data
python3 generate_sample_data.py

# Step 2: Generate all performance plots
python3 plot_results.py

# Step 3: WEKA-style classification analysis
python3 weka_analysis.py
```

### Open in WEKA GUI

```
1. Open WEKA Explorer
2. Preprocess → Open file → sample_data/campus_wifi.arff
3. Classify → Choose → trees → J48   (Decision Tree)
4. Test: Cross-validation, 10 folds → Start
5. Also try: bayes/NaiveBayes, lazy/IBk, functions/SMO
```

---

## What is Simulated

| Parameter        | Value                       |
|------------------|-----------------------------|
| Campus size      | 800 × 600 meters            |
| Floors           | 3 (Library, Classrooms, Lab)|
| Access Points    | 6 (2 per floor)             |
| Mobile users     | 30 students                 |
| Simulation time  | 120 seconds                 |
| WiFi standard    | 802.11b (2.4 GHz)           |
| Routing protocol | AODV                        |
| Traffic types    | FTP, CBR (video), HTTP      |
| Channels used    | 1, 6, 11 (non-overlapping)  |

---

## Performance Metrics Analyzed

| Metric                    | Description                              |
|---------------------------|------------------------------------------|
| PDR (%)                   | Packet Delivery Ratio                    |
| PLR (%)                   | Packet Loss Rate                         |
| Throughput (Mbps)         | Data transferred per second              |
| RSSI (dBm)                | Received Signal Strength Indicator       |
| End-to-End Delay (ms)     | Avg packet travel time                   |
| Connected Users           | Users associated per AP                  |
| Congestion Level          | Low / Medium / High classification       |

---

## Plots Generated

| File                          | Description                    |
|-------------------------------|--------------------------------|
| 01_throughput_comparison.png  | Avg vs peak throughput per AP  |
| 02_pdr_per_ap.png             | PDR bar chart                  |
| 03_users_timeseries.png       | User load over 120s            |
| 04_throughput_timeseries.png  | Throughput over 120s           |
| 05_rssi_timeseries.png        | Signal strength over 120s      |
| 07_rssi_bar.png               | Avg RSSI per AP                |
| 08_user_distribution.png      | Pie + bar user distribution    |
| 09_campus_heatmap.png         | 2D coverage/density heatmap    |
| 10_summary_dashboard.png      | 4-panel summary                |
| 11_feature_importance.png     | Random Forest feature ranks    |
| 12_algorithm_comparison.png   | Classifier accuracy comparison |
| 13_decision_tree.png          | Decision tree visualization    |
| cm_*.png                      | Confusion matrices (5 models)  |

---

## Classification Results (WEKA-equivalent)

| Algorithm        | CV Accuracy |
|------------------|-------------|
| Decision Tree    | 90.3%       |
| Naive Bayes      | 87.3%       |
| Random Forest    | 90.2%       |
| KNN (k=3)        | 84.6%       |
| SVM (RBF)        | 62.3%       |

**Best model:** Decision Tree with key rule:
- If `connected_users > 7.35` → **High** congestion
- If `throughput > 46 Mbps` AND `users ≤ 7.35` → **Medium**
- Else → **Low**

---

## Key Findings

1. **Cafeteria AP most congested** — 7+ streaming users, PDR drops to 90.8%
2. **Classroom-B underutilized** — only 1.1 avg users vs Classroom-A's 7.8
3. **Channel overlap** — Library and Classroom-B both on CH1 → interference
4. **Admin AP weak signal** — RSSI −67.9 dBm, near deassociation threshold
5. **Lab performs well** — stable FTP traffic, PDR 93.8%, good RSSI

## Recommendations

- Add 5 GHz AP to Cafeteria for video streaming offload
- Move Classroom-B to CH6 to eliminate overlap with Library
- Reposition Admin AP toward Floor 3 center
- Enable band steering to balance Classroom-A and Classroom-B load
