## 1. Exclusión mutua y modelo de cómputo
> Teórica: `teoricas/primer-parcial/01-Mutex.pdf` · slides clave: pp. 16–25 (orden parcial, entrelazado, no determinismo), 32–36 (atomicidad, independencia del tiempo), 41–45 (grafo de estados, pérdida de actualización), 46–58 (safety/liveness/fairness), 59–61 (definición y requisitos), 62–80 (Algoritmos I, II, III), 81–84 (Dekker, Peterson, Bakery), 85–89 (test-and-set, exchange, CAS, fetch-and-add), 90 (busy waiting)

### La idea, como la dirías en voz alta
Un programa concurrente ejecuta un entrelazado arbitrario de las instrucciones atómicas de sus procesos. Nunca sabemos cuál va a tocar, y la correctitud no puede depender de tiempos ni de velocidades. Por eso `x := x + 1` en dos threads puede perder un incremento: se parte en leer, sumar y escribir, y el otro se puede meter en el medio. El problema de la exclusión mutua es construir, solo con lo que la máquina garantiza atómico, un pre-protocolo y un post-protocolo alrededor de la sección crítica. Tienen que asegurar que nunca hay dos procesos adentro (safety), que si varios quieren entrar alguno entra (sin deadlock) y que todo el que quiere entrar tarde o temprano entra (sin inanición). La gracia de la clase es que **sí se puede solo con read/write atómicos** (Dekker y Peterson para 2, Bakery para N). Pero es difícil: los intentos ingenuos fallan cada uno de una manera distinta, todo es espera activa, y por eso después aparecen operaciones atómicas más fuertes y semáforos.

### Conceptos que tenés que poder definir con tus palabras
- **Concurrencia vs. paralelismo**: paralelismo es que dos pasos se solapen en el tiempo físico (hace falta multiprocesador). Concurrencia es *paralelismo potencial*: un orden parcial, que un único procesador ejecutaría como alguna linealización. Importa porque razonamos sobre el modelo, no sobre la cantidad de CPUs.
- **Entrelazado (interleaving)**: la semántica que usa la materia. Una ejecución es una secuencia de acciones atómicas de cualquier proceso, en cualquier orden que respete el orden de cada proceso. La otra opción es *true concurrency* (órdenes parciales puros), que no usamos.
- **Atomicidad**: una instrucción es atómica si no se puede intercalar con otra atómica y no tiene estados intermedios visibles. Por defecto asumimos atómicas la lectura y la escritura de variables compartidas, y las expresiones sobre locales. Ojo: `x := x+1` **no** es atómica.
- **No determinismo / no composicionalidad**: el mismo programa con el mismo estado inicial da resultados distintos. Además, `x:=1` ≃ `x:=0; x:=x+1` en secuencial, pero no en contexto `[·] | x:=1`. La equivalencia deja de ser congruencia porque el estado se puede alterar desde afuera durante la ejecución.
- **Independencia del tiempo**: ningún programa puede apoyarse en `sleep` o en la velocidad de la CPU. `sleep(1000); x:=1 | x:=2` puede terminar con `x=1` o con `x=2`.
- **Modelo de ejecución (grafo de estados)**: los nodos son (PC de cada proceso, valores de las variables) y los arcos son "ejecutar una próxima instrucción habilitada". Una ejecución es un camino. Así se analizan los algoritmos: buscando estados malos alcanzables.
- **Safety**: "nada malo pasa nunca". Vale en todo estado y se viola con una traza finita. Un programa que no hace nada la cumple trivialmente.
- **Liveness**: "algo bueno pasa tarde o temprano". Se viola con una traza *infinita*.
- **Fairness débil**: si una instrucción está continuamente habilitada, tarde o temprano se ejecuta. Sin esto, "q nunca corre" sería una ejecución válida y ninguna propiedad de liveness se podría probar (ejemplo `while(flag = false)` | `flag = true`).
- **Sección crítica / exclusión mutua**: la SC es la parte que no se puede ejecutar a la vez que otra SC. Exclusión mutua es el problema de garantizar eso. Supuestos del esquema: la SC siempre termina, la sección no crítica puede no terminar, y no comparten variables con el protocolo.
- **Los tres requisitos** (slide 61): (1) exclusión mutua (safety); (2) ausencia de deadlock: si varios intentan, alguno entra (progreso *global*); (3) ausencia de inanición: cualquiera que intenta, entra (progreso *individual*). (3) implica (2).
- **Deadlock vs. livelock** (slide 75): en el Algoritmo II los dos giran para siempre en el `while`. El slide aclara que *técnicamente* es un **livelock**: los threads siguen ejecutando (espera activa) pero el sistema no avanza. En un deadlock "clásico" están todos bloqueados.
- **Busy waiting**: esperar evaluando una condición en un loop. Gasta CPU. Todas las soluciones de esta clase lo hacen, y es la motivación de los semáforos.

