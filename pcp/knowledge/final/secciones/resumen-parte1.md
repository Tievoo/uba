## 1. Exclusión mutua y modelo de cómputo
> Teórica 01-Mutex.pdf

### 1.1 El enfoque secuencial y por qué no alcanza
- En el modelo clásico, **programa = algoritmos + estructuras de datos** y el orden de ejecución es **total**: las instrucciones no se solapan.
- **Semántica denotacional**: un programa denota una función parcial de estados en estados, `⟦P⟧ : Σ ⇀ Σ`, con `Σ = Var → Val`. Un `while true do skip` denota `⊥` (no termina). Un programa es correcto si su semántica es total sobre las entradas válidas.
- Consecuencias: la ejecución es **determinística** (un único estado final) y la equivalencia (`C1 ≃ C2` si `⟦C1⟧ = ⟦C2⟧`) es una **congruencia**: se puede reemplazar un programa por otro equivalente dentro de cualquier contexto `C[·]` sin cambiar el significado. Ejemplo: `x := 1 ≃ x := 0; x := x+1`.
- Hoy el cómputo puramente secuencial es marginal (latencia de E/S, multicore, sistemas distribuidos). Hace falta otro modelo.

### 1.2 Concurrencia, paralelismo y entrelazado
- En **IMP concurrente** se agrega `C | C`. Las instrucciones de cada proceso siguen ordenadas, pero entre procesos el orden **no está especificado**: la ejecución es un **orden parcial**.
- **Paralelismo**: al menos dos pasos se solapan en el tiempo físico (requiere multiprocesador). **Concurrencia**: *paralelismo potencial*; un único procesador ejecutaría alguna linealización del orden parcial. Ninguna de las dos se explica con un orden total.
- La concurrencia es una **abstracción**: independiza el modelo de la cantidad real de procesadores.
- Dos familias de modelos: *true concurrency* (órdenes parciales puros) y **entrelazado** (*interleaving*, un procesador virtual que ejecuta alguna linealización). La materia usa entrelazado: **una ejecución concurrente es un entrelazado arbitrario de las instrucciones atómicas de sus procesos**, y no hay garantías sobre cuál se elige.
- Al ignorar el tiempo, la correctitud no puede depender de tiempos de ejecución, y el espacio de análisis se discretiza (finitas o numerables secuencias).

### 1.3 No determinismo y no composicionalidad
- **No determinismo**: el mismo programa con el mismo estado inicial puede dar resultados distintos. En `x:=1; y:=2 | z:=y`, `z` termina valiendo el `y` original o 2. Se escribe con `⊕`: `⟦C⟧ = λσ. σ[…, z↦σy] ⊕ σ[…, z↦2]`.
- **No composicionalidad**: `x:=1 ≃ x:=0; x:=x+1` en secuencial, pero en el contexto `[·] | x:=1` el primero da siempre `x=1` y el segundo puede dar `x=2`. **La equivalencia deja de ser congruencia**, porque esa visión ignora que el estado puede ser alterado desde afuera durante la ejecución.
- **Resultado vs. comportamiento**: `while true do skip`, `while true do x:=x+1` y `while true do y:=y+1` denotan todos `⊥`, pero interactúan distinto con el resto. Importa la interacción, no solo el resultado final (y muchos programas concurrentes no terminan a propósito).
- Una semántica denotacional composicional para concurrencia está fuera del alcance del curso.
- Dos modelos de interacción: **memoria compartida** (espacio de direcciones común, hacen falta primitivas de coordinación) e **intercambio de mensajes** (memorias aisladas, `send`/`receive`).

### 1.4 Atomicidad e independencia del tiempo
- Una instrucción es **atómica** si se ejecuta completa sin poder intercalarse con otra atómica: no hay estados intermedios visibles, y dos atómicas "simultáneas" equivalen a alguna secuencia.
- Supuesto de la materia: son atómicas la **lectura y la escritura** de variables compartidas y la evaluación de expresiones sobre locales. Entonces `x := x+1` **no** es atómica: es `x' := x; x' := x'+1; x := x'`. Con dos procesos haciéndolo, puede **perderse un incremento** (`x` termina en `σx+1`).
- **Independencia del tiempo**: la semántica y la correctitud no dependen de tiempos. `sleep(1000); x:=1 | x:=2` puede terminar con `x=1` o `x=2`. Si el orden importa, hay que **sincronizar explícitamente**.
- Pseudocódigo de la materia: `global` para compartidas, `thread` para flujos concurrentes, etiquetas `p1, p2, …` para marcar los pasos atómicos.

### 1.5 Modelo de ejecución (grafo de estados)
- Las ejecuciones de N procesos forman un **grafo dirigido**. Un **estado** es la próxima instrucción de cada proceso (su PC) más los valores de las variables. Hay un **arco** si un estado se obtiene ejecutando una de las próximas acciones habilitadas. Una **ejecución** es un camino (posiblemente infinito).
- Con `x = x+1` atómico el grafo de dos procesos siempre termina en `x=2`. Con la asignación partida en leer/escribir aparece un camino a `x=1`: la **pérdida de actualización** (*data race*).
- Así se analizan los algoritmos: buscando si un estado malo es alcanzable. Problema: la explosión combinatoria. Por eso, para razonar a mano, se simplifica (se borran secciones críticas y no críticas, y se toma `while(flag)` como un paso con self-loop). Ojo, que simplificar es riesgoso (ver Algoritmo III).

### 1.6 Correctitud: safety, liveness y fairness
- La correctitud concurrente no se mide por un resultado final (hay programas que no terminan) sino por propiedades:
  - **Safety**: "nada malo ocurre nunca"; debe valer en todo estado. Se cumple trivialmente con un programa que no hace nada.
  - **Liveness**: "algo bueno ocurre tarde o temprano"; desde cualquier estado alcanzable siempre se puede llegar a uno que la cumpla.
- Un programa es correcto si y solo si cumple **ambas**. El desafío es progresar sin violar safety.
- **Fairness**: sin restricciones, sería válida una ejecución donde un proceso nunca corre. Una instrucción está **habilitada** si el PC la apunta y puede ejecutarse; asignaciones y control no pueden ser bloqueadas por el entorno. Una ejecución es **(débilmente) fair** si toda instrucción continuamente habilitada tarde o temprano se ejecuta.
- Ejemplo: `p: while flag = false; n = 1-n` y `q: flag = true`. El ciclo donde solo corre p no es fair (q1 está continuamente habilitada), así que en toda ejecución fair q corre y p termina.

### 1.7 El problema de la exclusión mutua
- **Sección crítica**: parte del programa que no puede ejecutarse concurrentemente con otra sección crítica. **Exclusión mutua**: el problema de garantizar que dos threads no ejecuten a la vez su SC.
- Esquema: cada proceso repite `sección no crítica; pre-protocolo; SC; post-protocolo`. Supuestos: no comparten variables con el protocolo, la **SC siempre termina** y la **no crítica puede no terminar**.
- Requisitos:
  1. **Exclusión mutua** (safety): como máximo uno en la SC.
  2. **Ausencia de deadlock** (liveness): si varios intentan, alguno entra (progreso global).
  3. **Ausencia de inanición** (liveness): todo el que intenta, entra (progreso individual). (3) implica (2).
- Pregunta de la clase: ¿se puede resolver para dos procesos **solo con lectura y escritura atómicas**? Sí, pero no es obvio.

### 1.8 Intentos fallidos
Cada intento falla de una manera distinta, y eso explica cada pieza de la solución final.

| Algoritmo | Idea | Mutex | Sin deadlock | Sin inanición |
|---|---|---|---|---|
| I: una bandera | `while(flag); flag = true; SC; flag = false` | **No** | — | — |
| II: mi bandera | `flag[id] = true; while(flag[otro]);` | Sí | **No** | — |
| III: turno | `while(turno != id); SC; turno = otro` | Sí | Sí | **No** |

