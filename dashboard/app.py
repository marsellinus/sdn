import requests
from flask import Flask, render_template, jsonify, request
import time
import json
import threading

app = Flask(__name__)

RYU_API_URL = "http://127.0.0.1:8080"

def get_topology():
    try:
        switches = requests.get(f"{RYU_API_URL}/v1.0/topology/switches").json()
        
        try:
            links = requests.get(f"{RYU_API_URL}/v1.0/topology/links").json()
        except:
            links = []
        
        try:
            hosts = requests.get(f"{RYU_API_URL}/v1.0/topology/hosts").json()
        except:
            hosts = []
        
        nodes = []
        edges = []
        
        print(f"[TOPO DEBUG] Switches: {len(switches)} found")
        print(f"[TOPO DEBUG] Links: {len(links)} found")
        print(f"[TOPO DEBUG] Hosts: {len(hosts)} found")
        
        # Buat mapping DPID untuk consistency
        dpid_map = {}
        switch_ports = {}  # Store port info untuk deteksi inter-switch link
        
        # Add all switches as nodes
        for switch in switches:
            dpid = switch['dpid']
            dpid_map[dpid] = dpid
            node_id = f"s{dpid}"
            nodes.append({"id": node_id, "label": f"Switch {dpid[-4:]}", "group": "switches"})
            print(f"[TOPO DEBUG] Added Switch node: {node_id}")
            
            # Store port information
            switch_ports[dpid] = {}
            for port in switch.get('ports', []):
                port_no = port['port_no']
                port_name = port.get('name', '')
                switch_ports[dpid][port_no] = port_name
        
        # Add all hosts as nodes
        for host in hosts:
            host_id = host['mac']
            label = host.get('ipv4', [host['mac']])[0] if host.get('ipv4') else host['mac']
            nodes.append({"id": host_id, "label": label, "group": "hosts"})
            print(f"[TOPO DEBUG] Added Host node: {host_id}")
            
            # Connect host to its switch port
            if host.get('port') and host['port'].get('dpid'):
                port_dpid = host['port']['dpid']
                switch_id = f"s{port_dpid}"
                edges.append({"from": host_id, "to": switch_id})
                print(f"[TOPO DEBUG] Added Host-Switch edge: {host_id} -> {switch_id}")
        
        # Add switch-to-switch links dari API
        for link in links:
            src_dpid = link['src']['dpid']
            dst_dpid = link['dst']['dpid']
            src_id = f"s{src_dpid}"
            dst_id = f"s{dst_dpid}"
            # Hanya add satu arah untuk menghindari duplikat
            if src_dpid < dst_dpid:
                edges.append({"from": src_id, "to": dst_id})
                print(f"[TOPO DEBUG] Added Switch-Switch edge: {src_id} -> {dst_id}")
        
        # Jika links kosong, gunakan heuristic: port dengan nama eth3 biasanya inter-switch
        if len(links) == 0 and len(switch_ports) > 1:
            print("[TOPO DEBUG] No links from API, using port name heuristic")
            switch_list = sorted(switch_ports.keys())
            for i in range(len(switch_list) - 1):
                src_id = f"s{switch_list[i]}"
                dst_id = f"s{switch_list[i+1]}"
                edges.append({"from": src_id, "to": dst_id})
                print(f"[TOPO DEBUG] Added heuristic Switch-Switch edge: {src_id} -> {dst_id}")
        
        print(f"[TOPO DEBUG] Total: {len(nodes)} nodes, {len(edges)} edges")
        return {"nodes": nodes, "edges": edges}
    except Exception as e:
        print(f"Error getting topology: {e}")
        import traceback
        traceback.print_exc()
        return {"nodes": [], "edges": []}

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/api/topology")
def api_topology():
    return jsonify(get_topology())

@app.route("/api/stats")
def api_stats():
    try:
        switches = requests.get(f"{RYU_API_URL}/stats/switches").json()
        total_switches = len(switches)
        
        total_flows = 0
        total_packets = 0
        total_bytes = 0
        
        if total_switches > 0:
            # We iterate over all valid switches instead of hardcoding "1"
            for dpid in switches:
                flow_stats = requests.get(f"{RYU_API_URL}/stats/flow/{dpid}").json()
                str_dpid = str(dpid)
                if str_dpid in flow_stats:
                    for flow in flow_stats[str_dpid]:
                        total_flows += 1
                        total_packets += flow['packet_count']
                        total_bytes += flow['byte_count']

        return jsonify({
            "switches": total_switches,
            "flows": total_flows,
            "packets": total_packets,
            "bytes": total_bytes,
        })
    except Exception as e:
        return jsonify({
            "error": str(e)
        })

@app.route("/api/control/block", methods=["POST"])
def block_traffic():
    data = request.json
    try:
        src_ip = data.get("src")
        dst_ip = data.get("dst")
        
        # Dapatkan daftar switch yang tersedia
        switches = requests.get(f"{RYU_API_URL}/stats/switches").json()
        if not switches or len(switches) == 0:
            return jsonify({"status": "Error", "message": "Tidak ada Switch yang terhubung"})
        
        # Gunakan switch pertama yang tersedia
        dpid = switches[0]
        
        rule = {
            "dpid": dpid, 
            "cookie": 1,
            "cookie_mask": 1,
            "table_id": 0,
            "idle_timeout": 30,
            "hard_timeout": 30,
            "priority": 11111,
            "flags": 1,
            "match":{
                "nw_src": src_ip,
                "nw_dst": dst_ip,
                "eth_type": 2048 # IPv4
            },
            "actions":[]
        }
        
        res = requests.post(f"{RYU_API_URL}/stats/flowentry/add", json=rule)
        return jsonify({"status": "Success", "message": f"Koneksi {src_ip} -> {dst_ip} berhasil diblokir"})
    except Exception as e:
        return jsonify({"status": "Error", "message": str(e)})

@app.route("/api/control/reset", methods=["POST"])
def reset_flows():
    try:
        # Dapatkan daftar switch yang tersedia
        switches = requests.get(f"{RYU_API_URL}/stats/switches").json()
        if not switches or len(switches) == 0:
            return jsonify({"status": "Error", "message": "Tidak ada Switch yang terhubung"})
        
        # Reset semua switch
        for dpid in switches:
            rule = {"dpid": dpid}
            requests.post(f"{RYU_API_URL}/stats/flowentry/clear", json=rule)
            
        return jsonify({"status": "Success", "message": f"Flow tables reset ({len(switches)} Switch)"})
    except Exception as e:
        return jsonify({"status": "Error", "message": str(e)})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
