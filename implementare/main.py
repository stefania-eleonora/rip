from Router import Router
import time
import threading
import interfaces
import mysocket
import message

#mecanismul de invalidare a rutelor, se previne utilizarea unor informatii de rutare vechi
def timeout_loop(router):
    while True:
        router.is_invalid()
        time.sleep(1)

if __name__ == '__main__':
    router_name = input("numele routerului: ")
    interfaces_list = interfaces.get_router_interface()
    router = Router(interfaces_list) #extrag numele interfetelor si init routerul cu ele

    #adaugam ruterele direct conectate
    for name, ip, mask in interfaces_list:
        router.add_direct(ip, mask)


    threading.Thread(target=timeout_loop, args=(router,), daemon=True).start()

    sockets = {}

    for name, ip, mask in interfaces_list:
        s = mysocket.creare_socket(ip)
        sockets[name] = s
        threading.Thread(target=message.update_30s, args=(s, router, ip), daemon=True).start() #thread care asculta pachete si trimite response cu tabela

    print(f"Router {router_name} pornit")
    print("Interfete:", interfaces_list)


    #afisare tabela
    while True:

        print("\nTABELA DE RUTARE")

        if not router.routing_table:
            print("Tabela goala")
        else:
            for (net, mask), ruta in router.routing_table.items():
                print(
                    f"{net}/{mask} | metric={ruta.metric} "
                    f"| next_hop={ruta.next_hop} "
                    f"| interface={ruta.interface}"
                )


        time.sleep(10)
