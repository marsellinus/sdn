# SDN Network Management Project

Proyek ini adalah implementasi **Software-Defined Networking (SDN)** menggunakan Ryu Controller, Mininet, dan Dashboard berbasis Flask untuk simulasi dan visualisasi manajemen jaringan real-time. Dibuat sebagai proyek praktikum di universitas.

## 🎯 Deskripsi Singkat

Aplikasi ini menyediakan:
- **Visualisasi Topologi Jaringan**: Real-time network topology dengan 2 Switch dan 4 Host
- **Dashboard Statistik**: Monitoring paket, flow rules, bandwidth dalam grafik interaktif
- **Kontrol Firewall**: Blokir/unblock koneksi antar host melalui UI
- **REST API**: Komunikasi dua arah antara Ryu Controller dan Flask Dashboard

## 📁 Struktur Direktori

```text
project_sdn/
├── controller/
│   └── ryu_app.py           # Custom Ryu Controller (hybrid OF 1.0 & 1.3)
├── topology/
│   └── topology.py          # Mininet topology (2 Switch, 4 Host)
├── dashboard/
│   ├── app.py               # Flask backend & REST API
│   ├── templates/
│   │   └── index.html       # Dashboard UI (Tailwind CSS, Chart.js, Vis.js)
│   └── static/              # CSS, JS assets
├── cleanup.sh               # Script untuk membersihkan Mininet/Ryu
├── test_api.py              # Script untuk test Ryu API
└── README.md
```

## 🏗️ Arsitektur SDN

Proyek ini mengimplementasikan arsitektur SDN 3-layer (3-plane):

```
┌─────────────────────────────────────────┐
│  APPLICATION PLANE                      │
│  (Flask Dashboard - UI/UX)              │
│  - Monitoring (Stats, Charts)           │
│  - Control (Firewall Rules)             │
└─────────────────────────────────────────┘
            ↕ REST API (HTTP)
┌─────────────────────────────────────────┐
│  CONTROL PLANE                          │
│  (Ryu Controller - OpenFlow Manager)    │
│  - MAC Learning                         │
│  - Flow Rule Installation               │
│  - Topology Discovery                   │
└─────────────────────────────────────────┘
            ↕ OpenFlow Protocol
┌─────────────────────────────────────────┐
│  DATA PLANE                             │
│  (Mininet - Virtual Network)            │
│  - 2 OVS Switches (s1, s2)              │
│  - 4 Virtual Hosts (h1-h4)              │
│  - Packet Forwarding                    │
└─────────────────────────────────────────┘
```

### 📌 Peran Setiap Layer

**Application Plane (Flask Dashboard)**
- Memberikan interface user-friendly untuk monitoring dan kontrol
- Tidak perlu tahu detail teknis network, hanya "perintah level tinggi"
- Contoh: "Blokir koneksi 10.0.0.1 → 10.0.0.2"

**Control Plane (Ryu Controller)**
- Menerima event OpenFlow dari Switch (Packet-In, Flow-Removed, dll)
- Membuat keputusan routing dan membuat Flow Rules
- Mengekspos REST API untuk Application Plane berkomunikasi
- Menggunakan protokol OpenFlow (default port 6653)

**Data Plane (Mininet + OVS)**
- Emulator jaringan virtual yang menjalankan switch riil (OVS - Open vSwitch)
- Switch menjalankan Flow Table untuk forwarding paket
- Host adalah container virtual yang bisa melakukan ping, iperf, dll

### 🔄 Bagaimana Ryu Memproses OpenFlow Events

1. **Saat Switch baru terkoneksi**: Event `EventOFPSwitchFeatures` → Controller install table-miss flow entry
2. **Saat paket baru tiba di Switch**: Event `EventOFPPacketIn` → Controller:
   - Membaca MAC source dan incoming port
   - Mencari MAC destination di learned table
   - Jika belum dikenal: `FLOOD` ke semua port
   - Jika sudah dikenal: Install Flow-Mod rule "forward ke port X"
