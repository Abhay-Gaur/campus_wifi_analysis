#!/usr/bin/env python3
"""
weka_analysis.py
Performs WEKA-equivalent data mining on campus WiFi dataset.
Classifies congestion level using Decision Tree, Naive Bayes, Random Forest.
Mirrors what WEKA Explorer would show.
Usage: python3 weka_analysis.py
"""

import os, json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from sklearn.tree import DecisionTreeClassifier, export_text, plot_tree
from sklearn.naive_bayes import GaussianNB
from sklearn.ensemble import RandomForestClassifier
from sklearn.neighbors import KNeighborsClassifier
from sklearn.svm import SVC
from sklearn.model_selection import cross_val_score, StratifiedKFold
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import (classification_report, confusion_matrix,
                              ConfusionMatrixDisplay)
from sklearn.inspection import permutation_importance

BASE     = os.path.dirname(os.path.abspath(__file__))
# DATA_DIR = os.path.join(BASE, '..', 'sample_data')
DATA_DIR = BASE
PLOT_DIR = os.path.join(DATA_DIR, 'plots')
os.makedirs(PLOT_DIR, exist_ok=True)

# ── Load ARFF-style data manually ─────────────────────────────────────────────
def load_arff():
    filepath = os.path.join(DATA_DIR, 'campus_wifi.arff')
    rows = []
    in_data = False
    with open(filepath) as f:
        for line in f:
            line = line.strip()
            if line.lower() == '@data':
                in_data = True
                continue
            if not in_data or not line or line.startswith('%'):
                continue
            parts = [p.strip() for p in line.split(',')]
            if len(parts) == 11:
                rows.append(parts)

    zone_map  = {'Library':0,'Cafeteria':1,'Classroom-A':2,'Classroom-B':3,'Lab':4,'Admin':5}
    floor_map = {'1':0,'2':1,'3':2}
    slot_map  = {'Morning':0,'Afternoon':1,'Evening':2}
    chan_map  = {'1':0,'6':1,'11':2}
    traf_map  = {'FTP':0,'CBR':1,'HTTP':2}
    cong_map  = {'Low':0,'Medium':1,'High':2}

    X, y = [], []
    for r in rows:
        feat = [
            zone_map[r[0]], floor_map[r[1]], slot_map[r[2]],
            float(r[3]),    # connected_users
            float(r[4]),    # throughput_mbps
            float(r[5]),    # rssi_dbm
            float(r[6]),    # pdr_percent
            float(r[7]),    # packet_loss
            chan_map[r[8]], # channel
            traf_map[r[9]], # traffic_type
        ]
        X.append(feat)
        y.append(cong_map[r[10]])

    FEAT_NAMES = ['ap_zone','floor','time_slot','connected_users',
                  'throughput','rssi','pdr','packet_loss','channel','traffic_type']
    CLASS_NAMES = ['Low','Medium','High']
    return np.array(X), np.array(y), FEAT_NAMES, CLASS_NAMES

# ── Evaluate one model ─────────────────────────────────────────────────────────
def evaluate(name, model, X, y, class_names):
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    scores = cross_val_score(model, X, y, cv=cv, scoring='accuracy')
    model.fit(X, y)
    y_pred = model.predict(X)

    print(f"\n{'='*55}")
    print(f"  {name}")
    print(f"{'='*55}")
    print(f"  10-fold CV Accuracy : {scores.mean()*100:.1f}% ± {scores.std()*100:.1f}%")
    print(f"  Training Accuracy   : {(y==y_pred).mean()*100:.1f}%")
    print()
    print(classification_report(y, y_pred, target_names=class_names))
    return model, scores

# ── Plot confusion matrix ──────────────────────────────────────────────────────
def plot_conf_matrix(model, X, y, class_names, title, fname):
    y_pred = model.predict(X)
    cm = confusion_matrix(y, y_pred)
    fig, ax = plt.subplots(figsize=(5,4))
    disp = ConfusionMatrixDisplay(cm, display_labels=class_names)
    disp.plot(ax=ax, cmap='Blues', colorbar=False)
    ax.set_title(title, fontsize=10)
    path = os.path.join(PLOT_DIR, fname)
    fig.savefig(path, bbox_inches='tight', dpi=120)
    plt.close(fig)
    print(f"  [✓] {fname}")

# ── Plot feature importance ────────────────────────────────────────────────────
def plot_feature_importance(rf_model, feat_names):
    importances = rf_model.feature_importances_
    idx = np.argsort(importances)[::-1]

    fig, ax = plt.subplots(figsize=(8,4))
    colors = ['#378add' if i < 3 else '#888780' for i in range(len(feat_names))]
    sorted_colors = [colors[i] for i in idx]
    ax.bar(range(len(feat_names)), importances[idx], color=sorted_colors, alpha=0.85)
    ax.set_xticks(range(len(feat_names)))
    ax.set_xticklabels([feat_names[i] for i in idx], rotation=35, ha='right', fontsize=9)
    ax.set_ylabel('Importance Score')
    ax.set_title('Feature Importance — Random Forest (Congestion Prediction)')
    ax.spines['top'].set_visible(False); ax.spines['right'].set_visible(False)
    ax.grid(axis='y', alpha=0.3, linestyle='--')
    path = os.path.join(PLOT_DIR, '11_feature_importance.png')
    fig.savefig(path, bbox_inches='tight', dpi=120)
    plt.close(fig)
    print(f"  [✓] 11_feature_importance.png")

