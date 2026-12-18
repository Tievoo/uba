## 10. Cruces entre temas

> Las repreguntas "de hilar fino" suelen saltar de un tema a otro: "¿y esto cómo lo harías con X?", "¿esto pasa también en Y?". Esta sección junta esas conexiones.

### 10.1 Implementar una herramienta con otra

La idea que hay que transmitir: **todas las herramientas tienen el mismo poder expresivo** (con cualquiera se puede simular cualquier otra), pero **cambia dónde vive la espera, quién garantiza la fairness y qué se compone**.

| Quiero… | …usando | Cómo (idea) | Lo que hay que mirar |
|---|---|---|---|
| Lock / mutex | read/write | Peterson (2), Bakery (N) | busy waiting; con N hacen falta N registros (fuera de las slides: cota de Burns–Lynch) |
| Lock | TAS / CAS | spin `while (!cas(false,true))` | simple, pero sin fairness salvo ticket lock (fetch-and-add) |
| Semáforo | monitor | contador + condición; `while (n == 0) wait()` | Mesa: `while`; fuerte o no según la cola del lock |
| Monitor | semáforos | `mutex` + un semáforo por condición + contador de esperando (MonitorCasero) | da Mesa; Hoare necesita además la cola de urgentes |
| Semáforo | canales Go | canal con buffer N como "bolsa de tokens", o proceso servidor con contador y guardas `nil` | `acquire(k)` atómico solo con servidor |
| Cola acotada | canales Go | **un** canal con buffer K ya es una cola FIFO acotada | sin `size`/`peek`; para eso, servidor |
| Cola no acotada | canales Go | proceso servidor con slice interna + `select` con guarda `nil` en la salida cuando está vacía | un solo canal no alcanza: su buffer es finito |
| Semáforo | STM | `TVar Int`; `check (n > 0)` | no es fuerte: al liberar despiertan todos y gana cualquiera |
| Semáforo | actores | FSM `free`/`busy` o `sem(N)` con guarda | la cola de espera es el propio buzón |
| Canal | actores | actor que guarda una cola; el sincrónico necesita ack | el `!` nunca bloquea |
| Actor | Go | goroutine + canal propio + type switch | falta el `receive` selectivo y el buzón no acotado |

**Repregunta típica: "¿con un solo canal alcanza para la cola?"** Para una cola **acotada**, sí: el canal con buffer *es* la cola (enqueue = send, dequeue = receive, ambos bloquean en lleno/vacío). Para una cola **no acotada**, no: el buffer tiene tamaño fijo. Hace falta un proceso que guarde los elementos y deje de ofrecer el dequeue cuando está vacío (guarda `nil`). Tampoco alcanza si piden operaciones extra (`size`, `peek`, dequeue no bloqueante con respuesta propia): ahí también va un servidor.

### 10.2 Liveness en cada mecanismo

| Mecanismo | ¿Deadlock? | ¿Livelock? | ¿Inanición? |
|---|---|---|---|
| read/write (Peterson, Bakery) | no (en los correctos) | los intentos fallidos sí (ceder ambos) | no en Peterson/Bakery; sí en los intentos |
| Semáforos | sí, por orden de `wait` (filósofos, P/C con mutex antes de `vacíos`) | — | con semáforos débiles sí; fuertes = FIFO |
| Monitores | sí: `wait` sin `signal`, monitores anidados | — | Mesa: un recién llegado puede robar (barging); Hoare: fair |
| Locks finos / hand-over-hand | sin deadlock si todos toman en el mismo orden | — | hand-over-hand: no, si los locks son fair |
| Lock-free (CAS) | no hay locks | no: si un CAS falla, otro tuvo éxito | **sí** (lock-free ≠ wait-free) |
| STM | **el mecanismo no** (no retiene nada); el **programa** sí (todos en `retry` esperando algo que nadie hará) | no en validación al commit (abortar ⇒ otro commiteó) | **sí**: transacción larga vs cortas; `retry`/`orElse` sin orden |
| Canales Go | sí: sends cruzados sin buffer, todos esperando | — | `select` elige al azar: probabilísticamente justo, sin garantía FIFO |
| Actores | sí: esperas cruzadas en `receive` selectivo | — | mensajes que nunca matchean quedan en el buzón para siempre |

**La regla general:** el mecanismo te puede sacar un tipo de problema (STM y lock-free sacan el deadlock *por locks*), pero **la lógica del programa siempre puede reintroducir esperas circulares**. La pregunta correcta siempre es "¿lo introduce el mecanismo o el programa?".

**Fórmulas (sección 9):** progreso global ≈ `□◇ alguien_avanza`; no inanición ≈ `□(quiere_i → ◇ entra_i)` para todo i. Lock-free y STM cumplen la primera y no la segunda.

### 10.3 Memoria compartida vs mensajes vs actores

| | Monitor | Canales (Go/CSP) | Actores (Erlang) |
|---|---|---|---|
| Estado | compartido, protegido por lock | privado de un proceso servidor | privado del actor |
| Dirección | la referencia al objeto | el **canal**, anónimo, cualquiera envía y recibe | el **Pid**, ligado a una identidad; solo el dueño recibe |
| Envío | llamada a método (bloquea por el lock) | sincrónico o con buffer acotado (puede bloquear) | asincrónico, buzón no acotado (nunca bloquea) |
| Esperar condición | `while (!c) wait()` + `signal` | guarda `nil` en `select` | patrón/guarda en `receive`: lo que no matchea queda |
| Elección entre varias fuentes | varias condiciones | `select`: al azar entre los listos | `receive`: el mensaje **más viejo** que matchee |
| Exclusión mutua | la da el lock | sale gratis: un mensaje por vez | sale gratis: un mensaje por vez |

**El hilo para "escuchar dos tipos de mensajes":** en Go elegís entre *orden* (un canal con type switch) y *selectividad por canal* (dos canales + `select`, perdés el orden); en Erlang un `receive` te da orden de llegada **y** selectividad por contenido. El costo es que lo que nunca matchea se acumula en el buzón.

### 10.4 Composición: el hilo que une todo

- **Locks no componen:** `transferir` con dos `synchronized` deja ver un estado intermedio, o pide tomar locks ajenos, y dos opuestos hacen deadlock.
- **Linealizabilidad sí compone** (sección 4): si cada objeto es linealizable, el sistema también. La consistencia secuencial no.
- **STM compone** operaciones *y esperas*: `transferir = extraer >> depositar`, y `orElse` para alternativas.
- **Mensajes:** se compone con protocolos (request-reply, canal de respuesta / `self()`), pero las operaciones atómicas que tocan dos servidores vuelven a necesitar coordinación (orden, o un servidor que las agrupe).

### 10.5 Concurrencia vs paralelismo (para abrir o cerrar la charla)

- **Concurrencia:** estructurar un programa como varias actividades que se *solapan* y comparten recursos. El problema es la **correctitud** (safety/liveness). Temas 1 a 7 y 9.
- **Paralelismo:** usar varios procesadores para terminar *más rápido* un cálculo. El problema es la **performance** (work, span, scheduler). Tema 8. En fork-join sin carreras de datos el resultado es determinístico: no hay que razonar interleavings, solo dependencias.