- **I**: mirar y marcar son dos pasos. p y q ven `flag = false`, los dos lo ponen en true y se llega a `(p3, q3)`: los dos en la SC.
- **II**: cada uno levanta su bandera *antes* de mirar la del otro, así que no pueden entrar los dos. Pero si ambos la levantan, giran para siempre. El slide aclara que técnicamente es un **livelock**: siguen ejecutando (espera activa) pero el sistema no avanza.
- **III**: la alternancia es obligatoria. Con la simplificación (sin secciones no críticas) parece correcto, pero si el thread 0 se queda para siempre en su sección no crítica (está permitido), el turno nunca vuelve y el 1 no entra más. La simplificación escondía justo el problema.

### 1.9 Dekker y Peterson (dos procesos)
- **Dekker** = II + III: levanto mi bandera; mientras el otro quiera, si es su turno bajo mi bandera, espero mi turno y la vuelvo a levantar. Al salir cedo el turno y bajo la bandera.
- **Peterson**, más compacto:
```
shared turno = 0, flag = {false, false}
thread id
  otro = (id + 1) % 2
  flag[id] = true                          // quiero entrar
  turno = otro                             // pero cedo el paso
  while (flag[otro] && turno == otro) ;    // espero solo si el otro quiere Y es su turno
  // SC
  flag[id] = false
```
- La bandera hace que solo espere si el otro *quiere* (arregla III); el turno desempata cuando los dos quieren (arregla II): el **último que escribió `turno` espera**.
- Los dos cumplen mutex, ausencia de deadlock y ausencia de inanición, pero **solo sirven para dos procesos**.
- *(Fuera de las slides)* Argumento de mutex: si los dos estuvieran adentro, el último en escribir `turno` tuvo que ver `flag[otro] = false`, pero el otro levantó su bandera antes de escribir su `turno`. Sin inanición: si p espera y q sale y reintenta, q mismo pone `turno = p` y queda esperando. Y el orden importa: si se escribe `turno` antes que `flag`, hay una traza con los dos adentro.

### 1.10 Bakery (N procesos)
```
shared entrando[n] = {false…}, numero[n] = {0…}
thread id
  entrando[id] = true
  numero[id] = 1 + max(numero[1..n])      // no atómico: puede haber empates
  entrando[id] = false
  for j in 1..n
    while (entrando[j]) ;                  // espero a que j termine de sacar número
    while (numero[j] != 0 && (numero[j] < numero[id] ||
           (numero[j] == numero[id] && j < id))) ;
  // SC
  numero[id] = 0
```
- Cada proceso saca un número y entra el de número más chico. Resuelve el problema **para n threads** con solo read/write atómicos.
- Por qué cada pieza *(explicación fuera de las slides)*:
  - `entrando`: como el `max` no es atómico, sin esa espera j podría compararse con i antes de que i escriba su número, y entrarían los dos.
  - `j < id`: los empates son posibles. Con `<=` se esperarían mutuamente (deadlock); con `<` estricto entrarían ambos (se rompe el mutex).
  - Costo: un arreglo por proceso y números no acotados.

### 1.11 Operaciones atómicas más fuertes
Si el hardware da instrucciones que miran y modifican en un solo paso, el problema se vuelve trivial:

| Instrucción | Efecto atómico | Uso |
|---|---|---|
| test-and-set | `local = comp; comp = 1` | `repeat TAS until local == 0` |
| exchange | intercambia `comp` y `local` | `local = 1; repeat exchange until local == 0` |
| compare-and-swap | si `comp == viejo`, `comp = nuevo`; devuelve el viejo | `while (CAS(comp, false, true));` |
| fetch-and-add | `local = comp; comp += x` | ticket lock |

- **Ticket lock**: `FAA(ticket, miTurno, 1); while (turno != miTurno); SC; FAA(turno, …, 1)`. Cada uno saca un número único y entra cuando lo llaman.
- *(Fuera de las slides)* TAS/CAS dan mutex y ausencia de deadlock, pero un proceso puede perder la carrera siempre (inanición). El ticket lock con FAA es FIFO, así que no tiene inanición.

### 1.12 Busy waiting
- **Todas** las soluciones de la clase consumen procesador mientras esperan (giran en un `while`). Lo deseable es **suspender** al proceso hasta que pueda entrar. Esa es la motivación de los semáforos.

### Para llevarse
- Ejecución concurrente = entrelazado arbitrario de acciones atómicas; la correctitud no puede depender de tiempos, y `x := x+1` no es atómico.
- Correcto = safety + liveness, y la liveness solo se puede probar bajo fairness.
- Exclusión mutua: mutex (safety), sin deadlock (alguno entra) y sin inanición (cada uno entra).
- Con solo read/write **se puede**: Dekker/Peterson para 2 (bandera + turno), Bakery para N (números + desempate por id).
- Los intentos I, II y III muestran por qué hacen falta las dos ideas: la bandera sola no alcanza (mutex o livelock) y el turno solo da inanición.
- Con TAS/CAS/FAA es trivial, pero todo sigue siendo busy waiting.

---

## 2. Semáforos
> Teórica 02-Semaforos.pdf

### 2.1 Motivación y modelo de procesos
- Los algoritmos anteriores suponen una máquina que solo garantiza read/write atómicos y son ineficientes. El **semáforo** es un tipo de datos de más alto nivel, implementado generalmente por el **sistema operativo**, simple y muy usado, pero **todavía de bajo nivel** (propenso a errores).
- Multiprocesamiento puro (procesadores ≥ procesos) vs. multitarea (procesos > procesadores, comparten CPU). El **scheduler** elige qué proceso listo corre y hace el cambio de contexto. En el modelo de entrelazado no se lo menciona: puede cambiar de contexto en cualquier momento.
- Estados de un proceso: *inactive*, *ready*, *running*, *blocked*, *completed*. El semáforo manipula `p.state`.

### 2.2 Definición, representación e invariantes
- **Semáforo**: TAD que representa un entero no negativo. `wait` (P) decrementa y, si el valor es 0, bloquea hasta que sea positivo. `signal` (V) incrementa y, si hay bloqueados, desbloquea a uno.
- Representación: `int V` y `conjunto L` de procesos bloqueados. Invariante de representación: `V ≥ 0` y `V > 0 ⇒ L = ∅` (o sea, `L ≠ ∅ ⇒ V = 0`).
```
wait() {                          signal() {
  if V > 0 then V := V - 1          if L = {} then V := V + 1
  else L := L ∪ {p}                 else sea q ∈ L; L := L - {q}
       p.state := blocked                q.state := ready      // V no cambia
}                                 }
```
- Las dos operaciones son **atómicas**. `Semáforo(k)` con `k ≥ 0` inicializa `V = k`, `L = ∅`.
- Fijate que `signal` con bloqueados **no incrementa V**: le pasa el permiso directo al despertado.
- **Teorema** (`S = Semáforo(k)`): (a) `S.V ≥ 0`; (b) `S.V = k + #signal − #wait`, contando solo operaciones completadas (un proceso bloqueado en `wait` no completó su `wait`). Se prueba por inducción: un `signal` que despierta a alguien cuenta como completar un `wait` pendiente, y eso compensa la ecuación.
- **Semáforo binario (mutex)**: V ∈ {0, 1}, constructor con `k ∈ {0,1}`; `signal` con `V = 1` es **undefined**.

### 2.3 Exclusión mutua con semáforos
- Solución: `S = SemáforoBinario(1)` y cada proceso hace `S.wait(); SC; S.signal()`.
- **Grafo de estados** (2 procesos): no hay estado con los dos en `signal` (mutex), ni con los dos bloqueados (sin deadlock), y la única salida de *blocked* es entrar a la SC (garantía de entrada).
- **Con invariantes**: `#CS = #wait − #signal` (por inducción en la traza) y, usando el invariante del semáforo con `k = 1`, `#CS + S.V = 1`. De ahí:
  - **Mutex**: `S.V ≥ 0 ⇒ #CS ≤ 1`.
  - **Sin deadlock**: dos bloqueados implicaría `S.V = 0` y `#CS = 0`, y `0 + 0 ≠ 1`.
  - **Entrada (2 procesos)**: si p está bloqueado para siempre, `S.V = 0`, así que `#CS = 1`: q está en la SC. Como la SC termina, q hace `signal` y, como `L = {p}`, despierta a p.
