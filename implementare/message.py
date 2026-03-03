from Route import Route
from Router import Router
import time
import socket
import struct

addr = ('224.0.0.9', 520)
interval_update = 30 #intervalul la care se face update
def send_response(s, r, interface_name):
    #header RIP (command=2, version=2, 2 bytes trebuie sa fie 0)
    header = struct.pack("!BBH", 2, 2, 0)
    payload = b""#aceasta variabila reprezinta toate intrarile de intrare(route entry)

    #formatul pachetului RIP (route entry) -> AFI=2(ip), RT=0, ip address, masca, next hop si metrica
    for route in r.routing_table.values():
        if route.interface == interface_name:#split horizon
            continue
        payload += struct.pack(
            "!HH4s4s4sI",
            2, 0,
            socket.inet_aton(route.ip),
            socket.inet_aton(route.mask),
            socket.inet_aton(route.next_hop),
            route.metric
        )
    if payload:#daca exista info in payload(daca exista si alte rute in afara de cele a interfetelor)
        s.sendto(header + payload, addr)


#trimite request
def send_request(s):
    header = struct.pack("!BBH", 1, 2, 0)
    s.sendto(header, addr)#mesajul e in octeti


def get_msg(s, r, interface_name):
    try:
        dbytes, address = s.recvfrom(504)
        #504 = 4(heaader) + 20(cat are o intrare)*25(maxim 25 intrari
    except socket.timeout:
        return
    sender_ip = address[0]

    if len(dbytes) < 4:
        return#daca headerul e mai mic de 4 octeti

    #citim header
    cmd, version, _ = struct.unpack("!BBH", dbytes[:4])

    # REQUEST primit → trimitem tabela
    if cmd == 1:
        send_response(s, r, interface_name)

    # RESPONSE primit → procesam rutele
    elif cmd == 2:
        payload = dbytes[4:]#intrarile tabelului

        #aflam interfata
        out_iface = r.iface_for_neighbor(sender_ip)
        if out_iface is None:
            out_iface = interface_name

        while len(payload) >= 20:
            afi, _, ip, mask, nh, metric = struct.unpack("!HH4s4s4sI", payload[:20])

            if afi == 2:
                network = socket.inet_ntoa(ip)
                mask = socket.inet_ntoa(mask)
                # sender ca next-hop
                next_hop = sender_ip

                # folosim interfața corecta
                r.update(network, mask, metric, next_hop, out_iface)

            payload = payload[20:]


def update_30s(s, r, interface_name):
    last_update = time.time()
    while True:
        get_msg(s, r, interface_name)  # face update la rute
        if time.time()-last_update >= interval_update:
            send_response(s, r, interface_name) #trimite mesaj de update cu continutul tabelei de rutare
            last_update = time.time()