### Pseudocódigo que te pueden pedir

**Peterson (2 procesos, solo read/write atómicos)**
```
shared turno = 0
shared flag = { false, false }

thread id                      // id ∈ {0,1}
  // seccion no critica
  otro = (id + 1) % 2
  flag[id] = true              // 1. "quiero entrar"
  turno = otro                 // 2. "pero le cedo el paso" (el ÚLTIMO en escribir turno espera)
  while (flag[otro] && turno == otro) ;   // espero solo si el otro quiere Y es su turno
  // seccion critica
  flag[id] = false             // ya no quiero
  // seccion no critica
```

**Bakery (N procesos, solo read/write atómicos)**
```
shared entrando[n] = {false,...}
shared numero[n]   = {0,...}

thread id
  entrando[id] = true                          // "estoy sacando número"
  numero[id] = 1 + max(numero[1..n])           // NO atómico: dos pueden sacar el mismo
  entrando[id] = false
  for (j = 1; j <= n; ++j)
    while (entrando[j]) ;                      // espero a que j termine de sacar número
    while (numero[j] != 0 &&
           (numero[j] < numero[id] ||          // j tiene número menor
            (numero[j] == numero[id] && j < id))) ;   // empate: desempata el id
  // seccion critica
  numero[id] = 0
```

**Ticket lock con fetch-and-add (slide 89)**
```
shared ticket = 0, turno = 0
thread id
  int miTurno
  fetch-and-add(ticket, miTurno, 1)   // atómico: saco número único
  while (turno != miTurno) ;          // espero a que me llamen
  // seccion critica
  fetch-and-add(turno, miTurno, 1)    // llamo al siguiente (FIFO)
```

### Cadena de repreguntas

**P:** ¿Qué es el problema de la exclusión mutua?
**R:** Tengo N procesos que repiten: sección no crítica, pre-protocolo, sección crítica, post-protocolo. Hay que diseñar los protocolos para que (1) nunca haya dos en la SC (safety), (2) si varios intentan entrar, alguno entre (sin deadlock), y (3) todo proceso que intenta, entre (sin inanición). Se asume que la SC termina y que la no crítica puede no terminar. Un protocolo que no deja entrar a nadie cumple (1) trivialmente: el desafío es tener las tres.

**P:** ¿Se puede resolver si lo único atómico es leer y escribir una variable?
**R:** Sí. Para 2 procesos con Dekker o Peterson, y para N con Bakery. No es obvio: el problema es que "mirar si está libre" y "marcarlo ocupado" son dos pasos, y el otro se puede meter en el medio. Los algoritmos evitan necesitar esa atomicidad con *dos* ideas combinadas: banderas de intención (`flag`) y un desempate (`turno` o el id).

**P:** Mostrame por qué falla el intento ingenuo con una sola bandera (Algoritmo I).
**R:** `while(flag); flag = true; SC; flag = false`. Rompe **exclusión mutua**. Traza: p evalúa `flag` = false y sale del while; q evalúa `flag` = false y sale del while; p hace `flag = true`; q hace `flag = true`. Estado (p3, q3): los dos en la SC. El chequeo y la escritura no son atómicos juntos.

**P:** ¿Y si cada uno levanta su propia bandera antes de mirar la del otro (Algoritmo II)?
**R:** `flag[id] = true; while(flag[otro]);`. Ahora vale exclusión mutua: para entrar, cada uno escribió su flag *antes* de leer la del otro y la vio en false, así que no pueden estar los dos. Pero se rompe la **ausencia de deadlock**: p hace `flag[0] = true`, q hace `flag[1] = true`, y los dos giran para siempre. El slide lo llama técnicamente *livelock*, porque siguen ejecutando (espera activa) sin progreso.

**P:** ¿Y con un turno estricto (Algoritmo III)?
**R:** `while(turno != id); SC; turno = otro`. Cumple exclusión mutua y el slide dice que no hay deadlock. Falla la **inanición**: la alternancia es obligatoria. Si el thread 0 se queda para siempre en su sección no crítica (está permitido), el turno nunca vuelve al 1 y el 1 no entra más. Ojo con la simplificación de borrar las secciones no críticas: oculta justamente este problema (slide 79).

**P:** ¿Cómo arregla Peterson las dos cosas a la vez?
**R:** Combina II y III. La bandera hace que solo espere si el otro *quiere*, y eso arregla III. El `turno = otro` desempata cuando los dos quieren, y eso arregla II. Por qué hay mutex: supongamos los dos adentro y sea p el último que escribió `turno`, así que `turno = q`. p pasó el while, entonces vio `flag[q] = false` (la otra opción, `turno == p`, es imposible). Pero q escribió `flag[q] = true` antes que su `turno = p`, que fue antes que la escritura de p, así que al momento del chequeo de p la bandera de q ya estaba en true. Absurdo. Sin inanición: si p espera y q sale y vuelve a intentar, q mismo pone `turno = p` y se queda esperando, así que q pasa a lo sumo una vez delante de p.