- **N procesos**: valen mutex y ausencia de deadlock con la misma prueba, pero **no la entrada**: `L` no es un singleton y `signal` puede despertar siempre a otro. La traza del slide con p, q, r repite un estado y q nunca entra.
- **Semáforo fuerte (fair)**: `L` es una cola FIFO (`append` en `wait`, `head` en `signal`). Con uno fuerte la inanición es imposible para cualquier N: en la cola hay a lo sumo N−1 procesos, p tiene a lo sumo N−2 delante y, después de N−2 `signal`, el siguiente lo despierta a él. Al semáforo con conjunto se lo llama **débil**.

### 2.4 Orden de ejecución
- La sincronización también sirve para coordinar **el orden** entre procesos independientes. Mergesort concurrente: `sortIzq` y `sortDer` son independientes, y `merge` no debe arrancar hasta que terminen los dos.
- Solución: `S1 = S2 = SemáforoBinario(0)`. Cada sort hace su `signal` al terminar, y `merge` hace `S1.wait(); S2.wait()` antes de combinar. Un semáforo en 0 es un "no sigas hasta que yo te avise".

### 2.5 Productor/consumidor
- Productores generan datos y consumidores los usan, a través de un buffer. Dos restricciones: no consumir de un buffer vacío y no producir en uno lleno. **Buffer acotado**: espera el productor si está lleno y el consumidor si está vacío. **No acotado**: solo espera el consumidor (no existe en realidad; es una abstracción cuando el buffer es muy grande).
- **Buffer infinito**: `notEmpty = Semaforo(0)`. Productor: `append(d, buffer); notEmpty.signal()`. Consumidor: `notEmpty.wait(); d := take(buffer)`.
  - Si cada par fuera atómico, el invariante sería `notEmpty.V = #buffer`. Sin deadlock mientras el productor produzca; sin inanición porque hay un solo consumidor en la cola.
  - Como no lo es, vale el **invariante relajado** `notEmpty.V ≤ #buffer`. En el productor, entre `append` y `signal` hay un elemento "no contado", lo cual es seguro (a lo sumo el consumidor espera un poco más). El consumidor hace `wait` *antes* del `take`: **reserva el elemento por adelantado**, y si pasó, el elemento existe.
- **Buffer finito**: el productor "consume lugares" como el consumidor consume datos. Se agrega `notFull = Semaforo(N)`. Hay dualidad: `notEmpty` cuenta elementos y `notFull` cuenta lugares libres.
- **Semáforos partidos (split)**: no es un tipo nuevo sino una técnica de diseño: un grupo de semáforos cuya suma es a lo sumo N. Con N = 1, **semáforo binario partido**: en el buffer de capacidad 1, `notEmpty.V + notFull.V = 1`.
- **Buffer de tamaño N** (cola circular con índices `inicio` y `fin`): invariante `notFull.V + notEmpty.V ≤ N`. Con un productor y un consumidor no hace falta mutex (cada uno toca su índice).
- **Varios consumidores**: dos pasan `notEmpty.wait()` (hay dos elementos), los dos leen `buffer[fin]` antes de que alguno incremente `fin`, y **A se consume dos veces y B se pierde**. Se agrega `mutexC` para serializar "leer y avanzar `fin`", y para varios productores, `mutexP`:
```
Productor                         Consumidor
  d := produce()                    notEmpty.wait()     // reservo un dato
  notFull.wait()   // reservo lugar  mutexC.wait()
  mutexP.wait()                     d := buffer[fin]; fin := (fin+1) % N
  buffer[inicio] := d               mutexC.signal()
  inicio := (inicio+1) % N          notFull.signal()    // libero un lugar
  mutexP.signal()                   consume(d)
  notEmpty.signal()
```
- *(Fuera de las slides)* Se usan dos mutex porque productores y consumidores tocan variables distintas. Y el orden importa: tomar un mutex *antes* del semáforo contador puede dar deadlock (me bloqueo en `notFull` con el mutex que el consumidor necesita para liberar lugar).

### 2.6 Filósofos comensales
- Cinco filósofos piensan y comen; para comer necesitan los dos tenedores vecinos y los levantan de a uno. Requisitos: comer solo con los dos tenedores, **mutex** sobre cada tenedor, **sin deadlock**, **sin inanición** y **eficiencia** sin contención.
- Intento con `tenedores[5]` en 1 (izquierdo y después derecho): **deadlock**. Si todos toman el izquierdo, todos esperan el derecho y nadie llega a un `signal`.
- **Solución (A), reducir la concurrencia**: `sillas = Semaforo(4)` alrededor de todo.
  - Mutex por tenedor: `#Pi + tenedores[i].V = 1`, igual que antes.
  - Sin deadlock: con a lo sumo 4 sentados se retienen a lo sumo 4 tenedores, queda 1 libre y alguno puede comer.
  - Sin inanición, **si `sillas` es fuerte**. Por casos: bloqueado en el izquierdo, el vecino lo suelta al terminar de comer; bloqueado en el derecho, por inducción todos estarían bloqueados en su derecho, imposible con 4 sentados; bloqueado en `sillas`, los sentados no se bloquean para siempre y alguno libera una silla.
- **Solución (B), romper la simetría**: un filósofo toma primero el derecho y después el izquierdo, y así la espera circular no puede cerrarse.

### 2.7 Lectores/escritores
- Muchos lectores pueden leer a la vez; un escritor necesita acceso exclusivo (ni otro escritor ni lectores).
- **Prioridad lectores**: `mutex` protege `#lect` y `escribir` es el recurso. El primer lector que entra toma `escribir` para todo el grupo y el último que sale lo suelta. El escritor hace `escribir.wait(); escribir; escribir.signal()`. *(Fuera de las slides)* Si siempre hay algún lector adentro, `#lect` nunca vuelve a 0 y el escritor sufre inanición.
- **Prioridad escritores**:
```
escribir, leer, mutexL, mutexE, mutex = SemáforoBinario(1);  #lect = #esc = 0
Lector                               Escritor
  mutex.wait()                         mutexE.wait()
   leer.wait()                          #esc++; if #esc == 1 then leer.wait()
    mutexL.wait()                      mutexE.signal()
     #lect++; if #lect == 1 then       escribir.wait()
       escribir.wait()                 // escribir
    mutexL.signal()                    escribir.signal()
   leer.signal()                       mutexE.wait()
  mutex.signal()                        #esc--; if #esc == 0 then leer.signal()
  // leer                              mutexE.signal()
  mutexL.wait()
   #lect--; if #lect == 0 then escribir.signal()
  mutexL.signal()
```
- Rol de cada semáforo *(análisis fuera de las slides)*:

| Semáforo | Rol | Si se saca |
|---|---|---|
| `escribir` | Exclusión sobre el recurso (un escritor o el grupo de lectores) | Se rompe safety |
| `leer` | "Puerta" de los lectores: el primer escritor la cierra, el último la abre | Se pierde la prioridad a escritores |
| `mutexL` | Hace atómico `#lect±1` + "¿soy el primero/último?" | Carrera en `#lect`; la salida de los lectores no pasa por `mutex`, así que se rompe la exclusión o hay deadlock |
| `mutexE` | Lo mismo para `#esc` | `leer` puede quedar cerrado para siempre |
| `mutex` | A lo sumo **un lector** compite por `leer`, así un escritor que llega tiene adelante como mucho uno | No rompe safety; degrada la prioridad (el escritor queda detrás de muchos lectores encolados en `leer`) |

- Los lectores sueltan `leer` y `mutex` **antes** de leer: si los retuvieran, no habría lectura concurrente. Espejo del caso anterior: si los escritores no paran de llegar, los lectores sufren inanición.

### 2.8 Semáforos de espera activa (spinlock)
- Un *busy-wait semaphore* es un spinlock: `wait` es `while (S.V <= 0) ; S.V := S.V - 1`. No hay cola ni bloqueo.
- Desperdicia CPU mientras espera, pero evita el costo del cambio de contexto. Sirve en **multiprocesadores** con esperas cortas.

