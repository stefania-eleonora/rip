# Aplicație pentru descoperirea unei topologii de rețea
### Implementare RIPv2

---

## I. Descriere proiect

Scopul proiectului este de a crea o aplicație (folosind modulul `socket` din **Python**) care implementează protocolul de rutare **RIPv2** pentru a descoperi topologia unei rețele virtuale.

Pe aplicația **VirtualBox** configurăm 6 mașini virtuale (distribuția Debian) ca rutere.

Fiecare VM va avea:
1. O interfață NAT folosită la:
   - acces la internetul gazdei
   - conexiune SSH între gazdă și VM prin terminal
2. Cel puțin o interfață de rețea conectată într-o rețea internă cu adrese IP statice (pentru ca aplicația RIPv2 să poată schimba mesaje cu alte VM-uri)

---

## II. Topologia

Folosim topologia descrisă în imaginea de mai jos:

![Topologie RIP](images/topologie_retea.png)

### Adrese IP folosite:
- **R1:** 192.0.1.1, 192.0.0.1  
- **R2:** 192.0.0.2, 192.0.2.2  
- **R3:** 192.0.1.3, 192.0.3.3  
- **R4:** 192.0.3.4, 192.0.2.4, 192.0.5.4, 192.0.4.4  
- **R5:** 192.0.6.5, 192.0.4.5  
- **R6:** 192.0.6.6, 192.0.5.6

Conectăm **R1**, **R2**, **R3** și **R4** sub formă de pătrat, apoi **R4** este conectat la **R5** și **R6**. În final, conectăm și **R5** cu **R6**.

### Avantaje:
- Topologia oferă mai multe trasee între noduri, ceea ce este important pentru testarea stabilității protocolului.
- Numărul redus de legături face mai ușor de vizualizat procesul de rutare.
- În cazul în care o legătură cade, traficul poate fi redirecționat pe rute alternative.
- Se pot adăuga ușor alte rutere pe viitor.

### Dezavantaje:
- **R5** și **R6** depind direct de **R4**, deci dacă acesta devine nefuncțional, ele pierd legătura cu **R1**, **R2**, **R3**.

---

## III. Protocol RIPv2

Protocolul **RIP (Routing Information Protocol)** este un protocol de rutare **IGP (Interior Gateway Protocol)** de tip **vector-distanță**, utilizat de rutere pentru a schimba informații de rutare.
În RIPv2, fiecare rută este transmisă sub forma unei intrări independente, permițând fiecărui router să își construiască o hartă parțială a rețelei. Deși protocolul nu cunoaște întreaga topologie, el reușește să atingă convergența(toate routerele au tabele de rutare consistente și actualizate) folosind doar informațiile primite de la vecinii direcți.

RIP utilizează **numărul de hop-uri** ca metrică. Pentru a preveni buclele de rutare, RIP limitează numărul maxim de hop-uri la **15**, ceea ce restricționează dimensiunea rețelelor suportate.

---

### 1. Principiul de funcționare

Fiecare router:
- Menține o **tabelă de rutare locală** cu toate destinațiile cunoscute, adresa „next-hop” și metrica aferentă.
- Trimite periodic (la **30 secunde**) către toți vecinii mesajul **RIP** ce conține întreaga sa tabelă de rutare.
- Primește mesaje RIP de la vecini și actualizează tabela proprie:
  - Dacă ruta este necunoscută → se adaugă cu metrica „metrică primită + 1”.
  - Dacă ruta există dar are o metrică mai bună → se actualizează.
  - Dacă o rută nu mai este anunțată o perioadă (**180 secunde**) → este marcată ca invalidă.
---

### 2. Formatul mesajului RIP v2

![format mesaj](images/message_format.jpg)
| command (1) | version (1) | must be zero (2)|
|-------------|--------------------|--------------|
| Address Family Identifier (2) | Route Tag (2) | - |
| IP Address (4)                            | - | - |
| Subnet Mask (4)                           | - | - |
| Next Hop (4)                              | - | - |
| Metric (4)                                | - | - |

Pachetele RIPv2 sunt transmise pe portul 520 UDP și pot conține până la 25 de rute într-un singur mesaj.
#### Header RIP:
- **Command (1 byte):**
  - `1` → *request* (cerere pentru trimiterea tabelei)
  - `2` → *response* (trimiterea tabelei)
- **Version (1 byte):** `2` pentru RIPv2
- **Must be zero (2 bytes):** câmp rezervat, valoare `0`

#### Fiecare intrare din tabelă (20 bytes):
- **Address Family Identifier (2 bytes):** familia de adrese (IPv4)
- **Route Tag (2 bytes):** etichetă pentru rută (interne/externe)
- **IP Address (4 bytes):** adresa IP a rețelei destinație
- **Subnet Mask (4 bytes):** masca de subrețea
- **Next Hop (4 bytes):** adresa IP a următorului hop (`0.0.0.0` → destinatarul este emițătorul)
- **Metric (4 bytes):** numărul de hop-uri (1–16, 16 = inaccesibil)

---

### 3. Logica de transmitere a mesajelor