**P:** ¿Importa el orden entre `flag[id] = true` y `turno = otro`?
**R:** Sí. Si los invertís se rompe el mutex. Traza: p `turno = 1`; q `turno = 0`; q `flag[1] = true`; q chequea `flag[0]` = false y entra; p `flag[0] = true`; p chequea `flag[1] && turno == 1`, pero `turno` es 0, así que entra. Los dos adentro. *(Contraejemplo propio, fuera de las slides.)*

**P:** ¿Funciona con muchos procesos?
**R:** Dekker y Peterson, tal cual, "sólo sirven para dos procesos" (slide 83). Para N la teórica da **Bakery**: cada uno saca número (`1 + max`) y entra el de número más chico, con empates resueltos por id. Funciona con read/write atómicos, pero los números **no están acotados** (crecen mientras haya contención continua) y hace falta un arreglo por proceso. *(Fuera de las slides: también se puede generalizar Peterson con el "filter lock" de N−1 niveles o con un torneo de Petersons en árbol. Hay una cota inferior: con solo read/write hacen falta al menos N variables compartidas para N procesos (Burns–Lynch). O sea que el costo en espacio crece con N y no se puede evitar.)*

**P:** En Bakery, ¿para qué está `entrando`? Si el `max` ya da números crecientes…
**R:** Porque `numero[id] = 1 + max(...)` no es atómico. Sin `entrando`: i lee todos los números (todos 0) y calcula 1, pero todavía no escribe. j saca 1, recorre, ve `numero[i] = 0` y entra a la SC. Después i escribe 1, recorre, ve `numero[j] == numero[i]` con `i < j`, así que i tiene prioridad y también entra. `while(entrando[j])` obliga a esperar a que j termine de sacar número antes de compararse con él.

**P:** ¿Y el `j < id`? ¿Si lo saco?
**R:** Los empates son posibles (dos calculan el max a la vez). Si la condición de espera queda `numero[j] <= numero[id]`, los dos empatados se esperan mutuamente para siempre y hay **deadlock** (el mutex sigue valiendo). Si queda `<` estricto, los dos empatados pasan y se rompe el **mutex**. Esto es la Guía 1, ejercicios 9 y 13.

**P:** ¿Y si tengo operaciones atómicas más fuertes?
**R:** Se vuelve trivial, porque "mirar y marcar" es un solo paso: test-and-set, exchange, compare-and-swap (`while(CAS(comp,false,true));` gira mientras el valor viejo era true) y fetch-and-add. Con TAS/CAS vale mutex y sin deadlock (alguno gana siempre), pero **no** garantizan ausencia de inanición: un proceso puede perder la carrera cada vez. Fetch-and-add en el *ticket lock* sí da orden FIFO: cada uno saca un ticket único y entra cuando `turno` llega a su número, así que no hay inanición. Además funciona para N sin cambiar nada.

**P:** ¿Qué tienen de malo todas estas soluciones?
**R:** **Busy waiting**: el que espera consume CPU girando en el while (slide 90). En un monoprocesador es peor: el que gira le roba tiempo justo al proceso que tiene que liberar. Lo deseable es *suspender* al proceso hasta que pueda entrar, y eso es lo que hacen los semáforos (bloqueo con cola en el SO). El spinlock solo conviene en multiprocesador con esperas cortas, porque evita el cambio de contexto.

**P:** ¿Peterson anda tal cual en un procesador moderno o en Java?
**R:** *(Fuera de las slides.)* No necesariamente. Las slides asumen un modelo de entrelazado en el que lo que escribe uno lo ve el otro en orden (consistencia secuencial). Los CPUs reales y los compiladores reordenan, por ejemplo con store buffers: "escribo mi flag, leo la del otro" puede ejecutarse como "leo, después escribo", y vuelve el problema del Algoritmo I. Hacen falta barreras de memoria o variables `volatile`/atómicas.

### Variaciones de problemas de la cursada
- **Bakery para 2 con `np = nq + 1` (Guía 1 ej. 9):** como la asignación no es atómica, los dos pueden sacar el mismo número, y con la guarda estricta `np > nq` pasan los dos: se rompe el mutex. Si la asignación *fuera* atómica nunca hay empate no nulo y el algoritmo es correcto. Moraleja: la correctitud depende del grano de atomicidad.
- **Bakery sin `j < id` / con `<=` (Guía 1 ej. 13):** con el empate se esperan mutuamente: deadlock, pero el mutex sigue valiendo. Variación: si cambiás la regla de desempate por cualquier orden total entre ids, sigue andando.
- **Fetch-and-add mal usado (Guía 1 ej. 14):** el post-protocolo decrementa `ticket` en vez de incrementar `turno`. Solo entra quien sacó 0 y el resto espera para siempre: deadlock, aunque el mutex vale "de casualidad". El arreglo es el ticket lock del slide.
- **Peterson "en anillo" para n (Guía 1 ej. 11):** encadenar las banderas del vecino no generaliza Peterson. Con n = 3 se encuentra una traza que viola mutex. Para N hace falta Bakery, o filter/torneo (fuera de las slides).