### Para llevarse
- Semáforo = contador ≥ 0 + procesos bloqueados; `wait` duerme en vez de girar, y `signal` con bloqueados le pasa el permiso directo al despertado.
- Todo se razona con `S.V = k + #signal − #wait`: para mutex sale `#CS + S.V = 1`, de ahí la exclusión y la ausencia de deadlock.
- Inanición: con 2 procesos no hay; con N ≥ 3 hace falta un **semáforo fuerte** (FIFO).
- Usos: mutex (en 1), orden (en 0) y conteo de recursos (en k). Productor/consumidor usa `notEmpty`/`notFull` (split semaphores) más mutex por lado.
- Filósofos: el deadlock es espera circular; se rompe limitando sillas (con `sillas` fuerte) o con asimetría.
- Lectores/escritores es dos "interruptores de luz" cruzados, y cada semáforo cumple un rol preciso (safety, prioridad o atomicidad de un contador).

---

## 3. Monitores
> Teórica 03-Monitores.pdf

### 3.1 Por qué no alcanzan los semáforos
- Ventajas de los semáforos: son simples y eficientes (no hay busy waiting).
- Desventajas, por ser de muy bajo nivel: si olvidás un `signal` hay deadlock, si olvidás un `wait` se pierde la exclusión, la sincronización **no está vinculada a los datos** y las instrucciones de sincronización pueden aparecer en cualquier parte del código.

### 3.2 Monitor = TAD + exclusión mutua
- Propuesto por **Hoare (1974)**; usado en Pthreads, Java y C#. Es una evolución de las clases de la POO con la restricción de que **solo un proceso a la vez** opera sobre el objeto.
- La responsabilidad de sincronizar queda en módulos aislados. Todos los campos son **privados**.
- **Mismo monitor**: las operaciones se ejecutan en exclusión mutua. **Distintos monitores**: sus operaciones se entrelazan libremente.
- Ejemplo `Contador`: aunque `incrementar` tenga varias instrucciones, p y q no se entrelazan y el resultado es 2. La "puerta" del monitor se cierra cuando alguien entra y los demás esperan en la entrada.
- Elementos: operaciones encapsuladas, **un único lock (mutex) global** del monitor que da la exclusión automática, y **variables de condición**.

### 3.3 Variables de condición
- La exclusión mutua implícita no alcanza: muchos problemas necesitan **sincronización condicional** (en productor/consumidor, bloquearse si el buffer está lleno o vacío).
- **Variable de condición**: cola de espera explícita (**FIFO**) manejada por el monitor. **No almacena valores**: representa procesos suspendidos. Permite que un proceso **libere el monitor voluntariamente** cuando un recurso no está disponible.
- `wait(c)`: bloquea al proceso, lo asocia a `c` y **libera el lock** (si no, nadie podría entrar a cambiar el estado). Al despertar, sigue desde la instrucción siguiente al `wait`.
- `signal(c)`: desbloquea al **primero** de la cola de `c`. Si la cola está vacía **no tiene efecto** (el signal no se almacena).
- `empty(c)`: indica si la cola de `c` está vacía.
- Implementación (operaciones atómicas): `waitC` encola a p, lo bloquea y hace `unlock`; `signalC` saca a q y lo pone en *ready*. Si `signal` no es la última instrucción, con esa implementación ingenua **puede haber dos procesos adentro**: se viola la exclusión.
- Primera versión de la teórica: **`signal` como última instrucción**; el señalizador sale y le pasa el lock al despertado.

### 3.4 Semáforo con monitor y buffer de 1
```
monitor Semaforo {
  private int sv; private condition noCero;
  public void wait()   { if (sv == 0) wait(noCero); sv--; }
  public void signal() { sv++; signal(noCero); }
}
```
- El grafo de estados queda compacto porque cada operación del monitor es **un solo paso atómico**, y no existe el estado `(p2: Sem.signal, q2: Sem.signal)`: hay exclusión mutua. Cada uno se puede implementar con el otro.
- **Buffer de capacidad 1**: condiciones `hayEspacio` y `conDato` y un flag `estaVacio`. `leer` espera `conDato` si está vacío y señaliza `hayEspacio`; `escribir` es simétrico. En `leer`, el `signal` no es la última instrucción (queda el `return res`), pero no hay problema porque `res` es local y no se tocan variables compartidas.

### 3.5 Disciplinas de signal: Hoare vs. Mesa
- Si el `signal` no está al final, después de él hay dos procesos que pueden seguir: el que señalizó y el despertado. Hace falta una **disciplina**. Se clasifican los procesos en **E** (intentan entrar por primera vez), **W** (recién liberados de una condición) y **S** (acaban de hacer `signal`).
- Hay 13 órdenes posibles de prioridad; poner `E > W` o `E > S` provoca inanición.

| | Hoare / IRR (Signal y Espera Urgente) | Mesa (Signal y Continúa) |
|---|---|---|
| Orden | `E < S < W` | `E = W < S` |
| Tras `signal` | El despertado toma el lock **inmediatamente**; el señalizador va al **inicio** de la cola del mutex | El señalizador **sigue**; el despertado pasa a la cola de entrada y compite **en igualdad** con E |
| Mutex | Fair | Generalmente unfair |
| Espera | `if` alcanza | Hace falta `while` |
| Usado en | Monitor clásico | Java, Pthreads, C# |

- **Intuición de IRR**: quien hace `signal` acaba de hacer verdadera la condición; si el despertado entra de inmediato y atómicamente, **tiene certeza** de que sigue valiendo.
- **Problema de Mesa**: el señalizador puede seguir modificando el estado después del `signal`, y cuando el despertado vuelve a entrar la condición **puede haber dejado de ser verdadera**. Patrón: reemplazar `if` por `while` y reevaluar: `while (sv == 0) wait(noCero); sv--;`.
- *(Escenario fuera de las slides)* Con `if` bajo Mesa: `sv = 0` y p dormido; q hace `signal` (`sv = 1`, p a la cola de entrada); entra r, ve `sv = 1` y decrementa; p retoma después del `wait` y decrementa a −1. Un `signal`, dos procesos pasaron.
- **Por qué hoy se prefiere Mesa**: semántica más simple (no requiere traspaso atómico del lock entre procesos) y compatibilidad con políticas de scheduling (por ejemplo, prioridades).

### 3.6 Fairness en Mesa: pasar el testigo
- El semáforo Mesa con `while` es correcto pero **no fair**: un proceso de afuera puede **robar el token** antes de que el despertado reingrese, y así indefinidamente (inanición).
- Arreglo con `empty`: el que hace `signal` no incrementa `sv` si hay alguien esperando; le **transfiere el permiso lógicamente** al despertado.
```
public void wait()   { if (sv == 0) wait(noCero); else sv--; }
public void signal() { if (empty(noCero)) sv++; else signal(noCero); }
```
- Como el permiso nunca queda en `sv`, nadie lo puede robar, y el `if` vuelve a ser correcto.

### 3.7 Buffer de capacidad N y lost wake-up
- Arreglo circular con `inicio`, `fin` y `cant`. En la versión Hoare (*signal y salida urgente*), `if (cant == N) wait(hayEspacio)` alcanza. En la versión Mesa hace falta `while`. En ambas, al final de cada operación va `signal(conDato)` o `signal(hayEspacio)`.
- **"Optimización" errónea**: señalizar solo en la transición (`if (cant == 1) signal(conDato)`, `if (cant == N-1) signal(hayEspacio)`). En Mesa provoca **lost wake-up**: entre el `signal` y la reanudación otro productor agrega sin señalizar (porque `cant ≠ 1`), y un consumidor que podía avanzar queda dormido para siempre. *(La traza concreta con dos consumidores es fuera de las slides.)*
- Conclusión de la slide: en Mesa, condicionar el `signal` a un valor puntual hace que los hilos queden dormidos; **hay que señalizar siempre**.

