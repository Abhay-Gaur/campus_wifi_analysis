#!/usr/bin/awk -f
# ============================================================
# NS2 Trace File Analyzer for Campus WiFi Simulation
# Usage: awk -f parse_trace.awk campus_wifi.tr > results.txt
# ============================================================
#
# NS2 New Trace Format:
# event  time  node_id  layer  flags  seq#  type  size  [fields...]
#
# Events:
#   s = sent, r = received, d = dropped, f = forwarded
# ============================================================

BEGIN {
    sent     = 0
    received = 0
    dropped  = 0
    forwarded = 0

    total_delay    = 0
    delay_count    = 0
    total_bytes    = 0
    start_time     = 99999
    end_time       = 0

    print "=================================================="
    print "  Campus WiFi Network - NS2 Trace Analysis"
    print "=================================================="
}

{
    # Fields in new NS2 trace format:
    # $1=event $2=time $3=node $4=layer $5=flags
    # $6=seq $7=type $8=size

    event  = $1
    time   = $2
    node   = $3
    layer  = $4
    pkttype = $7
    size   = $8

    # Track simulation time bounds
    if (time < start_time) start_time = time
    if (time > end_time)   end_time   = time

    # Count events
    if (event == "s") {
        sent++
        send_time[$6] = time     # Record send time by seq#
        packet_size[$6] = size
    }
    else if (event == "r") {
        received++
        total_bytes += size

        # Calculate end-to-end delay
        if ($6 in send_time) {
            delay = time - send_time[$6]
            if (delay >= 0) {
                total_delay += delay
                delay_count++
            }
            delete send_time[$6]
        }

        # Per-node receive count
        node_rx[node]++
    }
    else if (event == "d") {
        dropped++
        drop_reason[$5]++     # Breakdown by drop reason
    }
    else if (event == "f") {
        forwarded++
    }

    # Traffic type breakdown
    traffic_type[pkttype]++
}

END {
    sim_duration = end_time - start_time
    if (sim_duration <= 0) sim_duration = 1

    # Core metrics
    total_pkts     = sent
    pdr            = (total_pkts > 0) ? (received / sent) * 100 : 0
    plr            = (total_pkts > 0) ? (dropped / sent) * 100 : 0
    avg_delay      = (delay_count > 0) ? (total_delay / delay_count) * 1000 : 0
    throughput_bps = (total_bytes * 8) / sim_duration
    throughput_kbps = throughput_bps / 1000

    print ""
    print "--- SIMULATION SUMMARY ---"
    printf "  Simulation Duration : %.2f seconds\n", sim_duration
    print ""

    print "--- PACKET STATISTICS ---"
    printf "  Total Sent          : %d packets\n", sent
    printf "  Total Received      : %d packets\n", received
    printf "  Total Dropped       : %d packets\n", dropped
    printf "  Total Forwarded     : %d packets\n", forwarded
    print ""

    print "--- KEY PERFORMANCE METRICS ---"
    printf "  Packet Delivery Ratio (PDR)   : %.2f %%\n", pdr
    printf "  Packet Loss Rate   (PLR)      : %.2f %%\n", plr
    printf "  Average End-to-End Delay      : %.4f ms\n", avg_delay
    printf "  Network Throughput            : %.2f Kbps\n", throughput_kbps
    printf "  Total Data Transferred        : %.2f KB\n", total_bytes/1024
    print ""

    print "--- DROP REASON BREAKDOWN ---"
    for (reason in drop_reason) {
        printf "  %-20s : %d drops\n", reason, drop_reason[reason]
    }
    print ""

    print "--- TRAFFIC TYPE BREAKDOWN ---"
    for (t in traffic_type) {
        printf "  %-15s : %d packets\n", t, traffic_type[t]
    }
    print ""

    print "--- TOP 5 RECEIVING NODES ---"
    n = 0
    for (nd in node_rx) {
        node_list[n] = nd
        n++
    }
    # Simple sort top 5
    for (i = 0; i < n-1; i++) {
        for (j = i+1; j < n; j++) {
            if (node_rx[node_list[i]] < node_rx[node_list[j]]) {
                tmp = node_list[i]
                node_list[i] = node_list[j]
                node_list[j] = tmp
            }
        }
    }
    count = 0
    for (i = 0; i < n && count < 5; i++) {
        printf "  Node %-10s : %d packets received\n", node_list[i], node_rx[node_list[i]]
        count++
    }

    print ""
    print "=================================================="
    print "  Analysis Complete - See results.txt"
    print "=================================================="
}