### Trampas / confusiones típicas
- Decir "no se puede con read/write". **Sí se puede** (Peterson, Bakery). Lo que no se puede es hacerlo *eficiente* o con espacio constante para N.
- Analizar con un grano de atomicidad demasiado grueso (por ejemplo, tomar `numero[id] = 1+max(...)` o `x := x+1` como atómicos) y concluir que es correcto.
- Simplificar borrando las secciones no críticas: esconde el bug de inanición del Algoritmo III.
- Confundir ausencia de deadlock (progreso global: *alguno* entra) con ausencia de inanición (*cada uno* entra).
- Olvidarse de la fairness al probar liveness: sin fairness débil nada termina.
- "q va a ganar porque el otro tiene un `sleep`": no se puede suponer nada de tiempos.
- Usar "deadlock" para el Algoritmo II sin aclarar: el slide lo marca como livelock, porque los threads siguen ejecutando.

### Conexiones con otros temas
- **Semáforos (§2)**: resuelven la exclusión mutua sin busy waiting, bloqueando en una cola. La pregunta de inanición reaparece como semáforo débil vs. fuerte.
- **Monitores / Hoare–Mesa**: un monitor da exclusión mutua implícita sobre sus procedimientos. La pregunta "¿un monitor resuelve exclusión mutua?" vuelve a estos tres requisitos.
- **Estructuras lock-free y STM**: CAS es la base de las estructuras sin locks. "Pierdo la carrera para siempre" es la misma inanición que con TAS. Safety/liveness/fairness son el vocabulario que se formaliza después en LTS y LTL/CTL.

---

## 2. Semáforos
> Teórica: `teoricas/primer-parcial/02-Semaforos.pdf` · slides clave: pp. 9–24 (definición, representación, invariantes), 25–45 (semáforo binario y mutex para 2), 46–54 (N procesos, débil vs. fuerte), 56–59 (orden de ejecución / mergesort), 60–85 (productor/consumidor), 86–108 (filósofos), 109–114 (lectores/escritores), 115 (spinlock)

### La idea, como la dirías en voz alta
Un semáforo es un contador de "permisos" con una cola de procesos bloqueados. `wait` toma un permiso, y si no hay se duerme sin gastar CPU. `signal` devuelve un permiso, y si hay alguien dormido se lo pasa directamente. Con eso resolvés de manera uniforme dos cosas distintas. Una es la **exclusión mutua** (semáforo en 1: un único permiso que pasa de mano en mano). La otra es la **sincronización de orden** (semáforo en 0: "no sigas hasta que yo te avise"; un semáforo contador: "cuántos elementos o lugares hay"). Para razonar sobre la correctitud no se mira el código línea por línea: se usa el invariante `S.V = k + #signal − #wait` y se relaciona con lo que queremos contar (cuántos están en la SC, cuántos elementos hay en el buffer). Siguen siendo de bajo nivel: un `wait` de más, un `signal` de menos o un orden mal elegido y tenés deadlock o una carrera. Los problemas clásicos (productor/consumidor, filósofos, lectores/escritores) son el catálogo de esos errores y de sus patrones de solución.

### Conceptos que tenés que poder definir con tus palabras
- **Semáforo**: TAD con `int V` (≥ 0) y `conjunto L` de procesos bloqueados. Invariante de representación: `V > 0 ⇒ L = ∅`. `wait`: si `V > 0`, decrementa; si no, me agrego a L y me bloqueo. `signal`: si `L = ∅`, incrementa; si no, saca *algún* p de L y lo pone en ready **sin tocar V** (le pasa el permiso directo). Las dos operaciones son atómicas.
- **Invariante del semáforo**: `S.V = k + #signal − #wait`, y `S.V ≥ 0`. Un proceso bloqueado *no* cuenta como wait completado. Es la herramienta de todas las pruebas.
- **Semáforo binario (mutex)**: V ∈ {0,1}. En las slides, `signal` con V = 1 es *undefined*.
- **Semáforo débil vs. fuerte**: débil quiere decir que L es un conjunto y `signal` despierta a cualquiera. Fuerte (fair) quiere decir que L es una cola FIFO. Con débil y N ≥ 3 procesos hay inanición posible. Con fuerte, quien espera tiene a lo sumo N−2 adelante: sin inanición.
- **Invariante de la solución de mutex**: `#CS + S.V = 1`. Da exclusión (`#CS ≤ 1`) y ausencia de deadlock (dos bloqueados implicaría `0 + 0 = 1`).
- **Semáforos partidos (split)**: un grupo de semáforos cuya suma es ≤ N. Si N = 1 es un *split binary semaphore* (por ejemplo `notEmpty + notFull = 1` en el buffer de capacidad 1). No es un tipo nuevo: es una técnica de diseño.
- **Productor/consumidor**: `notEmpty` cuenta elementos (para el consumidor) y `notFull` cuenta lugares (para el productor). Hay una dualidad: el productor "consume lugares" igual que el consumidor consume datos.
- **Lightswitch** *(nombre de la práctica, no de las slides)*: "el primero que entra toma el recurso para todo el grupo, el último que sale lo suelta". Es el patrón de `#lect` con `escribir`.
- **Spinlock / busy-wait semaphore**: `wait` es `while (S.V <= 0) ; S.V--`. No hay cola ni cambio de contexto, pero gasta CPU. Sirve en multiprocesador con esperas cortas.