### 3.8 Problemas clásicos con monitores
- **Filósofos**: `forks[i]` cuenta los tenedores libres para el filósofo i (inicialmente 2) y hay una condición `okToEat[i]` por filósofo. `takeForks(i)`: `while (forks[i] < 2) wait(okToEat[i])` y después decrementa `forks` de los dos vecinos. `releaseForks(i)`: incrementa los vecinos y señaliza al que llegó a 2. El monitor hace **atómico tomar los dos tenedores**, así que desaparece el "tengo uno y espero el otro".
- **Lectores/escritores con una condición** (Mesa): `writer`, `readers` y una sola `cond`. `startRead`: `while (writer) wait`. `startWrite`: `while (writer || readers > 0) wait`. Las salidas hacen **`signalAll`**. Si se usa `signal`, una notificación pensada para un escritor puede despertar a un lector (o viceversa): **lost wake-up**.
- **Condición dividida** (`readOk`, `writeOk`): permite despertar selectivamente. El lector que entra hace `signal(readOk)` en **cascada** (efecto dominó que despierta a todos los lectores acumulados). `endRead` señaliza `writeOk` si `readers == 0`; `endWrite` señaliza ambas.
- **Prioridad lectores con `empty`**: en `endWrite`, si `empty(readOk)` se despierta a un escritor; si no, a los lectores.

### 3.9 Semáforos vs. variables de condición

| Semáforo | Variable de condición |
|---|---|
| `wait` puede o no bloquear (según el valor) | `wait` **siempre** bloquea |
| `signal` siempre tiene efecto (incrementa o despierta) | `signal` sin nadie en la cola **no tiene efecto** |
| `signal` desbloquea un proceso arbitrario | `signal` desbloquea al primero de la cola (FIFO) |
| El desbloqueado puede seguir inmediatamente | El desbloqueado espera a que el señalizador libere o deje el monitor |

### 3.10 Monitores en Java
- **Opción 1**: métodos `synchronized` con `wait()`, `notify()` y `notifyAll()`. Hay **una única condición anónima por objeto**, asociada al propio objeto que actúa de lock. `notify` despierta a un hilo cualquiera. Es Mesa, así que va `while`.
- **Opción 2**: `ReentrantLock` (interfaz `Lock`) con `lock()`/`unlock()`, y `unlock` **dentro de un `finally`**. Permite **varias condiciones** con `lock.newCondition()`, con `await()`, `signal()` y `signalAll()`.
- **RW alternativo en Java**: una condición. `startWrite` primero espera `!writer`, marca `writer = true` (así no entran lectores nuevos) y después espera `readers == 0`. Las salidas hacen `signalAll`.
- *(Fuera de las slides)* Java además permite *spurious wakeups* (`wait` que vuelve sin `signal`): otra razón, independiente de Mesa, para usar `while`. Con una sola condición física y varias condiciones lógicas, `notify` puede despertar al que no era: hay que usar `notifyAll` o varias `Condition`.

### Para llevarse
- Monitor = datos privados + un lock implícito (exclusión automática por monitor) + variables de condición para la sincronización condicional.
- La variable de condición es una cola FIFO sin memoria: `wait` siempre bloquea y suelta el lock, y un `signal` sin esperando se pierde.
- Hoare (`E < S < W`): el despertado corre ya y alcanza `if`. Mesa (`E = W < S`): el señalizador sigue, la condición puede cambiar y hace falta `while`.
- Mesa con `while` es safe pero no fair: se arregla pasando el testigo con `empty`. En Mesa, señalizá siempre (lost wake-up).
- Con una sola condición para esperas distintas hace falta `signalAll`; con condiciones separadas se puede despertar selectivamente.
- Java: `synchronized` (una condición, `notify`/`notifyAll`) o `ReentrantLock` + `Condition` (varias, `unlock` en `finally`).

---

## 4. Estructuras concurrentes: conjuntos, colas y pilas
> Teórica 04-Listas.pdf · Teórica 05-colas.pdf

### 4.1 Correctitud de objetos concurrentes
- El comportamiento de un objeto concurrente se describe con **safety** (alguna equivalencia con el comportamiento secuencial: consistencia secuencial, linealizabilidad o consistencia en reposo) y **progreso** (bloqueante o no bloqueante).
- Un objeto secuencial se especifica con pre y postcondiciones; solo importan los estados **entre** llamadas. En concurrencia las llamadas **se superponen**, y una llamada puede ver efectos incompletos de otra.
- Una **llamada** es un intervalo entre su invocación y su retorno; está **pendiente** si fue invocada y no retornó. Las llamadas de un proceso son secuenciales (*program order*); las de procesos distintos pueden superponerse.
- **Consistencia secuencial (SC)**: existe un orden secuencial de todas las llamadas que (1) respeta el program order de cada hilo y (2) cumple la especificación secuencial. Ejemplo: A hace `enq(x); deq()→y` y B hace `enq(y)`. Es SC aunque `enq(x)` haya terminado antes de que empezara `enq(y)`, porque son de procesos distintos y no tienen program order entre ellas.
- **Composicionalidad**: P es composicional si, cuando cada objeto cumple P, el sistema la cumple. **SC no lo es**: con dos colas `p` y `q`, A hace `p.enq(x); q.enq(x); p.deq()→y` y B hace `q.enq(y); p.enq(y); q.deq()→x`. Cada cola es SC por separado, pero juntas fuerzan un ciclo en el orden.
- **Linealizabilidad**: cada llamada parece tener efecto **instantáneamente** en algún punto entre su invocación y su respuesta. Preserva el **orden de tiempo real**. Toda ejecución linealizable es SC (no al revés), y es **composicional**.
- **Punto de linealización (PL)**: instante donde la operación tiene efecto. Con locks, cualquier punto dentro de la SC. Sin locks, típicamente un CAS. Para justificarlo se usa la **función de abstracción**: aplicada en los PL, tiene que dar una ejecución secuencial válida.

### 4.2 Progreso
- Idealmente toda invocación pendiente obtiene respuesta, pero no si el proceso se muere; se exige progreso a los procesos que siguen ejecutando.
- **Bloqueantes** (asumen scheduler fair): **starvation-free** (toda llamada termina en finitos pasos, progreso individual) y **deadlock-free** (alguna termina, progreso global mínimo).
- **No bloqueantes** (un retraso arbitrario de un proceso no impide que los demás progresen): **wait-free** (toda llamada pendiente completa en finitos pasos independientemente de los demás) y **lock-free** (al menos una llamada pendiente termina; admite inanición). Wait-free ⇒ lock-free.

### 4.3 Conjunto como lista ordenada
- Interfaz `Set`: `add`, `remove` y `contains`, que devuelven boolean. Nodos con `item`, `key` (hashCode) y `next`.
- **Invariante**: sin claves duplicadas, nodos ordenados por `key`, dos **centinelas** `head` (MIN_VALUE) y `tail` (MAX_VALUE) que no contienen elementos.
- **Función de abstracción**: un elemento pertenece al conjunto sii está en un nodo (distinto de los centinelas) **alcanzable desde head**.
- La teórica arma la misma lista cinco veces con cada vez menos locks; cada versión arregla un costo de la anterior.

### 4.4 Granularidad gruesa
- Un lock para toda la estructura (por ejemplo un monitor, `synchronized`). Es simple y correcto, pero no funciona bien con contención.
- PL: `add`/`remove` exitosos cuando actualizan `pred.next`; inexitosos y `contains` en cualquier instante con el lock tomado. Libre de inanición si su lock lo es.

### 4.5 Granularidad fina (hand-over-hand)
- Un lock por nodo; operaciones sobre partes distintas no necesitan excluirse.
- **Problema** si para borrar solo se bloquea el predecesor: con `a→b→c→d`, T1 borra b (lock de a) y T2 borra c (lock de b). T1 hace `a.next = c`, pero c ya fue removido por T2: **esa eliminación se pierde**.
- **Solución**: tomar el lock del predecesor **y** del nodo a eliminar (así su sucesor no puede ser eliminado concurrentemente), y recorrer con **lock coupling**: se toma el lock de un nodo mientras se tiene el del anterior. `add` también bloquea pred y curr.
- **Sin deadlock**: todos adquieren los locks en el mismo orden total (desde `head` siguiendo `next`). **Sin inanición si los locks son fair**: el que espera `head` lo consigue, y los locks de adelante se liberan.
- PL: exitosos al actualizar `pred.next`; `contains` e inexitosos cuando adquieren el lock de un nodo con clave ≥ a.
- Mejora a la gruesa (varios threads a la vez), pero es ineficiente: una larga cadena de adquirir y liberar locks.