#### a) Mesaje *Request*
Router nou intrat în rețea sau care și-a pierdut tabela de rutare trimite un mesaj *Request* pentru a cere rutele de la vecini.

#### b) Mesaje *Response*
Răspunsurile *Response* conțin tabela completă de rutare a routerului emitent.
Acestea se trimit:
- periodic (la fiecare **30 secunde**)
- imediat când o rută se schimbă (*triggered update*)
- ca răspuns la un *Request*

#### c) Trimiterea mesajelor
Mesajele sunt transmise prin **multicast** la `224.0.0.9:520`, astfel încât toate nodurile din rețea să le recepționeze.
Fiecare router actualizează rutele primite, crescând metrica cu `+1`.


![exemple de tabele de turate](images/message_exchange.jpg)
---

### 4. Mecanismul de actualizare a tabelei de rutare

1. **Primirea unui mesaj Response**
   Routerul parcurge fiecare intrare din tabela de rutare din mesaj.

2. **Actualizare / Inserare**
   - Ruta nouă → se adaugă cu metrică = `RTE.metric + 1`.
   - Ruta existentă cu metrică mai bună(mai mică) → se actualizează.
   - Ruta venită prin același next-hop → se resetează timerul.

3. **Invalidare**
   - Dacă o rută nu este actualizată timp de **180 secunde**, se marchează ca invalidă (metrică = 16).

4. **Ștergere**
   - După **240 secunde (flush timer)**, ruta este eliminată complet.

5. **Triggered Update**
   - Orice modificare a unei rute declanșează imediat un mesaj de actualizare.

---

### 5. Mecanisme de stabilitate și prevenire a buclelor

- **Split Horizon:** nu se trimite o rută înapoi pe interfața de unde a fost învățată.
- **Poisoned Reverse:** dacă trebuie trimisă, se anunță cu metrică 16 (infinit).
- **Triggered Updates:** când o rută se schimbă, update-ul se trimite imediat.

---

## IV. Socket

Prin intermediul modulului `socket` din **Python**, aplicația poate trimite și primi date între mașini, pe portul standard 520/UDP, fără utilizarea niciunei biblioteci de nivel superior.
Acesta permite simularea pachetelor RIPv2 între ruterele virtuale.
Protocolul RIPv2 folosește modelul connectionless, specific UDP, deoarece nu este necesară o conexiune permanentă între rutere – acestea trimit periodic mesaje către toți vecinii din rețea, iar mesajele pierdute nu afectează stabilitatea generală.


---

## V. Flow-ul aplicației
   La pornirea aplicatiei fiecare ruter trimite mesaj request de la vecini pentru a initializa tabela de rutare. Mesajul de tip request se cere de obicei la inceputul aplicatiei sau cand un ruter este nou intrat in topologie.
   Mesajul response continand datele tabelei de rutare a fiecarui ruter va fi trimis la ruterele vor fi trimise ca raspuns la request. Perioada de timp dintre cele 2 este mica <10 ms.
   Pe langa mesajele response care reprezinta raspuns la mesajele request, avem mesaje update. Mesajele update se trimit la toti vecinii unui ruter la fiecare 30 secunde. Daca de la un vecin in cadrul mesajului update nu se regaseste un entry catre o anumita ruta, avem urmatoarele scenarii:
1. Daca nu se primeste in timp de 180de sec date despre o ruta, ea este marcata ca invalida.
2. Daca trece mai mult de 240secunde, ruta respectiva este eliminata complet.

   Pentru a face mai clar functionalitatea protocolului vom presupune urmatorul scenariu:
   La pornirea aplicatiei cele 6 rutere vor trimite mesaj reqest de la vecini, dupa un timp scurt se primeste mesaj response cu datele tabelei de rutare. La fiecare 30 secunde se face update(fiecare ruter trimite prin multicast la vecini informatiile sale de rutare. La momentul 120, R2 nu a primit nicio informatie catre ruta spre ruterul 4 pana in momentul 300 (300-120 = 180 s) => marcam ruta ca fiind invalida.   La momentul 330 R2 primeste informatii despre ruta catre R4, astefel ruta devine valida. La momentul 360 s, R1 nu primeste informatii de rutare de la R2 pana in momentul 540 deci ruta devine invalida. Daca nici pana in momentul 600 s nu se primesc informatiile necesare => ruta se va elimina complet.
   La celelalte rutere se va face update din 30 in 30 secunde, neintalnindu-se niciun alt eveniment.

![Schema program](images/flow.png)
---

## VI. Resurse și referințe

- [Cisco Community: RIPv2 Routing Information Protocol](https://community.cisco.com/t5/networking-knowledge-base/ripv2-routing-information-protocol/ta-p/3117425)
- [Python Docs – socket](https://docs.python.org/3/library/socket.html)
- [RFC 2453 – RIP Version 2](https://datatracker.ietf.org/doc/html/rfc2453#page-12)
- [Format mesaj](https://www.slideserve.com/louisa/ccnp-1-v3-0-module-4-routing-information-protocol-version-2)
- [tabele de rutare](https://www.learncisco.net/courses/icnd-1/ip-routing-technologies/enabling-rip.html)

---
