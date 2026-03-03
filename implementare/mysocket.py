import socket
import struct

addr_multicast = '224.0.0.9'
port = 520

#se creaza un socket pentru fiecare interfata
def creare_socket(ip_interfata):
    ##python.org
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP) # IPv4 și UDP
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

    s.bind(("", port))#ascultam 

    # Set the time-to-live for messages to 1 so they do not go past the
    # local network segment.
    ttl = struct.pack('b', 1)
    s.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, ttl)

    s.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_IF, socket.inet_aton(ip_interfata))

    #ma alatur la multicast
    #https://stackoverflow.com/questions/603852/how-do-you-udp-multicast-in-python
    mreq = socket.inet_aton(addr_multicast) + socket.inet_aton(ip_interfata)
    s.setsockopt(socket.IPPROTO_IP, socket.IP_ADD_MEMBERSHIP, mreq)

    # Set a timeout so the socket does not block indefinitely when trying
    # to receive data.
    s.settimeout(0.2)  ##(sursa: https://pymotw.com/2/socket/multicast.html)
    return s