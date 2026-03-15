from mininet.topo import Topo
from mininet.net import Mininet
from mininet.node import RemoteController, OVSSwitch
from mininet.cli import CLI
from mininet.log import setLogLevel

class TreeTopology(Topo):
    def build(self):
        # Tambahkan 2 Switch (hilangkan args openflow13 agar cocok dengan switch lokal di VM ini)
        s1 = self.addSwitch('s1')
        s2 = self.addSwitch('s2')

        # Tambahkan 4 Host
        h1 = self.addHost('h1', ip='10.0.0.1/24', mac='00:00:00:00:00:01')
        h2 = self.addHost('h2', ip='10.0.0.2/24', mac='00:00:00:00:00:02')
        h3 = self.addHost('h3', ip='10.0.0.3/24', mac='00:00:00:00:00:03')
        h4 = self.addHost('h4', ip='10.0.0.4/24', mac='00:00:00:00:00:04')

        # Hubungkan Host ke Switch
        self.addLink(h1, s1)
        self.addLink(h2, s1)
        self.addLink(h3, s2)
        self.addLink(h4, s2)

        # Hubungkan Switch s1 dan s2
        self.addLink(s1, s2)

def run():
    topo = TreeTopology()
    # Gunakan lambda function untuk menciptakan default controller yang tidak ada
    # controller=lambda name: None membuat Mininet tidak membuat auto controller
    net = Mininet(topo=topo, controller=lambda name: None)
    
    # Hubungkan ke Ryu Controller pada port 6653 (default OpenFlow)
    c0 = net.addController('c0', controller=RemoteController, ip='127.0.0.1', port=6653)
    
    net.start()
    
    print("*** Network Starting ***")
    print("*** Tips: Jalankan 'pingall' untuk trafik yang nyata")
    CLI(net)
    net.stop()

if __name__ == '__main__':
    setLogLevel('info')
    run()
