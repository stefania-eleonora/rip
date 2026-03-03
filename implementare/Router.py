import ipaddress
import time
from Route import Route

class Router:
    def __init__(self, interfaces):
        self.interfaces = interfaces # lista de interfete
        self.routing_table = {} # tabela de rutare dictionar cu cheia (ip address, masca) si val de tip Route

   #routerul isi invata singur retelele conectate direct si adauga in tabela
    #partea de extragere a mastii retelei: https://stackoverflow.com/questions/50867435/get-subnet-from-ip-address
    def add_direct(self, ip, mask):
        net = ipaddress.ip_network(f"{ip}/{mask}", strict = False)#addr de retea
        key = (str(net.network_address), mask)

        self.routing_table[key] = Route(str(net.network_address), mask, 1, "0.0.0.0", ip, direct=True)

    #determina interfata locala corecta prin care ajungem la vecinul care a trimis pachetul RIP
    def iface_for_neighbor(self, neighbor_ip):
        for (net, mask), r in self.routing_table.items():#parcurg rutele
            if r.direct:#daca e ruta directa
                netw = ipaddress.IPv4Network(f"{net}/{mask}")
                if ipaddress.IPv4Address(neighbor_ip) in netw:#daca adresa vecinului se afla in reteaua respectiva
                    return r.interface#returnez interfata
        return None#altfel nu e vecin


    def update(self, network, mask, metric, next_hop, interface):
        metric = min(metric + 1, 16)
        key = (network, mask)
        # daca nu am ruta, adaug
        if key not in self.routing_table:
            self.routing_table[key] = Route(network, mask, metric, next_hop, interface)
            return

        r = self.routing_table[key]
        if r.direct:
            return # daca ruta e directa, nu o schimb

        # daca vine de la acelasi next-hop -> doar refresh
        if next_hop == r.next_hop:
            r.metric = metric
            r.timeout = time.time() + 180
            return

        # daca vine de la alt next-hop -> acceptam doar daca e mai bun
        if metric < r.metric:
            r.metric = metric
            r.next_hop = next_hop
            r.interface = interface
            r.timeout = time.time() + 180

    #verificam rutele invatate, daca au trecut 180s fara update => metrica=16 (unreachable)
    def is_invalid(self):
        now = time.time()
        for r in self.routing_table.values():
            if r.direct:
                continue
            if now > r.timeout:
                r.metric = 16