### Pseudocódigo que te pueden pedir

**Buffer acotado, múltiples productores y consumidores (slide 85)**
```
Dato[N] buffer; int inicio := 0, fin := 0
Semáforo notFull  = Semaforo(N)          // lugares libres
Semáforo notEmpty = Semaforo(0)          // elementos disponibles
Semáforo mutexP = SemáforoBinario(1)     // protege inicio (entre productores)
Semáforo mutexC = SemáforoBinario(1)     // protege fin (entre consumidores)

Productor                               Consumidor
while (true) {                          while (true) {
  d := produce()                          notEmpty.wait()     // reservo un elemento
  notFull.wait()     // reservo lugar     mutexC.wait()
  mutexP.wait()                           d := buffer[fin]
  buffer[inicio] := d                     fin := (fin + 1) % N
  inicio := (inicio + 1) % N              mutexC.signal()
  mutexP.signal()                         notFull.signal()    // libero un lugar
  notEmpty.signal()  // hay un dato más   consume(d)
}                                       }
```

**Lectores/escritores con prioridad escritores (slides 113–114)**
```
Semáforo escribir = SemáforoBinario(1)   // el recurso: 1 escritor, o el grupo de lectores
Semáforo leer     = SemáforoBinario(1)   // la "puerta" de los lectores; la cierran los escritores
Semáforo mutexL   = SemáforoBinario(1)   // protege #lect
Semáforo mutexE   = SemáforoBinario(1)   // protege #esc
Semáforo mutex    = SemáforoBinario(1)   // a lo sumo UN lector compitiendo por leer
int #lect := 0, #esc := 0                // #esc = escritores esperando + el que escribe

Lector                                   Escritor
while (true) {                           while (true) {
  mutex.wait()                             mutexE.wait()
    leer.wait()                              #esc := #esc + 1
      mutexL.wait()                          if (#esc == 1) then
        #lect := #lect + 1                     leer.wait()      // 1er escritor cierra la puerta
        if (#lect == 1) then               mutexE.signal()
          escribir.wait() // 1er lector
      mutexL.signal()                      escribir.wait()
    leer.signal()   // suelto la puerta    // escribir
  mutex.signal()    // ANTES de leer       escribir.signal()
  // leer  (muchos a la vez)
  mutexL.wait()                            mutexE.wait()
    #lect := #lect - 1                       #esc := #esc - 1
    if (#lect == 0) then                     if (#esc == 0) then
      escribir.signal() // último lector       leer.signal()    // último escritor abre
  mutexL.signal()                          mutexE.signal()
}                                        }
```
Son **dos lightswitches cruzados**: los lectores, como grupo, toman `escribir`, y los escritores, como grupo, toman `leer`. Con prioridad *lectores* (slide 112) queda solo el primero: el lector hace `mutex.wait(); #lect++; if (#lect==1) escribir.wait(); mutex.signal(); leer; mutex.wait(); #lect--; if (#lect==0) escribir.signal(); mutex.signal()`, y el escritor `escribir.wait(); escribir; escribir.signal()`.

**Para qué sirve cada semáforo en prioridad escritores, y qué se rompe si lo sacás**

