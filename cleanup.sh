#!/bin/bash
# Script untuk membersihkan Mininet dan Ryu Controller

echo "=== Membersihkan SDN Environment ==="

# Matikan semua Mininet proses
echo "1. Membersihkan Mininet..."
sudo mn -c

# Kill Ryu processes
echo "2. Killing Ryu processes..."
sudo pkill -9 ryu-manager
sudo pkill -9 python3

# Kill semua OVS controller
echo "3. Killing OVS controller..."
sudo pkill -9 ovs-testcontroller

# Tunggu sebentar
sleep 2

# Pastikan port 6653 bebas
echo "4. Memastikan port 6653 bebas..."
lsof -i :6653 | grep -v COMMAND | awk '{print $2}' | xargs -r kill -9

echo "=== Cleanup selesai! ==="
