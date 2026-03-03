import time

class Route:
    def __init__(self, ip, mask, metric, next_hop, interface, direct=False):
        self.ip = ip
        self.mask = mask
        self.metric = metric
        self.next_hop = next_hop
        self.interface = interface
        self.direct=direct#parametru care precizeaza daca ruta e directa sau trece prin alte routere
        self.timeout=None if direct else time.time() + 180 #rutele directe nu expira, daca nu e ruta directa expira in 180 sec