| Semáforo | Rol | Si lo sacás… |
|---|---|---|
| `escribir` | Exclusión sobre el recurso: un escritor, o el grupo de lectores | **Se rompe safety.** Un lector ya anotado está leyendo, llega un escritor, cierra `leer` y escribe con el lector adentro. También pueden escribir dos escritores a la vez. |
| `leer` | Puerta de entrada de los lectores. El primer escritor la cierra y el último la abre, así que mientras haya escritores esperando no se anotan lectores nuevos | Safety se mantiene (la da `escribir`), pero **se pierde la prioridad**: vuelve a ser prioridad lectores y los escritores pueden sufrir inanición. |
| `mutexL` | Hace atómico "`#lect±1` + preguntar si soy el primero o el último" | En la entrada los lectores ya están serializados por `mutex`/`leer`, pero **la salida no**. Traza: R1 leyendo (`#lect=1`). R1 sale y lee 1 en un local. R2 entra, lee 1 y escribe 2: no es el primero, así que no toma `escribir`. R1 escribe 0, "es el último" y hace `escribir.signal()`. Ahora R2 lee con `escribir` libre y entra un escritor: **se rompe la exclusión**. Otro caso: dos lectores salen a la vez y se pierde un decremento. `#lect` no vuelve a 0, `escribir` no se libera nunca, el primer escritor cierra `leer` y se bloquea en `escribir`: **deadlock** de todos. |
| `mutexE` | Hace atómico "`#esc±1` + ¿soy el primero/último escritor?" | Carrera sobre `#esc`. Si se pierde un decremento, nadie ve 0 y `leer` queda cerrado para siempre: **los lectores no entran nunca más**. Si dos ven 0, hay dos `leer.signal()` y el slide define como *undefined* el `signal` sobre un binario en 1. Si se pierde un incremento, dos escritores "primeros" hacen `leer.wait()` y `#esc` se desincroniza, terminando en lo mismo. |
| `mutex` (externo, solo lectores) | Garantiza que **a lo sumo un lector** esté tomando o esperando `leer`. El resto espera en `mutex`. Así, cuando un escritor llega y hace `leer.wait()`, en `leer.L` no hay otros lectores: el próximo `leer.signal()` lo despierta **a él** | La safety **no** se rompe. Lo que se rompe es la **prioridad**: muchos lectores pueden estar encolados en `leer.L` junto con el escritor. Con `leer` débil, cada lector que suelta `leer` puede despertar a otro lector en vez del escritor, y si siguen llegando lectores **el escritor puede esperar indefinidamente**. Con `leer` fuerte (FIFO) igual tiene que esperar a todos los lectores encolados antes que él: hay prioridad, pero degradada. |

Otros detalles de orden:
- El lector suelta `leer` y `mutex` **antes** de leer. Si los retuviera durante `// leer`, los lectores quedarían serializados y no habría lectura concurrente.
- El primer escritor hace `leer.wait()` con `mutexE` tomado. Si tiene que esperar (un lector está justo anotándose), los otros escritores esperan en `mutexE`, lo cual está bien porque el lector suelta `leer` enseguida.
- **Contra de esta versión:** si los escritores no paran de llegar, `#esc` nunca llega a 0 y **los lectores sufren inanición**. Es el problema espejo de prioridad lectores.

### Cadena de repreguntas

**P:** ¿Qué es un semáforo y en qué mejora a lo de la clase anterior?
**R:** Es un contador no negativo más una colección de procesos bloqueados, con `wait` y `signal` atómicos (los implementa el SO). La mejora es que el que espera **se bloquea** en vez de girar: no hay busy waiting. Además el mismo mecanismo sirve para mutex (inicial 1), para señalizar orden (inicial 0) y para contar recursos (inicial k).

**P:** Demostrame que `S.wait(); SC; S.signal()` da exclusión mutua.
**R:** Se usa el invariante `S.V = 1 + #signal − #wait`. Como cada proceso en la SC hizo un wait más que signals, `#CS = #wait − #signal`, y sumando queda `#CS + S.V = 1`. Como `S.V ≥ 0`, `#CS ≤ 1`. Sin deadlock: si todos los procesos estuvieran bloqueados en `wait`, sería `S.V = 0` y `#CS = 0`, y entonces `0 + 0 = 1`, absurdo.

**P:** ¿Y es libre de inanición?
**R:** Para **2 procesos sí**, incluso con semáforo débil: si p está bloqueado para siempre, `S.V = 0`, así que `#CS = 1` y q está adentro. q sale, hace `signal`, y como `L = {p}` despierta a p. Para **N ≥ 3 no**, con semáforo débil: `L` puede tener a q y a r, y `signal` puede despertar siempre a otro (traza del slide 50: p y r se turnan y q nunca entra). Se arregla con **semáforo fuerte** (FIFO): a lo sumo N−2 procesos delante, así que después de N−2 signals p está primero y entra en el siguiente.

**P:** Fijate que en `signal`, si hay bloqueados, V no se incrementa. ¿Por qué importa?
**R:** Porque el permiso se *pasa directo* al despertado y nadie se lo puede robar en el medio. Si `signal` hiciera `V++` y el despertado tuviera que volver a competir, un proceso que llega justo podría tomar el permiso antes (barging), y ni siquiera el semáforo "fuerte" evitaría la inanición. *(La comparación con barging es fuera de las slides. Es la misma discusión que Hoare vs. Mesa en monitores.)*