3. **Paket selanjutnya**: Switch langsung forward tanpa tanya Controller (forwarding di Data Plane)

### 📊 Bagaimana Monitoring & Kontrol Berjalan

**Monitoring (Dashboard → Ryu → Stats)**
```
Dashboard (every 3s) 
  ↓
GET /stats/flow/{dpid} 
  ↓
Ryu ofctl_rest (returns packet_count, byte_count)
  ↓
Flask parses & sends to frontend via /api/stats
  ↓
JavaScript updates Chart.js & stats cards
```

**Kontrol (Dashboard → Ryu → Flow Rules)**
```
User clicks "Blokir Koneksi" dengan IP src & dst
  ↓
POST /api/control/block (Flask)
  ↓
POST /stats/flowentry/add (Ryu API)
  ↓
Ryu sends OFPFlowMod with priority=11111, actions=[] (DROP)
  ↓
Switch installs rule & drops matching packets
```

## ✨ Fitur Utama Dashboard

### 1. **Network Topology Visualization** 🌐
- Fetch data dari Ryu: `/v1.0/topology/switches`, `/v1.0/topology/links`, `/v1.0/topology/hosts`
- Render dengan Vis.js (interactive force-directed graph)
- Nodes: Switch (biru) dan Host (hijau)
- Edges: Koneksi antar node (kabel)
- Update otomatis setiap 10 detik

### 2. **Traffic Monitoring Dashboard** 📈
- **Statistik Cards**: Total Switch, Flow Rules, Paket, Bytes
- **Line Chart**: Grafik real-time jumlah paket dan flow rules
- **Update frequency**: 3 detik
- Library: Chart.js (responsif dan smooth)

### 3. **Network Control Feature** 🔒
- **Blokir Koneksi**: Input IP source & destination, prioritas 11111 agar block lebih dahulu
- **Reset Flow Table**: Clear semua rules di semua switch
- **Firewall Rules**: Setiap rule timeout 30 detik (auto-remove)

## 🚀 Cara Instalasi & Menjalankan

### Prerequisites
Pastikan sudah install:
```bash
sudo apt-get update
sudo apt-get install -y mininet openvswitch-switch ryu-manager python3-flask python3-requests
```

### Step 0: Pembersihan (WAJIB jika ada proses lama)
```bash
sudo bash /home/cel/Documents/sdn/cleanup.sh
```

### Step 1: Jalankan Ryu Controller (Terminal 1)
**PASTIKAN Anda di direktori `/home/cel/Documents/sdn`**
```bash
cd /home/cel/Documents/sdn
ryu-manager ryu.app.simple_switch_13 ryu.app.ofctl_rest ryu.app.rest_topology
```

**Output yang diharapkan:**
```
loading app ryu.app.simple_switch_13
loading app ryu.app.ofctl_rest  
loading app ryu.app.rest_topology
started Web UI
```

### Step 2: Jalankan Mininet Topology (Terminal 2)
**Tunggu 2-3 detik setelah Ryu siap**
```bash
cd /home/cel/Documents/sdn
sudo python3 topology/topology.py
```

Saat Mininet CLI terbuka (`mininet>`), **LANGSUNG** ketik:
```bash
mininet> pingall
```

**Output yang diharapkan:**
```
*** Ping: testing ping reachability
h1 -> h2 h3 h4
h2 -> h1 h3 h4
h3 -> h1 h2 h4
h4 -> h1 h2 h3
*** Results: 0% dropped (12/12 received)
```

**✅ Jika 0% dropped = Switch sudah terhubung ke Ryu!**

### Step 3: Jalankan Flask Dashboard (Terminal 3)
```bash
cd /home/cel/Documents/sdn
python3 dashboard/app.py
```

**Output:**
```
* Running on http://0.0.0.0:5000
```

### Step 4: Akses Dashboard di Browser
Buka: `http://localhost:5000` atau `http://<IP-mesin>:5000`