### 4.6 Sincronización optimista
- Estrategia: (1) **buscar** sin locks; (2) **bloquear** pred y curr; (3) **validar**. Si la validación falla, se liberan los locks y se reinicia.
- Sin validar falla: A borra c (locks de a y c) y B, que había ubicado la ventana `a,c` para insertar b, toma esos locks después y engancha b: se agregó b pero c no quedó eliminado.
- `validate(pred, curr)`: recorre desde `head` verificando que `pred` sea **alcanzable** y que `pred.next == curr`. Si se tienen los locks y eso vale, ninguno de los dos puede ser eliminado.
- Recorrer sin locks es seguro porque un nodo desvinculado **no cambia su `next`**, el GC no lo recicla mientras se usa y los punteros huérfanos eventualmente vuelven a la lista.
- PL: como en la fina, en el momento en que adquiere los locks y la validación es exitosa. `contains` también toma locks y valida.
- Progreso: deadlock-free (locks en orden creciente) pero **no starvation-free aunque los locks sean fair**: otros pueden agregar y eliminar nodos repetidamente y la validación fallar siempre. En la práctica es infrecuente.
- Ventajas: menos locks y más concurrencia. Contras: recorre la lista dos veces y `contains` necesita locks.

### 4.7 Sincronización lazy
- Se agrega un campo `marked`. El `remove` es lazy: primero **marca** el nodo (remoción lógica) y después cambia el puntero (remoción física).
- **Nueva abstracción**: alcanzable desde head **y no marcado**.
- `validate` ya no recorre: `!pred.marked && !curr.marked && pred.next == curr`. *(Fuera de las slides: funciona porque todo nodo no marcado es alcanzable, ya que se marca antes de desenganchar y con los locks tomados.)*
```
remove: busco sin locks; pred.lock(); curr.lock();
        if validate(pred, curr):
          if curr.key == key: curr.marked = true      // PL: remoción lógica
                              pred.next = curr.next   // remoción física
                              return true
          else return false
        si no valida: reintento
contains: recorro sin locks; return curr.key == key && !curr.marked   // wait-free
```
- PL: `remove` exitoso **al marcar**; `add`/`remove` inexitosos como en la optimista; `contains` exitoso al encontrar el nodo no marcado.
- **`contains` inexitoso**: si A está parado sobre un nodo `a` marcado (quizás ya desenganchado) y mientras tanto otro hace `add(a)` en la parte alcanzable, no se puede linealizar A al leer la marca (`a` ya está en el conjunto). El PL es **inmediatamente anterior** al `add(a)` concurrente. **El PL lo determina el orden global de eventos y puede no ser un paso del propio proceso.**
- Progreso: `add`/`remove` no son libres de inanición; **`contains` es wait-free** (un solo recorrido sin locks).

### 4.8 Lista lock-free
- Se eliminan los locks y se usa solo `compareAndSet`. Con CAS solo sobre `next` reaparece el bug de la fina (**"Déjà-vu"**): borrar b y c a la vez con dos CAS sobre campos distintos hace que c siga alcanzable.
- **Solución**: eliminación lazy más un CAS donde `next` y `marked` son **una única unidad atómica**, de modo que cualquier intento de actualizar `next` de un nodo marcado **falla**. Es `AtomicMarkableReference` (`compareAndSet(expRef, newRef, expMark, newMark)`).
- `remove`: `curr.next.CAS(succ, succ, false, true)` (marca, PL) y un intento de `pred.next.CAS(curr, succ, false, false)` para desenganchar. Si este último falla no importa.
- **Limpieza cooperativa**: `find()` (devuelve una `Window(pred, curr)`) recorre y, cada vez que encuentra un nodo marcado, intenta desengancharlo con CAS. Si el CAS falla, reinicia desde `head`. `add` y `remove` usan `find`; `contains` no limpia y atraviesa marcados sin detenerse.
- `add`: `pred.next.CAS(curr, node, false, false)`, que es su PL.
- PL: `add` exitoso en el CAS que enlaza; `remove` exitoso en el CAS que marca; inexitosos al evaluar la clave; `contains` exitoso al ver el nodo no marcado e inexitoso al ver una clave mayor o el nodo marcado.
- **Lock-free**: un hilo solo reintenta si falló un CAS (de limpieza o de modificación), y eso significa que otro modificó la lista con éxito. **`contains` es wait-free**: no hace CAS ni reinicia, y termina en a lo sumo la longitud física de la lista.

| Versión | Locks | `add`/`remove` | `contains` |
|---|---|---|---|
| Gruesa | uno global | starvation-free si el lock es fair | ídem |
| Fina | por nodo, hand-over-hand | deadlock-free; starvation-free con locks fair | con locks |
| Optimista | pred y curr + validar recorriendo | deadlock-free, **no** starvation-free | con locks |
| Lazy | pred y curr + validar con marcas | deadlock-free, no starvation-free | **wait-free** |
| Lock-free | ninguno (CAS con marca) | **lock-free** | **wait-free** |

### 4.9 Pools y colas
- **Pool**: multiset con `put`/`get` (permite duplicados, no necesariamente tiene `contains`). Se usa como buffer entre productores y consumidores. Puede ser **acotado** (mantiene sincronizados a productores y consumidores) o **no acotado**.
- Métodos **parciales** (esperan una condición: cola llena o vacía), **totales** (si no pueden, fallan o lanzan excepción) y **síncronos** (esperan que otra llamada se solape con la suya: **rendezvous**).
- Garantías de equidad: FIFO (cola), LIFO (pila) u otras más débiles. Una cola concurrente debe ser **linealizable** respecto de una cola secuencial.
- Se espera que `enq` y `deq` (extremos opuestos) no se interfieran si la cola no está ni vacía ni llena, y que sí lo hagan llamadas del mismo tipo. Lograrlo no es trivial.

### 4.10 Cola acotada con dos locks
- Lista con nodo **centinela** en `head`; el valor está en `head.next`. Dos locks: **`enqLock`** (con `notFullCondition`) y **`deqLock`** (con `notEmptyCondition`), para que un productor y un consumidor operen a la vez. `size` es un `AtomicInteger`, porque se accede sin protección común.
- `enq`: con `enqLock`, `while (size == capacity) await`; engancha `tail.next = e; tail = e`. Si `size.getAndIncrement() == 0` (estaba vacía), después toma `deqLock` y hace `signalAll` a los consumidores.
- `deq`: con `deqLock`, `while (head.next == null) await` (**no mira `size`**); lee `head.next.value` y avanza `head`. Si estaba llena, toma `enqLock` y despierta a los productores.
- **Por qué no hay lost wake-up**: el productor detecta "llena" en dos pasos (leer `size`, esperar). Como el consumidor debe adquirir `enqLock` para señalizar, el signal no puede caer entre esos dos pasos. Y una vez que el productor vio lugar, nadie más puede llenar la cola (los otros productores están bloqueados y los consumidores solo liberan).
- PL de `enq`: en **`tail.next = e`**, no en `tail = e`. Por eso `size` puede valer **−1** temporalmente: el productor engancha y se suspende antes de incrementar, y un consumidor desencola y decrementa. No rompe nada, porque el consumidor decide por `head.next`.
- **Cola no acotada total**: igual con dos locks, sin condiciones; `deq` lanza `EmptyException` si `head.next == null`. PL: `enq` al redirigir `tail.next`; `deq` exitoso al cambiar `head`, inexitoso al leer `head.next == null`. Cada método toma un único lock (sin deadlock) y, con locks fair, es libre de inanición.