**P:** Productor/consumidor con buffer infinito: ¿por qué alcanza con `notEmpty` y por qué funciona aunque `append` y `signal` no sean un paso atómico?
**R:** `notEmpty` cuenta elementos. Si el par fuera atómico, el invariante sería `notEmpty.V = #buffer`. Como no lo es, vale el relajado `notEmpty.V ≤ #buffer`. El productor primero agrega y después avisa, y en el medio hay un elemento "no contado", lo cual es seguro (a lo sumo el consumidor espera un poco más). El consumidor primero hace `wait`, o sea que *reserva* el elemento antes de sacarlo: si pasó, el elemento existe. Si invertís el orden en el productor (signal antes de append), el consumidor podría hacer `take` sobre un buffer vacío.

**P:** Buffer de tamaño N con un productor y un consumidor no lleva mutex. ¿Por qué con dos consumidores sí?
**R:** Con uno de cada lado, el productor solo toca `inicio` y el consumidor solo `fin`, y los semáforos garantizan que nunca estén en el mismo casillero (uno está lleno y el otro vacío). Con dos consumidores, ambos pasan `notEmpty.wait()` (hay 2 elementos), los dos leen `buffer[fin]` antes de que alguno incremente `fin`, y los dos consumen A: B se pierde (slide 81). `mutexC` serializa el par "leer `buffer[fin]`, incrementar `fin`".

**P:** ¿Por qué dos mutex (`mutexP`, `mutexC`) y no uno solo para todo?
**R:** Porque productores y consumidores tocan variables distintas (`inicio` y `fin`) y casilleros distintos. No hay conflicto entre ellos, así que con un solo mutex perdés concurrencia sin ganar nada. Si usás uno solo, **el orden importa**: `mutex.wait(); notFull.wait()` puede dar deadlock. Un productor toma el mutex, el buffer está lleno y se bloquea en `notFull` con el mutex tomado; el consumidor necesita el mutex para sacar y no puede. Regla: primero el semáforo de condición o contador, después el mutex. *(El caso del mutex único es una variación fuera de las slides. Con `mutexP` separado, retenerlo mientras esperás `notFull` solo frena a los otros productores, que igual no podrían avanzar.)*

**P:** Filósofos: ¿por qué la solución "cada uno toma izquierdo y después derecho" da deadlock, y cómo se arregla?
**R:** Si los 5 toman su tenedor izquierdo, todos esperan el derecho, que lo tiene el vecino: es una espera circular y nadie llega a un `signal`. Arreglos del slide. **(A)** Un semáforo `sillas = Semaforo(4)`: con a lo sumo 4 sentados hay a lo sumo 4 tenedores retenidos, queda uno libre y alguno come. **(B)** Romper la simetría: un filósofo toma primero el derecho, y así no puede cerrarse el ciclo.

**P:** En la solución (A), ¿hace falta que los semáforos sean fuertes?
**R:** El slide pide que **`sillas` sea fuerte**: lo usan los 5, y con uno débil un filósofo podría no conseguir nunca silla. Los `tenedores[i]` pueden ser débiles, porque cada tenedor lo disputan solo 2 filósofos: en su `L` hay a lo sumo uno, y el `signal` del vecino se lo pasa directo. Es el mismo argumento que el mutex para 2 procesos.

**P:** Lectores/escritores con prioridad lectores: ¿qué problema tiene?
**R:** Es correcto en safety. El primer lector toma `escribir` para todo el grupo y el último lo suelta. Pero si siempre hay al menos un lector adentro (llegan nuevos antes de que se vaya el último), `#lect` nunca vuelve a 0 y **el escritor sufre inanición**. Detalle: si llega un lector mientras escribe un escritor, se bloquea en `escribir.wait()` *con `mutex` tomado* y los demás lectores se bloquean en `mutex`. Eso está bien, porque igual tenían que esperar, y el escritor no necesita `mutex` para salir.

**P:** En prioridad escritores, ¿para qué sirve el `mutex` (el de afuera, el que solo usan los lectores)?
**R:** Para que **a lo sumo un lector a la vez compita por `leer`**. Sin él, cuando un escritor llega y hace `leer.wait()`, puede haber muchos lectores encolados en `leer.L`. Con un semáforo débil, cada lector que suelta `leer` puede despertar a otro lector, y el escritor puede quedar esperando indefinidamente mientras sigan llegando: se perdió la prioridad. Con `mutex`, el escritor tiene adelante como mucho el lector que en ese momento se está anotando, y ese lector *no espera nada* mientras tiene `leer`. Ojo: sacarlo **no** rompe la exclusión mutua, solo la prioridad (ver la tabla).