**Anda akan melihat:**
- ✅ Topologi dengan 2 Switch (s1, s2) dan 4 Host (h1-h4)
- ✅ Garis (link) menghubungkan node
- ✅ Statistik kartu: Total Switch, Flow Rules, Packets, Bytes
- ✅ Grafik real-time traffic
- ✅ Form untuk blokir koneksi dan reset flow

## 🧪 Demo Fitur Control

### A. Test Koneksi Normal
Di Mininet CLI:
```bash
mininet> h1 ping h2
```
Output: Paket berhasil (Reply from h2)

### B. Blokir Koneksi via Dashboard
1. Buka Dashboard: `http://localhost:5000`
2. Scroll ke "Kontrol Jaringan" → "Aturan Firewall"
3. Masukkan:
   - **IP Sumber**: `10.0.0.1` (h1)
   - **IP Tujuan**: `10.0.0.2` (h2)
4. Klik **"Blokir Koneksi"**

### C. Verifikasi Blokir Bekerja
Di Mininet CLI:
```bash
mininet> h1 ping h2
```
Output: **100% packet loss** (koneksi terblokir!)

Ini membuktikan Firewall Rule bekerja. Rule akan auto-remove dalam 30 detik atau Anda bisa reset manual dengan tombol "Reset Tabel Flow".

## 🔧 Troubleshooting

### ❌ Error: "Port 6653 already in use"
```bash
sudo lsof -i :6653
sudo kill -9 <PID>
# atau gunakan cleanup script
sudo bash cleanup.sh
```

### ❌ Mininet: "100% dropped"
- Pastikan Ryu sudah fully start (tunggu 2-3 detik)
- Pastikan Ryu terminal menunjukkan "started Web UI"
- Jalankan `sudo mn -c` untuk bersihkan cache

### ❌ Dashboard: "Topologi kosong / Gada kabel"
- Jalankan `pingall` di Mininet agar topology discovery selesai
- Check Ryu API: `curl http://127.0.0.1:8080/v1.0/topology/switches`
- Check Flask logs untuk debug messages `[TOPO DEBUG]`

### ❌ Dashboard: "Tidak ada data statistik"
- Pastikan Ryu API accessible: `curl http://127.0.0.1:8080/stats/switches`
- Check Mininet: `pingall` untuk generate traffic dan flow
- Check Flask console untuk error messages

## 📚 Referensi API

### Ryu REST API Endpoints
```
GET  /v1.0/topology/switches    - Daftar switch yang connected
GET  /v1.0/topology/links       - Link antar switch
GET  /v1.0/topology/hosts       - Host yang terdeteksi
GET  /stats/switches            - List DPID yang aktif
GET  /stats/flow/{dpid}         - Flow statistics (packets, bytes)
POST /stats/flowentry/add       - Add flow rule
POST /stats/flowentry/clear     - Clear flow table
```

### Flask API Endpoints
```
GET  /                          - Dashboard UI
GET  /api/topology              - Return nodes & edges JSON
GET  /api/stats                 - Return network statistics
POST /api/control/block         - Block traffic (src_ip, dst_ip)
POST /api/control/reset         - Reset flow tables
```

## 📝 Kesimpulan

Aplikasi ini mendemonstrasikan:
- ✅ **Konsep SDN**: Separation of Control & Data Plane
- ✅ **OpenFlow**: Controller berkomunikasi dengan Switch via OpenFlow
- ✅ **Real-time Monitoring**: Live dashboard dengan update 3 detik
- ✅ **Network Control**: Firewall rules yang dapat dimanipulasi via UI
- ✅ **Networking Fundamentals**: MAC learning, Packet forwarding, Link discovery

Cocok untuk:
- 📚 Tugas akademik / Ujian praktikum
- 🔬 Research SDN & Network Management
- 🎓 Learning OpenFlow & Ryu Framework
- 💼 Demo Network Virtualization

---

**Dibuat oleh:** SDN Practicum Team  
**Date:** March 2026  
**Status:** ✅ Production Ready
