import psutil
import socket

#functie care returneaza lista de interfete cu adrese pentru un router
def get_router_interface():
    interfaces = []

    ##https://pypi.org/project/psutil/
    #psutil.net_if_addrs() dict cu [nume]:adresa
    for nume, addrs in psutil.net_if_addrs().items():
        if nume == "lo":  # ignor loopback, interfata pentru linux
            continue
        if nume == "enp0s3": #ignor interfata NAT
            continue
        for addr in addrs:
            if addr.family == socket.AF_INET:
                interfaces.append((nume, addr.address, addr.netmask))

    return interfaces