**P:** ¿Y `mutexL`? Si `mutex` ya serializa a los lectores que entran…
**R:** `mutex` y `leer` serializan solo las **entradas**. Las **salidas** (`#lect--`) no pasan por ahí, así que sin `mutexL` una entrada y una salida corren a la vez sobre `#lect`. Traza: R1 sale y lee `#lect` = 1; R2 entra, ve 1, escribe 2 y no toma `escribir`; R1 escribe 0 y suelta `escribir`; R2 sigue leyendo con un escritor adentro. **Viola safety.**

**P:** ¿Esta versión tiene algún problema de liveness?
**R:** Sí, la simétrica: con escritores llegando continuamente, `#esc > 0` siempre y `leer` nunca se abre, así que los **lectores sufren inanición**. No hay deadlock. Para no favorecer a nadie se agrega un molinete (*turnstile*) fuerte que todos atraviesan y que el escritor retiene mientras espera *(de la práctica, Guía 2 ej. 11–12; no está en las slides)*.

**P:** ¿Un semáforo con espera activa es un semáforo?
**R:** Cumple la misma interfaz y la misma safety (si el chequeo y el decremento son atómicos juntos), pero es un **spinlock**: sin cola, no hay orden y es como un semáforo débil, y gasta CPU. Conviene en multiprocesador con esperas cortas, porque te ahorrás el cambio de contexto (slide 115).

### Variaciones de problemas de la cursada
- **Orden de ejecución / mergesort (slide 59; Guía 2 ej. 1–5):** un semáforo en 0 por cada arco de precedencia (`S1`, `S2`, y merge hace `S1.wait(); S2.wait()`). Variación: si en vez de 2 sorts hay K, un único semáforo contador en 0, cada sort hace `signal` y merge hace K `wait`. Para alternancia estricta ABAB: dos semáforos cruzados con valores iniciales 1/0 (split binario).
- **Rendezvous / barrera (práctica, labo):** rendezvous de 2: `aLlego.signal(); bLlego.wait()` y lo simétrico (si los dos hacen wait primero, deadlock). Barrera de N reutilizable: contador con mutex más dos molinetes, porque con uno solo un thread rápido puede dar la vuelta y robarse un permiso de la ronda anterior.
- **Puente de una vía / baño (Guía 2 ej. 11–12):** es lectores/escritores *simétrico*, con un lightswitch por sentido sobre el mismo recurso. Sin molinete, un sentido puede monopolizar el puente (inanición del otro). Con molinete fuerte retenido por el primero del otro sentido se alternan. Variación "a lo sumo K autos": se agrega un semáforo contador `Semaforo(K)`.
- **Gimnasio, discos y aparatos (Guía 2 ej. 7):** tomar k unidades de a una sin un mutex alrededor da deadlock (dos clientes con pedidos a medias). Se arregla con un mutex para "juntar los k" y un orden global aparato → discos. Devolver *no* debe pedir ese mutex, o hay deadlock.

### Trampas / confusiones típicas
- Decir que la solución con un semáforo es libre de inanición para N "porque es un semáforo": depende de **débil vs. fuerte**.
- Hacer `mutex.wait()` antes de un `wait` de condición (`notFull`, `escribir`) cuando el que tiene que hacer el `signal` necesita ese mismo mutex: deadlock.
- Creer que el `mutex` externo de prioridad escritores es para proteger `#lect`. Eso lo hace `mutexL`. El externo es para la **prioridad**, no para la safety.
- Pensar que `mutexL` sobra porque `mutex` ya serializa: las *salidas* de los lectores no pasan por `mutex`.
- Retener `leer` o `mutex` durante la lectura: mata la concurrencia entre lectores.
- `#esc` cuenta también al que está escribiendo (se decrementa *después* de escribir). No son solo los que esperan.
- Olvidar que en las slides `signal` de un binario con V = 1 es *undefined*: un `signal` de más no es inocuo.
- En filósofos, confundir: (A) limita la concurrencia, (B) rompe la simetría. Las dos atacan la espera circular.

### Conexiones con otros temas
- **Exclusión mutua (§1)**: el semáforo es la versión sin busy waiting. El spinlock es exactamente el TAS/CAS de la clase anterior.
- **Monitores**: encapsulan el mutex y reemplazan los semáforos de condición por variables de condición. El "pasar el permiso directo" de `signal` es la semántica de Hoare, y si el despertado tiene que recompetir es Mesa (de ahí el `while` alrededor del `wait`).
- **Pasaje de mensajes / Go**: un semáforo de valor k se modela con un canal con buffer de capacidad k: `wait` = enviar un token (se bloquea si está lleno) y `signal` = recibir uno. También al revés: canal precargado con k tokens, con `wait` = recibir y `signal` = enviar. Productor/consumidor con buffer acotado *es* un canal con buffer, así que `notFull`/`notEmpty` desaparecen. *(La traducción es fuera de las slides de semáforos; ver la sección de mensajes.)*
