# ============================================================
# Campus WiFi Network Performance Simulation
# Tool: NS2 (Network Simulator 2)
# Author: Performance Engineering Lab
# Description: Simulates a 3-floor campus building with
#              multiple access points and mobile users
# ============================================================

# ---- Global Parameters ----
set val(chan)         Channel/WirelessChannel    ;# Channel type
set val(prop)         Propagation/TwoRayGround   ;# Radio propagation model
set val(netif)        Phy/WirelessPhy            ;# Network interface type
set val(mac)          Mac/802_11                 ;# MAC type (WiFi 802.11)
set val(ifq)          Queue/DropTail/PriQueue    ;# Interface queue type
set val(ll)           LL                         ;# Link layer type
set val(ant)          Antenna/OmniAntenna        ;# Antenna model
set val(ifqlen)       50                         ;# Max queue length in packets
set val(nn)           30                         ;# Number of mobile nodes (students)
set val(ap)           6                          ;# Number of Access Points
set val(rp)           AODV                       ;# Routing Protocol
set val(x)            800                        ;# Topology X dimension (meters)
set val(y)            600                        ;# Topology Y dimension (meters)
set val(stop)         120.0                      ;# Simulation time (seconds)
set val(energymodel)  EnergyModel                ;# Energy model
set val(initialenergy) 100.0                     ;# Initial energy in Joules

# ---- Output Files ----
set tracefile [open "campus_wifi.tr" w]
set namfile   [open "campus_wifi.nam" w]

# ---- Create Simulator ----
set ns [new Simulator]
$ns use-newtrace

$ns trace-all $tracefile
$ns namtrace-all-wireless $namfile $val(x) $val(y)

# ---- Terrain Setup ----
set topo [new Topography]
$topo load_flatgrid $val(x) $val(y)

# ---- God Object (Global Tracking) ----
set god_ [create-god [expr $val(nn) + $val(ap)]]

# ---- Configure 802.11 PHY Parameters ----
# Simulating indoor WiFi with reduced range
Phy/WirelessPhy set Pt_ 0.01         ;# Transmission power (10mW indoor)
Phy/WirelessPhy set freq_ 2.4e9      ;# 2.4 GHz WiFi band
Phy/WirelessPhy set RXThresh_ 3.65e-10
Phy/WirelessPhy set CSThresh_ [expr 10*3.65e-10]
Mac/802_11 set dataRate_ 11Mb        ;# 802.11b - 11 Mbps
Mac/802_11 set basicRate_ 1Mb

# ---- Node Configuration ----
$ns node-config \
    -adhocRouting   $val(rp) \
    -llType         $val(ll) \
    -macType        $val(mac) \
    -ifqType        $val(ifq) \
    -ifqLen         $val(ifqlen) \
    -antType        $val(ant) \
    -propType       $val(prop) \
    -phyType        $val(netif) \
    -channelType    $val(chan) \
    -topoInstance   $topo \
    -agentTrace     ON \
    -routerTrace    ON \
    -macTrace       ON \
    -movementTrace  ON \
    -energyModel    $val(energymodel) \
    -initialEnergy  $val(initialenergy) \
    -txPower        0.01 \
    -rxPower        0.008

# ============================================================
# CREATE ACCESS POINTS (Fixed Nodes - 3 floors, 2 APs each)
# ============================================================
# Floor 1: AP0 (Library), AP1 (Cafeteria)
# Floor 2: AP2 (Classrooms Left), AP3 (Classrooms Right)
# Floor 3: AP4 (Lab), AP5 (Admin)

set ap_positions {
    {100 150}
    {500 150}
    {100 350}
    {500 350}
    {200 500}
    {600 500}
}

for {set i 0} {$i < $val(ap)} {incr i} {
    set ap_($i) [$ns node]
    $ap_($i) random-motion 0    ;# APs are stationary
    set pos [lindex $val(ap_positions) $i]
    $ap_($i) set X_ [lindex $pos 0]
    $ap_($i) set Y_ [lindex $pos 1]
    $ap_($i) set Z_ 0.0
}

# ============================================================
# CREATE MOBILE NODES (Students moving around campus)
# ============================================================
for {set i 0} {$i < $val(nn)} {incr i} {
    set node_($i) [$ns node]
    $node_($i) random-motion 0

    # Random initial positions inside campus
    $node_($i) set X_ [expr {rand() * $val(x)}]
    $node_($i) set Y_ [expr {rand() * $val(y)}]
    $node_($i) set Z_ 0.0
}

# ============================================================
# MOBILITY PATTERNS - Students walking between areas
# ============================================================
# Simulate students moving between: Library, Classrooms, Lab, Cafeteria

# Movement scenarios start at time 5.0
set move_start 5.0

# Group 1: Students going to Library (Floor 1)
for {set i 0} {$i < 5} {incr i} {
    $ns at $move_start "$node_($i) setdest 100 150 1.2"   ;# Walk to Library AP
    $ns at 40.0 "$node_($i) setdest 300 300 1.5"          ;# Move to center
    $ns at 80.0 "$node_($i) setdest 500 150 1.0"          ;# Move to Cafeteria
}