### 4.11 Cola lock-free (Michael-Scott)
```
enq(v): node = new Node(v)
  loop: last = tail.get(); next = last.next.get()
        if last == tail.get():
          if next == null:
            if last.next.CAS(next, node):   // PL de enq
              tail.CAS(last, node); return  // si falla, alguien ya me ayudó
          else tail.CAS(last, next)         // tail atrasado: ayudo
deq(): loop: first = head.get(); last = tail.get(); next = first.next.get()
        if first == head.get():
          if first == last:
            if next == null: throw Empty    // PL de deq vacío (leer next del centinela)
            tail.CAS(last, next)            // enq a medias: ayudo
          else:
            value = next.value
            if head.CAS(first, next): return value   // PL de deq exitoso
```
- El `enq` son **dos CAS**: enganchar (el PL) y avanzar `tail`. Entre uno y otro `tail` queda **atrasado** (*lagging behind*). En vez de esperar al productor lento, cualquiera que lo detecte lo **ayuda** (*helping*) avanzando `tail`.
- En `deq`, si `head == tail` pero `next != null`, primero se avanza `tail` y después se reintenta. *(Fuera de las slides: así `head` no queda adelante de `tail`.)*
- **Lock-free**: cada método primero intenta terminar un `enq` incompleto; en el peor caso todos intentan avanzar `tail` y alguno lo logra; un hilo falla solo si la operación de otro tuvo éxito.

### 4.12 Manejo de memoria y problema ABA
- Motivos para reciclar nodos a mano: lenguajes sin GC (C/C++), eficiencia con muchos objetos chicos, o un GC que no es lock-free. Técnica: una **`freeList` local por hilo** (`enq` saca de ahí, `deq` devuelve ahí); anda bien con inserciones y extracciones balanceadas.
- **ABA**: T1 en `deq` lee `first = a`, `next = b` y se suspende. T2 desencola a y b (van al pool), encola reusando el nodo a y otro desencola c. T1 despierta: `head` vuelve a ser a, su CAS **tiene éxito** y deja `head` apuntando a b, que está en el pool. El CAS compara valores, no historia.
- **Solución**: **`AtomicStampedReference`**, referencia más un **sello** (versión) que se incrementa en cada modificación. Aunque se vuelva a la misma referencia, el sello difiere y el CAS falla. Las versiones de `enq`/`deq` leen referencia y sello, y cada CAS exige el sello leído y lo incrementa en 1.

### 4.13 Cola síncrona y estructuras duales
- **Cola síncrona** (capacidad 0): rendezvous; el productor se bloquea hasta que un consumidor retira su elemento, y viceversa.
- Con monitor: `item`, `enqueuing`, un `Lock` y **una sola** `Condition`. `enq` espera que no haya otro productor, deposita, hace `signalAll`, espera `item == null` y libera `enqueuing`. `deq` espera `item != null`, lo toma, lo pone en null y hace `signalAll`.
- Costo: con una única condición cada notificación despierta a productores y consumidores (**wake-ups espurios**). Se mitiga con varias condiciones, pero hay que bloquear toda la estructura.
- **Estructuras duales**: tratan `enq` y `deq` simétricamente. Un consumidor que encuentra la cola vacía inserta una **reservación** y hace spinning local hasta que un productor la complete. La cola contiene ítems o reservaciones, **nunca ambos**.

### 4.14 Pila lock-free, backoff y eliminación
- Todo se sincroniza en un único punto, `top`: mucha contención.
- `tryPush`: `node.next = oldTop; return top.CAS(oldTop, node)`. `tryPop`: si `oldTop == null` lanza `EmptyException`; si no, `top.CAS(oldTop, oldTop.next)`. Si el CAS falla, **backoff exponencial**: espera desde `MIN_DELAY`, duplicando el rango en cada colisión hasta `MAX_DELAY`.
- PL: push y pop exitosos en el CAS; pop vacío al leer `null`. **Lock-free**: un hilo falla solo si hay infinitas modificaciones exitosas de `top`.
- **El backoff no resuelve la secuencialidad.** **Principio de eliminación**: un `push` seguido inmediatamente de un `pop` se cancelan y la pila no cambia; el productor le entrega el valor directo a un consumidor sin tocar la pila.
- **`LockFreeExchanger`**: una `AtomicStampedReference` cuyo sello es el estado (`EMPTY`, `WAITING`, `BUSY`). El primero deposita (EMPTY→WAITING) y espera con **timeout**; el segundo toma el ítem y deja el suyo (WAITING→BUSY, PL del intercambio). Si el tiempo vence, intenta retirar su oferta; si ese CAS falla es porque alguien la tomó a último momento, y se acepta el intercambio. Es lock-free; un timeout demasiado corto puede impedir que un hilo intercambie.
- **`EliminationArray`**: arreglo de exchangers; cada hilo elige una posición al azar dentro de un rango que ajusta una **`RangePolicy`** local (se achica con timeouts y crece con éxitos).
- **`EliminationBackoffStack`**: intenta la pila; si falla, en vez de dormir visita el arreglo. El `push` ofrece su valor y gana si recibe `null`; el `pop` ofrece `null` y gana si recibe un valor.
- **Linealizable**: las operaciones sobre la pila central se linealizan en su CAS, y cada par eliminado en el instante del intercambio (push inmediatamente seguido del pop). Eso no altera la pila central, así que vale en cualquier estado de ella.

### Para llevarse
- Correcto = **linealizable**: cada operación parece ocurrir en un instante dentro de su intervalo. Respeta el tiempo real y es composicional; SC no.
- PL: con locks, dentro de la SC; sin locks, en el CAS. Se separan exitosas e inexitosas, y el PL puede no ser un paso propio (`contains` lazy).
- Progreso: deadlock/starvation-free (bloqueantes, dependen del scheduler y de que el dueño del lock siga) vs. lock-free/wait-free (no bloqueantes).
- Listas: gruesa → fina (hand-over-hand) → optimista (validar recorriendo) → lazy (marcar, `contains` wait-free) → lock-free (marca y `next` en un solo CAS, limpieza cooperativa).
- Colas: dos locks para las dos puntas (PL en `tail.next`); Michael-Scott con CAS y **helping**; el reciclado manual trae **ABA**, que se arregla con sellos.
- Pila: un único punto de contención; backoff exponencial y, mejor, **eliminación** de pares push/pop.

---

## 5. Memoria transaccional por software (STM)
> Teórica 06-stm.pdf

### 5.1 Idea central
- Reemplazar locks por **bloques atómicos** `atomic { bloque }`, que garantizan:
  - **Atomicidad**: los efectos se hacen visibles todos juntos; los estados intermedios no son visibles a otros threads.
  - **Aislamiento**: la ejecución del bloque no se ve afectada por otros threads.
- Funciona de manera análoga a las transacciones ACID.
- Ventajas según la slide: **no introduce deadlocks** (no hay locks explícitos), es **composicional** y la gestión de errores es simple (basta con levantar una excepción).

### 5.2 Motivación: los locks no componen
- `Cuenta` con `depositar`, `extraer` y `transferir` `synchronized`, donde `transferir` llama a `cuenta.extraer` y a `depositar`. Dos transferencias concurrentes en sentido opuesto entre las mismas cuentas pueden producir **deadlock**: cada una tiene el lock de su cuenta y pide el de la otra.
- El uso tradicional de locks y variables de condición **no es composicional**, y eso perjudica la programación modular.
- Con STM: `transferir` envuelve `extraer` y `depositar` en un `atomic`.

### 5.3 Cómo se ejecuta una transacción
- Se ejecuta el bloque **sin tomar locks**. Cada lectura y escritura se registra en un **log local** del thread, y las escrituras van **solo al log**, no a la memoria global.
- Al final se **valida** el log: si es válido, se actualiza atómicamente la memoria principal; si no, se descartan los cambios y se **recomienza desde el principio**.
- *(Fuera de las slides)* Validar es chequear que lo leído no cambió; el commit exitoso es el punto de linealización.
- **Dificultad**: loggear los efectos secundarios. Una transacción puede re-ejecutarse, así que no puede tener efectos irreversibles. Los lenguajes funcionales que separan lo puro de lo que tiene efectos (mónadas) lo resuelven bien.