# ── Plot algorithm comparison ──────────────────────────────────────────────────
def plot_algorithm_comparison(results):
    names  = list(results.keys())
    means  = [results[n]['mean']*100 for n in names]
    stds   = [results[n]['std']*100  for n in names]

    fig, ax = plt.subplots(figsize=(8,4))
    colors = ['#378add','#d85a30','#1d9e75','#ba7517','#7f77dd']
    bars = ax.bar(names, means, color=colors[:len(names)], alpha=0.85,
                  yerr=stds, capsize=4, error_kw={'linewidth':1.2}, edgecolor='white')
    for bar, m in zip(bars, means):
        ax.text(bar.get_x()+bar.get_width()/2, bar.get_height()+0.5,
                f'{m:.1f}%', ha='center', va='bottom', fontsize=9)
    ax.set_ylabel('Accuracy (%)'); ax.set_ylim(60, 105)
    ax.set_title('WEKA-style Algorithm Comparison — Congestion Classification')
    ax.spines['top'].set_visible(False); ax.spines['right'].set_visible(False)
    ax.grid(axis='y', alpha=0.3, linestyle='--')
    path = os.path.join(PLOT_DIR, '12_algorithm_comparison.png')
    fig.savefig(path, bbox_inches='tight', dpi=120)
    plt.close(fig)
    print(f"  [✓] 12_algorithm_comparison.png")

# ── Plot Decision Tree ─────────────────────────────────────────────────────────
def plot_decision_tree(dt_model, feat_names, class_names):
    fig, ax = plt.subplots(figsize=(14, 7))
    plot_tree(dt_model, max_depth=3, feature_names=feat_names,
              class_names=class_names, filled=True, rounded=True,
              fontsize=8, ax=ax, impurity=False,
              proportion=False)
    ax.set_title('Decision Tree (max depth=3) — Congestion Level Classifier')
    path = os.path.join(PLOT_DIR, '13_decision_tree.png')
    fig.savefig(path, bbox_inches='tight', dpi=100)
    plt.close(fig)
    print(f"  [✓] 13_decision_tree.png")

# ── Print Decision Tree rules (WEKA style) ─────────────────────────────────────
def print_tree_rules(dt_model, feat_names, class_names):
    rules = export_text(dt_model, feature_names=feat_names, max_depth=4)
    print("\n=== DECISION TREE RULES (WEKA J48 style) ===")
    print(rules)

# ── Main ──────────────────────────────────────────────────────────────────────
if __name__ == '__main__':
    print("Loading campus_wifi.arff ...")
    X, y, feat_names, class_names = load_arff()
    print(f"  Samples: {len(X)}  Features: {len(feat_names)}  Classes: {class_names}")

    print("\n=== RUNNING CLASSIFIERS ===")

    models = {
        'Decision Tree (J48)':  DecisionTreeClassifier(max_depth=5, random_state=42),
        'Naive Bayes':          GaussianNB(),
        'Random Forest':        RandomForestClassifier(n_estimators=100, random_state=42),
        'KNN (k=3)':            KNeighborsClassifier(n_neighbors=3),
        'SVM (RBF)':            SVC(kernel='rbf', C=1.0, random_state=42),
    }

    results = {}
    fitted  = {}
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)

    for name, model in models.items():
        fitted_model, scores = evaluate(name, model, X, y, class_names)
        results[name] = {'mean': scores.mean(), 'std': scores.std()}
        fitted[name]  = fitted_model

    # Print best model
    best = max(results, key=lambda k: results[k]['mean'])
    print(f"\n[✓] Best classifier: {best}  ({results[best]['mean']*100:.1f}% accuracy)")

    # Decision tree rules
    print_tree_rules(fitted['Decision Tree (J48)'], feat_names, class_names)

    print("\n=== GENERATING WEKA-STYLE PLOTS ===")
    for name, model in fitted.items():
        safe = name.replace(' ','_').replace('(','').replace(')','').replace('/','')
        plot_conf_matrix(model, X, y, class_names,
                         f'Confusion Matrix — {name}',
                         f'cm_{safe}.png')

    plot_feature_importance(fitted['Random Forest'], feat_names)
    plot_algorithm_comparison(results)
    plot_decision_tree(fitted['Decision Tree (J48)'], feat_names, class_names)

    # Save summary
    summary_path = os.path.join(DATA_DIR, 'classification_summary.json')
    with open(summary_path, 'w') as f:
        json.dump({k: {'accuracy_pct': round(v['mean']*100,2),
                       'std_pct':      round(v['std']*100,2)}
                   for k,v in results.items()}, f, indent=2)
    print(f"\n[✓] Summary saved: {summary_path}")
    print(f"[✓] All WEKA analysis plots saved to: {PLOT_DIR}")