# Group 2: Students attending class (Floor 2)
for {set i 5} {$i < 12} {incr i} {
    $ns at $move_start "$node_($i) setdest 200 350 1.0"
    $ns at 35.0 "$node_($i) setdest 450 350 0.8"
    $ns at 70.0 "$node_($i) setdest 100 350 1.2"
}

# Group 3: Lab students (Floor 3)
for {set i 12} {$i < 18} {incr i} {
    $ns at $move_start "$node_($i) setdest 200 500 0.5"    ;# Mostly stationary in lab
    $ns at 60.0 "$node_($i) setdest 600 500 0.8"
    $ns at 90.0 "$node_($i) setdest 200 500 0.5"
}

# Group 4: Roaming students (anywhere in campus)
for {set i 18} {$i < 25} {incr i} {
    $ns at $move_start "$node_($i) setdest [expr {rand()*800}] [expr {rand()*600}] 2.0"
    $ns at 30.0 "$node_($i) setdest [expr {rand()*800}] [expr {rand()*600}] 1.5"
    $ns at 60.0 "$node_($i) setdest [expr {rand()*800}] [expr {rand()*600}] 2.5"
    $ns at 90.0 "$node_($i) setdest [expr {rand()*800}] [expr {rand()*600}] 1.0"
}

# Group 5: Cafeteria users (stationary, high traffic - streaming)
for {set i 25} {$i < $val(nn)} {incr i} {
    $ns at $move_start "$node_($i) setdest 500 150 0.3"
    $ns at 70.0 "$node_($i) setdest 400 200 0.5"
}

# ============================================================
# TRAFFIC GENERATION
# Types: FTP (file downloads), CBR (video streaming), HTTP (browsing)
# ============================================================

# --- FTP Traffic (Library users downloading study material) ---
for {set i 0} {$i < 5} {incr i} {
    set tcp_($i) [new Agent/TCP]
    set sink_($i) [new Agent/TCPSink]
    $ns attach-agent $node_($i) $tcp_($i)
    $ns attach-agent $ap_(0) $sink_($i)
    $ns connect $tcp_($i) $sink_($i)

    set ftp_($i) [new Application/FTP]
    $ftp_($i) attach-agent $tcp_($i)
    $ns at 10.0 "$ftp_($i) start"
    $ns at 100.0 "$ftp_($i) stop"
}

# --- CBR Traffic (Video streaming in cafeteria) ---
for {set i 25} {$i < $val(nn)} {incr i} {
    set udp_($i) [new Agent/UDP]
    set null_($i) [new Agent/Null]
    $ns attach-agent $node_($i) $udp_($i)
    $ns attach-agent $ap_(1) $null_($i)
    $ns connect $udp_($i) $null_($i)

    set cbr_($i) [new Application/Traffic/CBR]
    $cbr_($i) set packetSize_ 1024        ;# 1KB packets
    $cbr_($i) set interval_ 0.02          ;# 50 packets/sec = ~400 Kbps per user
    $cbr_($i) attach-agent $udp_($i)
    $ns at 15.0 "$cbr_($i) start"
    $ns at 115.0 "$cbr_($i) stop"
}

# --- TCP Traffic (Lab computers - file uploads) ---
for {set i 12} {$i < 18} {incr i} {
    set tcp2_($i) [new Agent/TCP/Reno]
    set sink2_($i) [new Agent/TCPSink/DelAck]
    $ns attach-agent $node_($i) $tcp2_($i)
    $ns attach-agent $ap_(4) $sink2_($i)
    $ns connect $tcp2_($i) $sink2_($i)

    set ftp2_($i) [new Application/FTP]
    $ftp2_($i) attach-agent $tcp2_($i)
    $ns at 20.0 "$ftp2_($i) start"
    $ns at 110.0 "$ftp2_($i) stop"
}

# ============================================================
# SIMULATION CONTROL
# ============================================================

# NAM visualization colors for different node types
for {set i 0} {$i < $val(ap)} {incr i} {
    $ns initial_node_pos $ap_($i) 30    ;# APs shown larger
    $ap_($i) color blue
}

for {set i 0} {$i < $val(nn)} {incr i} {
    $ns initial_node_pos $node_($i) 10
}

# Finish procedure
proc finish {} {
    global ns tracefile namfile
    $ns flush-trace
    close $tracefile
    close $namfile

    puts "==================================================="
    puts " Simulation Complete!"
    puts " Trace file: campus_wifi.tr"
    puts " NAM file:   campus_wifi.nam"
    puts " Run analysis: python3 analyze_trace.py"
    puts "==================================================="

    exec nam campus_wifi.nam &
    exit 0
}

$ns at $val(stop) "finish"
$ns at $val(stop) "$ns halt"

puts "Starting Campus WiFi Simulation..."
puts "Nodes: $val(nn) students + $val(ap) Access Points"
puts "Area: $val(x) x $val(y) meters"
puts "Duration: $val(stop) seconds"
puts "Routing: $val(rp)"

$ns run