### 5.4 Haskell: lo puro y lo impuro
- **Funciones puras**: el resultado depende solo de los argumentos y no hay efectos secundarios (**transparencia referencial**).
- E/S no es pura. Haskell separa los dos mundos con el **sistema de tipos**: las expresiones impuras tienen **tipo monádico**, que dice qué valores tiene y además **en qué contexto** existen (`Maybe Int`: puede fallar; `[Int]`: no determinismo; `IO Int`: computación imperativa).
- Clases de tipos: `Functor` (`fmap`), `Applicative` (`pure`, `<*>`) y `Monad` (`return`, `>>=`). `>>=` encadena cómputos con contexto; en `Maybe` actúa como fusible (un `Nothing` corta la cadena). La **notación `do`** azucara los `>>=` y mantiene el scope.
- **`IO a`**: acción que al ejecutarse hace efectos y produce un `a`. `main :: IO ()` es el punto de entrada. En un `do` de IO todas las líneas son IO; `x <- acción` desempaqueta (solo se puede dentro de otra acción IO), `let` nombra expresiones puras y `return` envuelve un valor puro **sin terminar** el bloque. Combinadores: `when`, `forever`, `forM`/`mapM`.
- **`IORef`** (`newIORef`, `readIORef`, `writeIORef`): variables mutables en IO. **No son thread-safe**: leer y escribir son dos pasos.
- **Threads**: `forkIO :: IO () -> IO ThreadId` (si `main` termina, mueren los hijos). La librería **`async`** (`async`, `wait`) representa hilos como promesas y permite esperar su fin.
- Dos workers que incrementan una `IORef` un millón de veces cada uno dan un resultado **menor a 2.000.000 y distinto en cada ejecución**: condición de carrera.

### 5.5 Los tipos de STM
- Con `atomic :: IO a -> IO a` no alcanza: el sistema de tipos no puede garantizar que una `IORef` se use solo dentro de transacciones, y cualquier hilo podría modificarla por fuera con `writeIORef`.
- Por eso se introducen tipos nuevos:
```haskell
data STM a;  data TVar a;  instance Monad STM
newTVar   :: a -> STM (TVar a)
readTVar  :: TVar a -> STM a
writeTVar :: TVar a -> a -> STM ()
atomically :: STM a -> IO a
```
- Como `readTVar`/`writeTVar` devuelven `STM`, es **imposible usarlas fuera de una transacción**, y `atomically` es el **único puente** hacia IO.
- **Contador**: `incT r = atomically (do v <- readTVar r; writeTVar r (v+1))`. Con dos workers da **exactamente 2.000.000**, de forma determinista. Si hay colisión, el motor detecta el log inválido, descarta y reintenta.
- **Composicionalidad**: una función de tipo `STM ()` (por ejemplo `incTransaccional`) **no es atómica por sí misma**: es una *receta*. Se pueden combinar dos llamadas en un mismo `atomically`, y nadie verá el estado intermedio con un solo incremento.
- **Cuentas**: `extraer`, `depositar` y `transferir de en n = do extraer de n; depositar en n`, todas de tipo `STM ()`. `atomically (transferir a b 4)` es todo o nada. Según la slide hay **imposibilidad de deadlock**: si hay conflicto, la transacción se aborta y se reintenta.

### 5.6 Esperar condiciones: `retry`, `check` y `orElse`
- **`retry :: STM a`**: aborta la transacción y la reintenta **más tarde**. Reintentar enseguida sería ineficiente, así que la implementación extrae del log las **lecturas** (dependencias) y **despierta** al thread cuando otra transacción modifica alguna de ellas.
```haskell
extraerSi cta n = do
  saldo <- readTVar cta
  check (n <= saldo)          -- check True = return (); check False = retry
  writeTVar cta (saldo - n)
```
- Ejemplo de la teórica: `atomically (extraerSi cta 101)` con saldo 100 queda dormido hasta que otro thread deposita 10, y recién ahí retira.
- **`orElse a1 a2`**: prueba `a1`; si hace `retry`, **descarta sus efectos** y prueba `a2`; si `a2` también hace `retry`, el hilo duerme hasta que cambie alguna dependencia de **cualquiera** de las ramas. Ejemplo: `extraerAlt cta1 cta2 monto = orElse (extraerSi cta1 monto) (extraerSi cta2 monto)`.
- *(Fuera de las slides)* `check` es el `while (!cond) wait()` de Mesa pero sin `signal`: escribir la TVar despierta a los interesados. Si una parte de una transacción compuesta hace `retry`, se descarta **toda** la transacción, incluidas las escrituras previas.

### 5.7 Sin IO dentro de una transacción
- Si dentro de un `atomically` se usa una acción `IO ()` (por ejemplo un `putStr`), **no compila**: la mónada STM no tiene efectos IO.
- *(Fuera de las slides)* Tiene sentido porque una transacción puede ejecutarse varias veces (por conflicto o por `retry`) y el log solo sabe deshacer escrituras a TVars. El patrón es calcular adentro, devolver el resultado e imprimir afuera.

### 5.8 Casos de estudio
- **Buffer transaccional**: `type Buf a = TVar [a]`. `put` agrega al final; `get` lee la lista y, si está vacía, hace **`retry`**, de modo que el consumidor duerme hasta que un `put` modifique el buffer.
- **Clases de STM**:

| Estructura | Capacidad | Esperan |
|---|---|---|
| `TVar` | celda | no |
| `TQueue` | ilimitada | `readTQueue` (vacía) |
| `TBQueue` | acotada | leer (vacía) / escribir (llena) |
| `TMVar` | exactamente 1 | `take` (vacía) / `put` (llena) |
| `TChan` | ilimitada | `readTChan` (vacía) |
| `TArray` | fija, indexada | no |

- **Barbero durmiente**: `Barberia` con `sillasLibres :: TVar Int` y `colaEspera :: TQueue String`. `entrar` es atómico: si no hay sillas devuelve `False` (el cliente se va); si hay, ocupa una silla y se encola. `atender` hace `readTQueue` (espera si no hay clientes: el barbero "duerme") y libera la silla. El corte de pelo (`threadDelay`, `putStrLn`) va **afuera** del `atomically`.
- **Fumadores**: la mesa tiene tres `TVar Bool`. Cada fumador hace `check (ing1 && ing2)` y limpia la mesa en **una sola transacción**: tomar los dos ingredientes es atómico, sin quedarse con uno solo. Cada agente hace `check` de que la mesa esté vacía y pone sus dos ingredientes.

### 5.9 Propiedades de progreso
*(Las slides solo afirman que STM no introduce deadlocks; el resto es fuera de las slides, en parte del apunte de práctica. Cayó en los dos finales.)*
- **Deadlock por locks: no.** Una transacción no retiene nada mientras corre ni mientras espera: `retry` descarta el log y el thread duerme sin "tener" ninguna TVar. No hay espera circular sobre recursos retenidos.
- **Bloqueo lógico de todos: sí puede pasar.** Ocurre cuando un conjunto de threads está dormido en `retry` y cada uno espera un cambio que solo produciría otro también dormido. Ejemplos: avisar y esperar en el **mismo** `atomically` (el `retry` descarta el aviso), o filósofos que toman cada tenedor en un `atomically` distinto (se vuelve a construir un lock encima de TVars). GHC a veces lo detecta: `thread blocked indefinitely in an STM transaction`.
- **Livelock: en el modelo de validación al commit, no.** Una transacción aborta por conflicto solo porque **otra commiteó**, así que siempre hay progreso global (parecido a lock-free).
- **Inanición: sí.** Una transacción **larga** que lee mucho puede ser invalidada siempre por transacciones cortas que escriben parte de su read set. También puede pasar con `retry`: al despertar se re-ejecuta y gana el primero que commitea, no el que más esperó, porque no hay cola FIFO.
- También puede pasar que un `retry` no se despierte nunca si la condición depende de algo que no se leyó con `readTVar` dentro de esa misma transacción.

### Para llevarse
- STM reemplaza locks por `atomically`: atomicidad + aislamiento, ejecución optimista con un log local, validación y commit o re-ejecución.
- Los locks no componen (`transferir` con dos `synchronized` da deadlock); las transacciones sí: las funciones devuelven `STM` y quien las usa decide qué va junto en un `atomically`.
- Haskell lo hace seguro con tipos: las TVars solo se tocan en `STM`, `atomically` es el único puente a IO y adentro no hay IO (porque se puede re-ejecutar).
- `retry`/`check` esperan sin busy waiting (duermen sobre lo leído); `orElse` compone alternativas.
- No hay deadlock del mecanismo, pero sí puede haber bloqueo lógico del programa y **inanición** de transacciones largas o desafortunadas.
