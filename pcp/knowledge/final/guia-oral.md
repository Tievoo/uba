# PCP — Guía para el final oral

> Final **oral, virtual y conceptual** (mail de Hernán): charlar temas teóricos y prácticos, ilustrarlos con ejemplos, explicar soluciones de la cursada y pensar variaciones. No hay que memorizar algoritmos ni sintaxis. **Repetir las diapositivas no alcanza.** Se escribe pseudocódigo en un documento compartido y después vienen repreguntas sobre ese mismo escenario, cada vez más finas.

## Cómo usar esta guía
1. Para cada tema, leé **"La idea, como la dirías en voz alta"** y probá decirla vos sin mirar.
2. Escribí el **pseudocódigo** de memoria *conceptual* (no exacta): lo importante es poder justificar cada línea ("¿qué se rompe si saco esto?").
3. La **cadena de repreguntas** es el corazón: tapá la **R:** y contestá antes de leerla.
4. Cerrá con la **sección 10** (cruces entre temas): ahí suelen ir las preguntas "de hilar fino".
5. Si querés ver la fuente, cada sección indica las páginas clave de la teórica. Lo marcado **(fuera de las slides)** es complemento: sirve para contestar mejor, pero no lo dijo el profe.

## Preguntas reales de finales → dónde está la respuesta

| Pregunta | Sección |
|---|---|
| ¿Qué es el problema de la exclusión mutua? | 1 |
| ¿Se puede con read/write atómicos? ¿Con muchos procesos? | 1 (Peterson, Bakery) |
| ¿Para qué sirve el `mutex` en lectores/escritores con prioridad a escritores? | 2 |
| ¿Un monitor resuelve la exclusión mutua? Hoare vs Mesa con escenarios | 3 |
| ¿STM puede tener deadlock? ¿Livelock? ¿Inanición? **(cayó en los dos finales)** | 5 + 10.2 |
| Modelá una cola con canales (¿con uno solo?) y un semáforo con canales | 6 + 10.1 |
| Go vs actores; escuchar dos tipos de mensajes: `receive` vs `select` | 7 + 10.3 |
| Paralelismo; ¿hay algo mejor que el scheduler greedy? | 8 |
| (no preguntadas aún) linealizabilidad, lock-free, LTS/LTL | 4, 9 |

## Índice
1. Exclusión mutua y modelo de cómputo
2. Semáforos
3. Monitores
4. Estructuras concurrentes (listas y colas)
5. Memoria transaccional (STM)
6. Mensajes y canales (Go)
7. Modelo de actores (Erlang)
8. Paralelismo (fork-join, work/span)
9. LTS y lógicas temporales
10. Cruces entre temas

---


---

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


---

## 3. Monitores
> Teórica: `teoricas/primer-parcial/03-Monitores.pdf` · slides clave: p. 2 (por qué no alcanzan los semáforos), pp. 3–10 (monitor = ADT + exclusión mutua), pp. 11–31 (variables de condición, wait/signal, implementación de waitC/signalC/empty), pp. 32–39 (semáforo con monitor), pp. 40–44 (buffer de 1), pp. 45–57 (E/W/S, IRR, Hoare vs Mesa), pp. 58–64 (`while`, fairness, semáforo equitativo con `empty`), pp. 65–70 (buffer N y lost wake-up), pp. 71–72 (filósofos), pp. 73–78 (lectores/escritores), p. 79 (semáforo vs condición), pp. 80–86 (Java). Apunte práctica: `practicas/primer-parcial/clase-3-apunte.pdf` (MonitorCasero, barrera con fase, CoDep, Mostrador, thread pool).

### La idea, como la dirías en voz alta
Los semáforos andan, pero son de muy bajo nivel: si me olvido un `signal` tengo deadlock, si me olvido un `wait` pierdo la exclusión, y la sincronización queda desparramada por el código, sin estar atada a los datos que protege (el apunte los compara con el `goto`). Un monitor (Hoare, 1974) junta un tipo abstracto de datos con la exclusión mutua: los datos son privados y **todas las operaciones del mismo monitor se ejecutan de a una**, sin que yo escriba ningún lock. Eso resuelve el "quién toca los datos ahora". Lo que no resuelve solo es el "esperá hasta que pase X" (buffer lleno, lector esperando que no haya escritor): para eso están las **variables de condición**, que son colas de procesos dormidos con `wait`/`signal`. El punto fino es qué pasa justo después de un `signal`, porque hay dos procesos que "quieren estar adentro": quien señalizó y quien se despertó. La disciplina que elijas (Hoare: el despertado corre ya; Mesa: el señalizador sigue) cambia cómo tenés que programar: con Mesa la condición puede dejar de valer antes de que el despertado corra, y por eso el `wait` va siempre adentro de un `while`.

### Conceptos que tenés que poder definir con tus palabras
- **Monitor** — ADT con campos privados + un único lock (mutex) implícito que garantiza que a lo sumo un proceso ejecuta código del monitor a la vez + variables de condición (p. 14). Importa porque la exclusión mutua queda garantizada en el borde del objeto: es imposible olvidarla.
- **Distintos monitores** — sus operaciones se entrelazan libremente (p. 4). La atomicidad es *por monitor*, no global.
- **Variable de condición** — cola FIFO de procesos suspendidos; **no guarda ningún valor** (p. 13). "Se llama variable y es una cola" (apunte). La condición real la escribe el programador con `if`/`while` sobre variables del monitor.
- **`wait(c)`** — **siempre** bloquea; mete al proceso en la cola de `c` y **libera el lock** como parte atómica de bloquearse (si no lo soltara, nadie podría entrar a cambiar lo que espera). Al despertar, sigue desde la instrucción siguiente al `wait` (p. 26), con el lock nuevamente tomado.
- **`signal(c)`** — despierta al primero de la cola de `c`; **si la cola está vacía no hace nada** (no se guarda, a diferencia de un semáforo, p. 25).
- **`signalAll(c)`** — despierta a todos los de la cola de `c` (en Java `notifyAll`).
- **`empty(c)`** — ¿hay alguien esperando en `c`? (p. 31). Sirve para "pasar el testigo".
- **E / W / S** (p. 48) — E: procesos que intentan entrar por primera vez; W: recién liberados de una condición; S: los que acaban de hacer `signal`. Una disciplina es un orden de prioridad entre estos grupos (13 posibles; poner E > W o E > S da inanición, p. 49).
- **Hoare / Signal y Espera Urgente / IRR** (Immediate Resumption Requirement) — `E < S < W`: el despertado toma el lock inmediatamente; el señalizador va primero en la cola del mutex (cola de urgentes); el mutex es fair (p. 52).
- **Mesa / Signal y Continúa** (Java, pthreads, C#) — `E = W < S`: el señalizador sigue corriendo; el despertado pasa a la cola de entrada y compite **en igualdad** con los que recién llegan; el mutex suele ser unfair (p. 52).
- **Lost wake-up** — un proceso queda dormido aunque ya podría avanzar, porque el `signal` que lo tenía que despertar no se hizo (o se gastó en otro) y los `signal` no se acumulan (pp. 70, 75).
- **Spurious wakeup** (apunte, sección 8.1) — `wait()` vuelve sin que nadie haya hecho `signal`. Lo permite la especificación de Java/POSIX. Es una segunda razón, independiente de Mesa, para usar `while`.
- **Pasar el testigo** — el que señaliza deja el estado ya asignado al despertado (en vez de liberar el recurso "al aire"), para que nadie se lo robe (p. 64).

### Pseudocódigo que te pueden pedir

**1) Semáforo con monitor, en sus tres versiones** (pp. 34–35, 59, 64):
```
monitor Semaforo {
  private int sv;               // pre: v >= 0
  private condition noCero;

  // (a) versión Hoare (p. 35): el if alcanza porque el despertado corre YA
  public void wait()   { if (sv == 0) wait(noCero); sv--; }
  public void signal() { sv++; signal(noCero); }

  // (b) versión Mesa (p. 59): while, porque alguien pudo bajar sv en el medio
  public void wait()   { while (sv == 0) wait(noCero); sv--; }
  // signal igual que (a). Correcto, pero NO fair: un recién llegado puede robar el permiso.

  // (c) versión Mesa equitativa (p. 64): paso de testigo con empty()
  public void wait()   { if (sv == 0) wait(noCero); else sv--; }
  public void signal() { if (empty(noCero)) sv++; else signal(noCero); }
  // si hay alguien esperando, el permiso NO pasa por sv: se le entrega "lógicamente"
  // al despertado, así que nadie que llegue en el medio puede tomarlo.
}
```

**2) Buffer acotado de capacidad N, Mesa** (p. 68). La versión Hoare (p. 66) es idéntica pero con `if`:
```
monitor Buffer {
  condition hayEspacio, conDato;
  int buffer[N]; int inicio = 0, fin = 0, cant = 0;

  void escribir(int dato) {
    while (cant == N) wait(hayEspacio);
    buffer[fin] = dato; fin = (fin + 1) % N; cant++;
    signal(conDato);          // SIEMPRE, no "if (cant == 1) signal" -> lost wake-up (p. 70)
  }
  int leer() {
    while (cant == 0) wait(conDato);
    int aux = buffer[inicio]; inicio = (inicio + 1) % N; cant--;
    signal(hayEspacio);
    return aux;
  }
}
```

**3) Monitor construido con semáforos: MonitorCasero** (apunte, sección 4). Da Mesa "naturalmente":
```
clase MonitorCasero:
  mutex = Semaphore(1)
  esperando = cola vacía (de semáforos)

  entrar():  mutex.acquire()
  salir():   mutex.release()
  esperar():
    miTurno = Semaphore(0)
    agregar miTurno al final de esperando
    mutex.release()       // 1ro suelto el lock (al revés: deadlock conmigo mismo)
    miTurno.acquire()     // me bloqueo en MI semáforo, no en uno compartido
    mutex.acquire()       // al despertar vuelvo a competir por el lock -> Mesa
  avisar():
    si esperando no está vacía: sacar el primero y release()
    // OJO: el mutex lo sigue teniendo quien avisó -> signal y continúa
  avisarATodos(): mientras no esté vacía, sacar y release()
```

### Cadena de repreguntas

**P:** ¿Qué es el problema de la exclusión mutua?
**R:** N procesos que alternan sección no crítica / pre-protocolo / sección crítica / post-protocolo; hay que diseñar los protocolos para que se cumplan (teórica 01): **exclusión mutua** (safety: a lo sumo uno en la SC), **ausencia de deadlock** (liveness: si varios intentan, alguno entra) y **ausencia de inanición** (liveness: todo el que intenta, tarde o temprano entra). Supuestos: la SC siempre termina, la no crítica puede no terminar, no comparten variables.

**P:** ¿Un monitor resuelve el problema de la exclusión mutua?
**R:** Hay que separar dos niveles. **Como herramienta, sí**: si meto la sección crítica adentro de una operación del monitor, la abstracción garantiza que dos procesos no la ejecutan a la vez (p. 4, ejemplo `Contador` pp. 6–10: `incrementar` tiene varias instrucciones y aun así el resultado es 2). Pero **no resuelve el problema desde cero**: el monitor está implementado con un lock (p. 14: "un único lock global"), y ese lock es a su vez una solución al problema de exclusión mutua que provee alguien de abajo (en el apunte, un `Semaphore(1)` en MonitorCasero; en la JVM, futex/`pthread_cond_wait` del SO; y en el fondo, instrucciones atómicas del hardware (fuera de las slides)). El monitor *traslada* el problema al lenguaje/runtime y lo encapsula.

**P:** ¿Y cumple las tres propiedades?
**R:** Exclusión mutua: sí, por construcción. Ausencia de deadlock en la entrada: sí, si el lock subyacente la tiene (cuando el monitor se libera, alguien de la cola de entrada entra). **Ausencia de inanición: depende de la fairness del lock**. En Hoare la slide dice "el mutex es fair"; en Mesa/Java "el mutex es generalmente unfair" (p. 52), así que un proceso en la cola de entrada podría perder siempre contra los que llegan. Y ojo: además el programador puede meter deadlocks propios con las condiciones (un `wait` sin `signal` correspondiente) o inanición (Mesa sin tickets).

**P:** Si el monitor ya da exclusión mutua, ¿para qué necesito variables de condición?
**R:** Porque muchos problemas necesitan **sincronización condicional**, no solo exclusión: el productor tiene que esperar si el buffer está lleno, el consumidor si está vacío (pp. 11–13). Si espero con busy-waiting adentro del monitor, tengo el lock tomado y nadie puede entrar a cambiar el estado: deadlock. Si salgo y reintento, es busy-waiting. `wait(c)` resuelve las dos cosas: me duerme **y suelta el lock atómicamente**, así otro puede entrar y, cuando cambie el estado, hacerme `signal`.

**P:** ¿En qué difiere el `wait` de una condición del `wait` de un semáforo? (la pregunta de p. 22)
**R:** (p. 79) El `wait` de semáforo puede o no bloquear (depende del contador); el de condición **siempre** bloquea, y decidir si hay que bloquearse es trabajo del programador con un `if`/`while`. El `signal` de semáforo siempre tiene efecto (incrementa o despierta); el de condición **se pierde si no hay nadie**. El semáforo desbloquea un proceso arbitrario (salvo que sea fuerte); la condición, al primero de la cola (FIFO). Y el desbloqueado por un semáforo puede seguir inmediatamente; el desbloqueado por una condición tiene que esperar a que el señalizador libere o deje el monitor. Ejemplo de por qué importa que `signal` no tenga memoria: Guía 3 ej. 1, `antesydespues(){antes; signal(permiso); despues}` / `importante(){wait(permiso); importante}`. Si el `signal` llega antes que el `wait`, se pierde y el thread de `importante` queda bloqueado para siempre, **incluso con Hoare**.

**P:** Después de un `signal(c)` hay dos procesos que pueden seguir. ¿Qué pasa con el lock? Contame Hoare.
**R:** Hoare (IRR, `E < S < W`): el lock pasa **directamente** al despertado W, que corre ya mismo. El señalizador S queda suspendido en la cola de urgentes, que tiene prioridad sobre la cola de entrada E (p. 53: "quien ejecuta signal se agrega al inicio de la cola de espera por el mutex"). Cuando W sale del monitor (o hace otro `wait`), el lock vuelve a S, y recién cuando no quedan W ni S entra alguien de E. Intuición (p. 51): S acaba de hacer verdadera la condición y nadie más corre en el medio, así que W **tiene certeza** de que sigue valiendo y alcanza con `if`. Si la cola de `c` está vacía, el `signal` no hace nada y S simplemente sigue.

**P:** ¿Y en Mesa?
**R:** Mesa (`E = W < S`): S **sigue corriendo** con el lock; W sale de la cola de `c` y pasa a la **cola de entrada**, donde compite en igualdad con los E (pp. 54–55). Entre el `signal` y el momento en que W vuelve a correr pueden pasar dos cosas: (1) S sigue modificando el estado después del `signal` (p. 56), y (2) cualquier E puede ganar el lock antes que W y cambiar el estado. Entonces, cuando W corre, la condición por la que lo despertaron **puede ya no valer** (p. 57). Por eso `if` → `while`: hay que reevaluar.

**P:** Dame un escenario concreto donde Mesa con `if` rompa el semáforo.
**R:** Semáforo de p. 35 (con `if`) bajo Mesa. Estado `sv = 0`, `p` dormido en `noCero`.
1. `q` hace `signal()`: `sv = 1`, `signal(noCero)` → `p` pasa a la cola de entrada. `q` sale.
2. Antes de que `p` recupere el lock, entra `r` con `wait()`: `sv == 1`, no espera, `sv--` → `sv = 0`. Sale.
3. `p` recupera el lock y sigue **después** del `wait` (no reevalúa el `if`): `sv--` → `sv = -1`.
Se violó el invariante `sv >= 0`: `p` y `r` pasaron los dos con un solo `signal`. Con `while`, en el paso 3 `p` ve `sv == 0` y vuelve a dormir. Bajo Hoare el paso 2 no puede ocurrir: en el paso 1 `p` corre inmediatamente (`sv = 0`), y `r` (que está en E) recién entra después de `p` y de `q`.

**P:** Con el `while` el semáforo Mesa ya es correcto. ¿Es fair?
**R:** No (pp. 60–63). Es safe, pero `p` puede perder la carrera contra un recién llegado una y otra vez: cada vez que lo despiertan, otro E le gana el lock, se lleva el permiso, y `p` rechequea y vuelve a dormir. **Inanición**. Arreglo de p. 64: el que hace `signal` **no incrementa `sv` si hay alguien esperando** (`empty(noCero)`), le pasa el permiso "lógicamente" al despertado. El despertado no decrementa, ya es suyo. Como el permiso nunca queda en `sv`, nadie lo puede robar, y ahí el `if` vuelve a ser correcto incluso en Mesa. (Fuera de las slides: si hubiera spurious wakeups ese `if` se rompería; en Java habría que contar "permisos entregados" y esperar con `while` sobre eso.)

**P:** ¿Por qué Mesa, si es más difícil de programar, es la que usan todos?
**R:** (p. 61) Semántica más simple: no requiere el traspaso atómico del lock entre procesos. Y es compatible con políticas de scheduling (por ejemplo, prioridades). El apunte agrega que IRR "es carísimo" (colas distintas para E, S y W y un mutex perfectamente justo) y que Mesa sale *sola* al construir un monitor con semáforos comunes: en MonitorCasero, `avisar()` hace `release` del semáforo privado pero el mutex sigue en manos de quien avisó.

**P:** ¿Y por qué el `signal` "como última instrucción"? ¿Qué pasa si no está al final?
**R:** La primera versión de la teórica (pp. 23–27) asume que `signal` es lo último que hace el proceso: sale y le pasa el lock al despertado. Con la implementación ingenua de `signalC` (p. 30: pasa a `q` a `ready` y nada más), si el señalizador sigue ejecutando, quedan **dos procesos adentro**: se viola la exclusión mutua. Por eso hace falta una disciplina (p. 47). Si `signal` es la última instrucción, Hoare y Mesa se comportan casi igual del lado del señalizador (no le queda nada por hacer), pero en Mesa **igual** puede colarse un E antes que el despertado, así que el `while` sigue haciendo falta. Detalle de p. 44: en `leer` del buffer de 1 el `signal(hayEspacio)` va antes del `return res`; no hay problema porque `res` es local y no se tocan variables compartidas.

**P:** ¿Qué pasa con `signalAll` en Hoare?
**R:** (Fuera de las slides: el monitor original de Hoare no tiene broadcast; `signalAll` es típico de Mesa.) Si lo definís en Hoare, los despertados corren uno por uno antes que cualquier E (el apunte, sección 6, lo usa así en la barrera: "nadie nuevo entra hasta que termine toda la cadena de despertados"). Pero solo el **primero** tiene garantizado que la condición vale justo al `signal`: el primero que corre puede cambiar el estado y dejar al segundo sin lo que esperaba. Entonces, salvo que todos esperen algo que ninguno de ellos invalida (como el cambio de fase de la barrera), con `signalAll` necesitás `while` incluso en Hoare. En Mesa, `signalAll` mueve a todos a la cola de entrada y compiten con los E; cada uno rechequea su `while`.

**P:** Buffer de capacidad N. ¿Puedo optimizar y hacer `if (cant == 1) signal(conDato)`, señalizando solo en la transición de vacío a no vacío?
**R:** En Mesa **no**: lost wake-up (pp. 69–70). Escenario: buffer vacío, consumidores `C1` y `C2` dormidos en `conDato`.
1. `P1` escribe: `cant = 1` → `signal(conDato)` → `C1` a la cola de entrada.
2. `P2` gana el lock antes que `C1`: `cant = 2`, como `cant != 1` **no señaliza**.
3. `C1` corre: consume, `cant = 1`.
4. `C2` sigue dormido con un elemento en el buffer. Si no hay más productores, para siempre.
Regla de la slide: en Mesa, **señalizá siempre que cambia el estado**, no en una transición puntual. (En Hoare, en el paso 1 `C1` consume inmediatamente y `cant` vuelve a 0, así que la próxima escritura vuelve a ser la transición 0→1 y señaliza; razonamiento fuera de las slides.)

**P:** Lectores/escritores con una sola condición: ¿por qué `signalAll` y no `signal`?
**R:** (pp. 73–75) En la cola única `cond` esperan lectores (esperan `!writer`) y escritores (esperan `!writer && readers == 0`). Un `signal` despierta al primero sin saber qué espera: "una notificación para un escritor podría despertar a un lector (o viceversa)". Además, cuando termina un escritor, **todos** los lectores en espera podrían entrar juntos; con `signal` entra uno solo y el resto queda dormido aunque podría leer. Con `signalAll` todos rechequean su `while` y pasa el que corresponde. Versión con dos condiciones (pp. 76–77): `readOk`/`writeOk`. El lector que entra hace `signal(readOk)` **en cascada** (cada lector despierta al siguiente), y `endWrite` elige a quién despertar. Con `empty(readOk)` se implementa prioridad a lectores (p. 78): si hay lectores esperando, se despierta a ellos; si no, `signal(writeOk)`.

**P:** ¿Y en Java cómo es?
**R:** Opción 1 (pp. 80–81): métodos `synchronized` + `wait()/notify()/notifyAll()`. Hay **una sola condición anónima por objeto**, y `notify` despierta a uno cualquiera. Es Mesa, y además hay spurious wakeups, así que va `while`. `wait` fuera de `synchronized` da `IllegalMonitorStateException` (necesita el lock tomado para soltarlo). `synchronized` es **reentrante** (MonitorCasero no). Opción 2 (pp. 82–83): `ReentrantLock` + `lock.newCondition()` (varias condiciones con nombre) + `await/signal/signalAll`, con `unlock()` **en un `finally`**. Con una sola cola, `notify` puede gastarse en el que no era: "despertar perdido por multiplexado" (apunte, CoDep: la secretaria esperaba `hayLlegada`, el `notify` despertó a un estudiante que esperaba su ticket, que volvió a dormir, y la secretaria siguió dormida). Con una sola cola, o `notifyAll` siempre, o varias `Condition`.

**P:** ¿Cuándo alcanza `notify`/`signal` y cuándo hace falta `signalAll`?
**R:** `signal` alcanza si **todos los que esperan en esa cola son intercambiables** (cualquiera puede aprovechar el cambio) y el cambio habilita a uno solo: workers del thread pool, `tomar()` de un recurso (Guía 3 ej. 10a). Hace falta `signalAll` si en la misma cola esperan cosas distintas (RW con una condición, CoDep con `synchronized`), si el cambio habilita a varios (barrera, promesa resuelta) o si cada uno espera una condición propia (tickets: `while (llamando != miTicket)`).

**P:** ¿Semáforos y monitores son equivalentes en poder expresivo?
**R:** Sí, cada uno se implementa con el otro. Semáforo con monitor: pp. 32–39 (y el diagrama de estados de pp. 36–39 muestra que la operación del monitor es **un solo paso atómico**, por eso el diagrama queda compacto y no existe el estado `(p2: Sem.signal, q2: Sem.signal)`). Monitor con semáforos: MonitorCasero (mutex + cola de semáforos privados, uno por thread). La clave de "privados" es que, si fuera un único semáforo contador compartido, el `release` de `avisar()` lo podría tomar cualquiera, incluso un recién llegado. Lo que da el monitor no es poder, es **disciplina** (como `if/while` frente a `goto`). Implementar **Hoare** con semáforos requiere además un semáforo `urgente` donde el señalizador se duerme y un contador de urgentes que se revisa al salir (fuera de las slides; es la construcción del paper de Hoare).

**P:** ¿Hay algo que con monitor sea fácil y con semáforos no?
**R:** Las condiciones compuestas atómicas. Mostrador/fumadores del apunte (sección 10): con un semáforo por elemento, el "Fotocopiadora" puede hacer `soborno.acquire()` y llevarse un permiso que no le sirve, dejando al "Cartuchera" bloqueado para siempre. Un semáforo solo prueba su propio contador; no puede preguntar atómicamente "¿están estos dos a la vez?". En un monitor es `while (!(presente[a] && presente[b])) wait(hayAlgo)`. Invariante: siempre hay 0 o 2 elementos presentes. Lo mismo pasa con los filósofos (pp. 71–72): `takeForks(i)` espera `forks[i] == 2` y toma los dos tenedores juntos, así que no hay deadlock por "tengo uno y espero el otro".

### Variaciones de problemas de la cursada
- **Barrera reutilizable** (Guía 3 ej. 3, apunte 5.2): `miFase = fase; count++; if (count == n) { count = 0; fase++; signalAll } else while (fase == miFase) wait`. La `fase` reemplaza al segundo molinete de la versión con semáforos. *Variación:* "¿y con Hoare?" → el apunte muestra que con IRR alcanza `if` y hasta se podría prescindir de `fase`, porque ningún thread nuevo entra hasta que corre toda la cadena de despertados. *Variación:* esperar sobre `count < n` en vez de la fase → con Mesa los despertados ven el contador reseteado y se vuelven a dormir (Guía 3 ej. 3b).
- **Recursos: tomar k** (Guía 3 ej. 10, ≈ mesas del simulacro): (a) `while (cola.isEmpty()) wait; notify` alcanza (waiters intercambiables). (b) `tomar(n)`: `while (size < n) wait` + `notifyAll` al liberar (cada uno pide distinto). (c) "no perjudicar a los que piden muchos" = inanición en Mesa → **ticket FIFO**: `while (miTicket != turno || size < n) wait`. Se pierde concurrencia (los chicos esperan detrás del grande). Alternativa: una `Condition` por pedido.
- **CoDep / peluquería** (apunte 9, Guía 3 ej. 5): cliente/servidor con tres condiciones (`hayLlegada`, `terminoVoto`, `puedeEntrar`) + tickets para respetar el orden. *Variación:* pasarlo a `synchronized` → una sola cola, hay que usar `notifyAll` en todos lados (si no, despertar perdido por multiplexado). *Variación:* sacar los tickets → en Mesa no hay orden de llegada garantizado.
- **Guía 3 ej. 1** (antes → importante → después): con Hoare falla si el `signal` llega antes que el `wait` (no tiene memoria). Con Mesa es peor: aun con `importante` esperando, T1 sigue de largo a `despues` y el orden sale `antes → despues → importante`. Arreglo: un booleano para que el aviso no se pierda (`while (!listo) wait`) **y** otra condición para que T1 espere a que termine `importante`.

### Trampas / confusiones típicas
- "El monitor resuelve la exclusión mutua" sin aclarar que **por debajo hay un lock** (que tiene que resolverla alguien) y que la **inanición depende de la fairness** del lock.
- Creer que `wait` de condición se parece al de semáforo: **siempre** bloquea, y `signal` sin nadie esperando **se pierde**.
- Usar `if` en Mesa/Java. Hay dos causas independientes para usar `while`: la condición cambió entre el `signal` y la reanudación (Mesa), y los spurious wakeups (SO). IRR elimina solo la primera.
- Pensar que el `while` da fairness: da **safety**, no evita que un recién llegado le robe el recurso al despertado. Para eso: pasar el testigo (`empty`) o tickets.
- Pensar que con Hoare no hacen falta más cuidados: el `signal` sigue sin memoria (Guía 3 ej. 1), y con `signalAll` solo el primero despertado tiene garantía.
- En Hoare, el señalizador **no** vuelve a la cola de entrada: va a la de urgentes, con prioridad sobre E. En Mesa el que vuelve a la cola de entrada es el **despertado**.
- Señalizar solo en transiciones puntuales (`if (cant == 1) signal`) → lost wake-up en Mesa.
- `notify` con varias condiciones lógicas en una cola física (`synchronized`) → despertar perdido por multiplexado.
- Ejecutar trabajo largo adentro del monitor (por ejemplo `tarea.run()` del thread pool) serializa todo: la tarea se saca adentro y se corre **afuera** del lock.
- Olvidarse del `unlock()` en `finally` con `ReentrantLock` (`synchronized` lo libera solo aunque haya excepción).
- Confundir "un monitor" con "todo atómico": dos monitores distintos se entrelazan libremente. Llamar de un monitor a otro puede dar deadlock por esperas cruzadas, y un `wait` adentro de la llamada anidada solo suelta el lock del monitor interno (fuera de las slides).

### Conexiones con otros temas
- **Semáforos (tema 2):** se implementan mutuamente (semáforo con monitor pp. 32–39; MonitorCasero con semáforos). El molinete y el interruptor de luz de RW/Saldungaray se vuelven condiciones booleanas legibles. El "semáforo fuerte vs débil" (barging) es el mismo problema de fairness que el de E vs W en Mesa.
- **Estructuras concurrentes (temas 4–5):** listas con lock grueso son "un monitor" (`synchronized add/remove`). La cola síncrona del tema 5 se implementa con `Lock` + una `Condition` y `signalAll`, y la slide nombra el costo de tener una sola condición (despierta a productores y consumidores) y el de tener varias (bloquear toda la estructura).
- **STM / mensajes / actores:** `retry` de STM cumple el rol de `wait` sin `signal` explícito (se re-ejecuta cuando cambia algo leído; fuera de las slides de este tema). En la tabla comparativa de la teórica 08-actores, monitores y condiciones son la sincronización del modelo de **memoria compartida**; un actor que procesa un mensaje por vez sobre estado aislado se parece a un monitor "con una cola de entrada de mensajes".


---

## 4. Estructuras concurrentes: listas, colas y pilas (con y sin locks)
> Teórica: `teoricas/primer-parcial/04-Listas.pdf` · slides clave: pp. 2–29 (safety/liveness: consistencia secuencial, linealizabilidad, puntos de linealización, progreso), 30–40 (lista gruesa), 41–72 (fina / hand-over-hand), 73–87 (optimista), 88–104 (lazy), 105–131 (lock-free con `AtomicMarkableReference`)
> Teórica: `teoricas/primer-parcial/05-colas.pdf` · slides clave: pp. 2–6 (pools: acotado/no acotado, parcial/total/síncrono), 7–30 (cola acotada con dos locks), 31–34 (no acotada total), 35–52 (cola lock-free / Michael-Scott con *helping*), 53–69 (reciclaje de nodos, ABA, `AtomicStampedReference`), 70–81 (cola síncrona, estructuras duales), 82–95 (pila lock-free + backoff), 96–118 (eliminación, `LockFreeExchanger`, `EliminationBackoffStack`)

### La idea, como la dirías en voz alta
Un objeto secuencial se especifica con pre y postcondiciones: importa el estado *entre* llamadas, nunca el de adentro. En concurrencia eso se rompe porque las llamadas duran un intervalo y se superponen, así que una llamada puede ver efectos a medio hacer de otra. Por eso hay que decir dos cosas de un objeto concurrente: **qué resultados son correctos** (safety: linealizabilidad, que pide que cada operación parezca ocurrir de golpe en un instante dentro de su intervalo) y **qué garantía de avance da** (liveness: deadlock-free / starvation-free si usa locks, lock-free / wait-free si no). La teórica arma un mismo conjunto (lista ordenada con centinelas) cinco veces, cada vez con menos locks: gruesa, fina, optimista, lazy y lock-free. Cada versión arregla un costo de la anterior y aparece un problema nuevo que hay que resolver con otra idea (validar, marcar, juntar marca y puntero en una sola unidad atómica). Con colas y pilas pasa lo mismo: dos locks separados para las dos puntas, después CAS con *helping* (Michael-Scott), y al final los problemas de memoria (ABA) y de contención (backoff, eliminación).

### Conceptos que tenés que poder definir con tus palabras
- **Consistencia secuencial** — existe un orden secuencial de todas las llamadas que respeta el *program order* de cada thread y la especificación secuencial. No mira el tiempo real entre threads distintos. **No es composicional** (ejemplo de las dos colas `p` y `q`, slide 23).
- **Linealizabilidad** — cada llamada parece tener efecto instantáneo en algún punto entre su invocación y su respuesta. Equivale a: existe un orden secuencial válido que **respeta el orden de tiempo real** (si A terminó antes de que empezara B, A va antes). Es más fuerte que SC (toda historia linealizable es SC, no al revés) y **es composicional**: por eso es la que se pide a estructuras de datos.
- **Punto de linealización (PL)** — el instante en que la operación "tiene efecto". Con locks: cualquier momento dentro de la sección crítica (típicamente la escritura que modifica). Sin locks: típicamente un CAS exitoso, o la lectura que decide el resultado. **Puede depender del caso** (exitosa / inexitosa) y **puede no ser un paso propio** (el `contains` lazy que falla, slides 96–103).
- **Función de abstracción** — qué conjunto abstracto representa el estado concreto. "Un elemento está si está en un nodo alcanzable desde head (no centinela)"; en lazy y lock-free se agrega "**y no está marcado**". Es lo que usás para justificar los PL: el PL de una modificación es el paso donde cambia el valor abstracto.
- **Consistencia en reposo (quiescent)** — sólo la nombra la slide 3 como "consistencia débil". (Fuera de las slides: las operaciones separadas por un período sin llamadas pendientes tienen que verse en ese orden; las que se solapan pueden reordenarse libremente.)
- **Deadlock-free** — *alguna* llamada termina (progreso global mínimo), asumiendo scheduler fair y que los procesos con llamadas pendientes siguen ejecutando. Bloqueante.
- **Starvation-free** — *toda* llamada termina, mismas hipótesis. Bloqueante. Con locks, lo mejor que podés pedir, y sólo si los locks son fair.
- **Lock-free** — siempre *alguna* llamada pendiente termina en finitos pasos, **aunque otros procesos se demoren o se mueran**. No bloqueante. Admite inanición individual.
- **Wait-free** — *toda* llamada termina en finitos pasos, independientemente de los demás. No bloqueante. Wait-free ⇒ lock-free.
- **Bloqueante vs no bloqueante** — bloqueante: la demora de un proceso (p.ej. el que tiene el lock y se duerme) puede impedir que los demás progresen. No bloqueante: no puede.
- **CAS (`compareAndSet(esperado, nuevo)`)** — "si vale `esperado`, poné `nuevo`", todo atómico; devuelve si lo logró. Base de todo lo lock-free: "mi CAS falla sólo si el de otro tuvo éxito" es el argumento de lock-freedom.
- **`AtomicMarkableReference`** — referencia + un bit que se leen y se CASean **juntos**. En la lista lock-free hace que no se pueda modificar el `next` de un nodo ya marcado.
- **Problema ABA** — un CAS compara valores, no historia: si la referencia pasó de A a B y volvió a A (nodo reciclado), el CAS "cree" que nada cambió. Se arregla con `AtomicStampedReference` (sello/versión que crece en cada cambio). En Java con GC no aparece porque un nodo no se recicla mientras alguien lo referencia.
- **Helping** — un thread que encuentra una operación ajena a medio terminar (tail atrasado en Michael-Scott) la termina él, en vez de esperar. Es lo que convierte "esperar al lento" en lock-free.
- **Métodos totales / parciales / síncronos** — total: si no puede, falla (excepción); parcial: espera la condición (cola llena/vacía); síncrono: espera a que otra llamada se solape con la suya (rendezvous).
- **Backoff / eliminación** — backoff: tras un CAS fallido esperar un tiempo que crece exponencialmente (baja contención). Eliminación: un `push` y un `pop` concurrentes se cancelan intercambiando el valor sin tocar la pila.

### Pseudocódigo que te pueden pedir

**1. Lista lazy (la que más preguntan: validación local + `contains` wait-free)**
```java
// Node: key, item, next, lock(), unlock(), boolean marked = false
// Abstracción: x ∈ S  sii  hay nodo alcanzable desde head con key x y !marked

boolean validate(Node pred, Node curr) {
    return !pred.marked && !curr.marked && pred.next == curr;   // sin recorrer de nuevo
}

boolean remove(T item) {
    int key = item.hashCode();
    while (true) {
        Node pred = head, curr = head.next;
        while (curr.key < key) { pred = curr; curr = curr.next; }   // recorrido SIN locks
        pred.lock(); curr.lock();                                  // siempre en orden de lista
        try {
            if (validate(pred, curr)) {
                if (curr.key == key) {
                    curr.marked = true;        // PL remove exitoso: remoción LÓGICA
                    pred.next = curr.next;     // remoción física (limpieza)
                    return true;
                }
                return false;                  // PL inexitoso: locks tomados + validación ok
            }
        } finally { curr.unlock(); pred.unlock(); }
        // validación falló: alguien tocó la ventana -> reintento desde head
    }
}

boolean contains(T item) {                     // wait-free: sin locks, sin reintentos
    int key = item.hashCode();
    Node curr = head;
    while (curr.key < key) curr = curr.next;
    return curr.key == key && !curr.marked;
}
```
La optimista es igual pero `validate` recorre desde `head` para ver que `pred` sigue siendo alcanzable y que `pred.next == curr` (y su `contains` también toma locks y valida). La lock-free reemplaza locks por CAS sobre `AtomicMarkableReference`: remove = `curr.next.compareAndSet(succ, succ, false, true)` (PL: marcar) + un intento de `pred.next.compareAndSet(curr, succ, false, false)` que si falla no importa, porque `find()` limpia los marcados en el camino.

**2. Cola lock-free (Michael-Scott), con sentinela y helping**
```java
// head y tail: AtomicReference<Node>; arranca con un nodo sentinela: head = tail = sentinela
void enq(T value) {
    Node node = new Node(value);
    while (true) {
        Node last = tail.get();
        Node next = last.next.get();
        if (last == tail.get()) {                       // snapshot consistente
            if (next == null) {
                if (last.next.CAS(next, node)) {        // PL enq: enganchar al último
                    tail.CAS(last, node);               // si falla, alguien ya me ayudó
                    return;
                }
            } else {
                tail.CAS(last, next);                   // tail atrasado: lo ayudo y reintento
            }
        }
    }
}

T deq() throws EmptyException {
    while (true) {
        Node first = head.get(), last = tail.get();
        Node next = first.next.get();
        if (first == head.get()) {
            if (first == last) {
                if (next == null) throw new EmptyException();   // PL vacía: leer next del sentinela
                tail.CAS(last, next);                           // hay un enq a medias: ayudo
            } else {
                T value = next.value;                           // leo ANTES del CAS
                if (head.CAS(first, next)) return value;        // PL deq: next pasa a ser sentinela
            }
        }
    }
}
```

**3. Pila lock-free (con el escenario ABA en la cabeza)**
```java
Node tryPop() throws EmptyException {
    Node oldTop = top.get();                        // (1) T1 lee top = A, newTop = B ... se duerme
    if (oldTop == null) throw new EmptyException(); // PL pila vacía
    Node newTop = oldTop.next;
    if (top.compareAndSet(oldTop, newTop))          // (3) T1 despierta: top vuelve a ser A -> CAS OK
        return oldTop;                              //     ¡pero B ya no está en la pila!
    return null;                                    // falló: pop() hace backoff.backoff() y reintenta
}
// (2) mientras tanto T2: pop A, pop B, push(A reciclado)  =>  ABA
// Arreglo: top es AtomicStampedReference; CAS(oldTop, newTop, stamp, stamp+1)
```

### Cadena de repreguntas

**P:** ¿Qué significa que una estructura concurrente sea correcta?
**R:** Que sus ejecuciones concurrentes "se parezcan" a ejecuciones secuenciales de la especificación. La condición que usamos es linealizabilidad: cada llamada tiene un punto de linealización dentro de su intervalo [invocación, respuesta] donde parece ocurrir atómicamente, y si ordeno todas las llamadas por su PL obtengo una ejecución secuencial válida. La diferencia con consistencia secuencial es que respeta el tiempo real, no sólo el orden de programa de cada thread.

**P:** Dame una historia que sea secuencialmente consistente pero no linealizable.
**R:** A hace `enq(x)` y termina; después B hace `enq(y)` y termina; después A hace `deq()` y obtiene `y`. Es SC: ordeno `B.enq(y), A.enq(x), A.deq()→y`, que respeta el orden de programa de A (enq antes que deq) y de B, y es una cola válida. No es linealizable: `enq(x)` terminó antes de que empezara `enq(y)`, así que en cualquier orden por PL `x` va antes, y el `deq` debería dar `x`. SC lo permite porque `enq(x)` y `enq(y)` son de threads distintos y no tienen relación de program order.

**P:** ¿Y por qué me importa que sea composicional?
**R:** Porque quiero armar sistemas con objetos que se verificaron por separado. SC no compone: con dos colas `p` y `q`, A hace `p.enq(x); q.enq(x); p.deq()→y` y B hace `q.enq(y); p.enq(y); q.deq()→x`. Cada cola por separado es SC, pero juntas te obligan a `p.enq(y)<p.enq(x)` y `q.enq(x)<q.enq(y)`, que con los program orders da un ciclo. Linealizabilidad sí compone, porque los PL son instantes del tiempo real global: si cada objeto tiene sus PL, el orden global por instante sirve para todo el sistema.

**P:** En la lista lazy, ¿dónde se linealiza un `remove` exitoso? ¿Por qué no en `pred.next = curr.next`?
**R:** Al hacer `curr.marked = true`. La función de abstracción dice "alcanzable **y no marcado**": desde que se marca, el elemento ya no está en el conjunto (un `contains` concurrente devuelve `false`) aunque el nodo siga enganchado. Desenganchar después no cambia el valor abstracto, es limpieza. Si linealizaras en el desenganche, un `contains` entre marcar y desenganchar devolvería `false` antes de tu PL, mientras el elemento todavía "estaba". Eso es inconsistente.

**P:** ¿Y el `contains` lazy que devuelve `false` porque encontró el nodo marcado? ¿PL en la lectura de la marca?
**R:** No siempre. Mientras A estaba parado en el nodo viejo `a` (marcado, quizás ya desenganchado), otro thread pudo hacer `add(a)` y enganchar un nodo nuevo con clave `a` en la parte alcanzable. Cuando A lee la marca, `a` **sí** está en el conjunto, y linealizar ahí sería decir "no está" cuando está. El PL se pone **justo antes** del `add(a)` concurrente (o en la lectura de la marca si no hubo tal add). Está dentro del intervalo de A y en ese instante `a` no pertenecía. Moraleja de la slide 103: el PL lo determina el orden global de eventos y puede no ser un paso del propio proceso.

**P:** Hablame de progreso. ¿Qué garantiza cada versión de la lista?
**R:** Gruesa: deadlock-free; starvation-free si el lock es fair. Fina: deadlock-free porque todos toman locks en el mismo orden total (de head siguiendo `next`), y starvation-free si los locks son fair (el que espera en head eventualmente entra, y los locks de adelante se liberan). Optimista: deadlock-free (locks en orden creciente) pero **no** starvation-free aunque los locks sean fair: la validación puede fallar siempre. Lazy: `add`/`remove` igual que la optimista; `contains` wait-free. Lock-free: `add`/`remove` lock-free; `contains` wait-free (sin CAS ni reintentos, termina en a lo sumo la longitud física de la lista).

**P:** Mostrame la inanición de la optimista con locks fair.
**R:** Lista `head → a → c → tail`, A quiere `remove(c)`. A recorre y queda con `pred=a, curr=c`. B hace `add(b)`, que queda entre `a` y `c`. A toma los locks de `a` y `c` y valida: `a.next == b ≠ c`, falla y reintenta. B hace `remove(b)` y la lista vuelve a `a → c`. A recorre de nuevo, B vuelve a `add(b)`, y así para siempre. A siempre consigue los locks (son fair), lo que falla es la validación. Es la guía 4 ej 4a. Los locks fair te garantizan entrar a la sección crítica, no que lo que hacés adentro tenga éxito.

**P:** Bien. Ahora: ¿lock-free implica deadlock-free? ¿Wait-free implica starvation-free? ¿Cuál es la diferencia de fondo?
**R:** Sí a las dos, en cuanto a lo que garantizan: lock-free asegura que alguien progresa (como deadlock-free) y wait-free que todos progresan (como starvation-free). La diferencia de fondo es la hipótesis. Las bloqueantes dependen de que el scheduler sea fair y de que **el que tiene el lock siga corriendo**: si se duerme o muere con el lock, todos se trancan. Las no bloqueantes valen **aunque otros se demoren arbitrariamente o mueran**: nadie puede impedir el progreso de los demás. (Fuera de las slides: la clasificación clásica de Herlihy es una tabla 2×2, dependiente / independiente del scheduler × progreso de alguno / de todos.)

**P:** Si no uso ningún `Lock`, sólo `AtomicBoolean` y CAS, ¿ya es lock-free?
**R:** No. Lock-free es una propiedad de progreso, no de qué primitivas uso. Un spin-lock hecho con `while(!flag.compareAndSet(false,true));` es un lock: si el que lo ganó se duerme adentro, nadie avanza. Es bloqueante. Lo que hace lock-free a la lista o a la cola es el argumento "si mi CAS falló, es porque el CAS de otro tuvo éxito, así que hubo progreso", y que nunca hay que esperar a que otro termine (si encuentro algo a medias, lo termino yo: helping).

**P:** Volvamos a la lista fina. ¿Por qué hace falta tomar el lock de `curr` además del de `pred` para borrar?
**R:** Por el escenario de las slides 50–56. Con `a → b → c → d`, T1 borra `b` bloqueando sólo `a`, y T2 borra `c` bloqueando sólo `b`. T1 hace `a.next = c` y T2 hace `b.next = d`. Pero `b` ya no está en la lista, y `c` queda alcanzable desde `a`: el borrado de T2 se pierde. Si para borrar `curr` tenés que tener también su lock, entonces mientras vos tenés `curr` nadie puede usarlo como `pred` para borrar el sucesor. Y el recorrido tiene que ser hand-over-hand (tomo el siguiente antes de soltar el anterior) para que nunca haya un instante sin lock donde la ventana cambie.

**P:** ¿Y si un método toma los locks en el orden inverso (`curr` antes que `pred`)?
**R:** Deadlock. T1 (`add(b)` en ventana `a,c`) toma `c`. T2 (`remove(c)`, ventana `a,c`) toma `a`. T1 espera `a` y T2 espera `c`: espera circular. El argumento de ausencia de deadlock era "todos toman en orden de lista". Basta con que un método lo rompa (guía 4 ej 4b).

**P:** En la optimista, ¿no alcanzaría con validar `pred.next == curr`? ¿Para qué recorrer desde head?
**R:** No alcanza. Un nodo desenganchado **no cambia su `next`** (eso es justamente lo que hace seguro recorrer sin locks). Entonces `pred` puede haber sido borrado por otro y seguir teniendo `pred.next == curr`. Si inserto `b` entre ese `pred` fantasma y `curr`, el `add` devuelve `true` pero `b` no es alcanzable: se perdió. Por eso hay que verificar que `pred` sea alcanzable desde head. La lazy evita el segundo recorrido con el invariante "todo nodo no marcado es alcanzable" (se marca antes de desenganchar, con los locks tomados), así que `!pred.marked` reemplaza el recorrido.

**P:** En la lock-free, ¿por qué no basta con hacer CAS sobre `next` y listo? ¿Y por qué no marca y `next` como campos separados?
**R:** CAS sólo sobre `next` reproduce el bug de la fina ("Déjà-vu", slide 114): A hace CAS de `a.next` de `b` a `c` y B hace CAS de `b.next` de `c` a `d`. Los dos CAS tienen éxito porque tocan campos distintos, y se pierde el borrado de `c`. Con un campo `marked` aparte, entre leer la marca y hacer el CAS sobre `next` otro puede marcar el nodo, y vuelve el problema. Por eso `AtomicMarkableReference`: marca y `next` son **una unidad**, y el CAS de B sobre `b.next` con `expectedMark=false` **falla** si `b` ya fue marcado. El remove se hace en dos pasos (marcar = PL; desenganchar = limpieza, que si falla la hace `find()` de otro).

**P:** Pasemos a colas. En la cola acotada con `enqLock` y `deqLock`, ¿por qué el que desencola tiene que tomar `enqLock` para hacer `signalAll` a los productores?
**R:** Para evitar el lost wakeup. El productor ve la cola llena en dos pasos: lee `size == capacity` y después hace `await` en `notFullCondition`, todo con `enqLock` tomado. Si el consumidor pudiera señalar sin `enqLock`, el signal podría caer entre esos dos pasos: nadie está esperando todavía, el aviso se pierde y el productor se duerme con lugar libre. Como el consumidor necesita `enqLock`, que el productor sólo suelta al entrar al `await`, el signal llega después. Además sólo despierta en las transiciones "estaba llena" / "estaba vacía", y el `await` va en un `while` (semántica Mesa: al despertar hay que re-chequear).

**P:** ¿Dónde se linealiza `enq` en esa cola? ¿Es raro que `size` llegue a −1?
**R:** En `tail.next = e`, no en `tail = e`: desde que se engancha, un consumidor ya lo puede sacar, así que es parte de la cola. Por eso `size` puede ser −1 un instante: con la cola vacía, el productor engancha `e` y se suspende antes de `getAndIncrement`. Un consumidor ve `head.next != null`, desencola y decrementa a −1. Después el productor sube a 0. No rompe nada porque el consumidor decide "vacía" mirando `head.next`, no `size`. `size` sólo lo usa el productor para "llena", y ahí el error va hacia el lado seguro (cree que hay más de lo que hay).

**P:** Explicame la cola de Michael-Scott. ¿Para qué el sentinela y qué es eso de ayudar?
**R:** El sentinela hace que head y tail nunca sean null y que `enq` (toca `tail` y `last.next`) y `deq` (toca `head`) operen en puntas distintas. El valor está en `head.next`, y al desencolar ese nodo pasa a ser el nuevo sentinela. El `enq` son **dos** CAS: enganchar (`last.next.CAS(null,node)`, el PL) y avanzar `tail`. Entre uno y otro, `tail` queda atrasado. Si el productor se duerme ahí, con locks todos lo esperarían. Acá cualquiera que vea `tail.next != null` hace `tail.CAS(last, next)` por él. Por eso el segundo CAS del productor puede fallar sin problema ("alguien ya me ayudó").

**P:** ¿Por qué `deq` ayuda a avanzar `tail` cuando `first == last` pero `next != null`, en vez de desencolar directamente?
**R:** Porque si avanza `head` sobre el nodo recién enganchado sin mover `tail`, `head` queda **adelante** de `tail`: `tail` apunta a un nodo que ya salió de la cola (con reciclado, a memoria liberada), y el próximo `enq` engancharía ahí y se perdería. Entonces primero arregla `tail` (helping) y reintenta; en la vuelta siguiente `first != last` y hace su `head.CAS(first, next)`, que es su PL. El `deq` vacío se linealiza al leer `next == null` del sentinela.

**P:** ¿Por qué la cola M-S es lock-free y no wait-free?
**R:** Lock-free: un `enq` falla su CAS sobre `last.next` sólo si otro `enq` enganchó con éxito; un `deq` falla `head.CAS` sólo si otro `deq` avanzó head. Y si todos están "trabados" con tail atrasado, todos intentan avanzarlo y al menos uno lo logra. Siempre alguien completa. No es wait-free porque un thread particular puede perder la carrera del CAS infinitas veces mientras otros encolan.

**P:** ¿Dónde aparece el problema ABA en la cola y por qué no lo viste en la lista lock-free en Java?
**R:** Aparece cuando se reciclan nodos a mano (C/C++ sin GC, o un `freeList` por thread por eficiencia). T1 en `deq` lee `first = a`, `next = b` y se duerme. T2 desencola `a` y `b` (van al pool), encola reusando el nodo `a`, y otro desencola `c`. T1 despierta: `head` vuelve a ser `a`, su `head.CAS(a, b)` tiene éxito y `head` apunta a `b`, que está en el pool. Con GC no pasa: mientras T1 tiene una referencia a `a`, ese nodo no se recicla, así que no puede "volver" la misma dirección con otro significado. Arreglo: `AtomicStampedReference`, sello que se incrementa en cada CAS; aunque la referencia vuelva a ser `a`, el sello difiere y el CAS falla.

**P:** En la pila lock-free todos pegan en `top`. ¿Qué hacés con la contención y sigue siendo linealizable?
**R:** Primer paso: backoff exponencial tras un CAS fallido (espera entre `MIN_DELAY` y un máximo que se duplica hasta `MAX_DELAY`). Baja los choques, pero no saca la secuencialidad. Segundo: eliminación. Un `push` y un `pop` concurrentes se cancelan intercambiando el valor por un `LockFreeExchanger` en una posición al azar del `EliminationArray`, sin tocar la pila (el pop manda `null`; el push ve `null` y sabe que lo tomó un pop). Es linealizable: el par eliminado se linealiza en el instante del intercambio, `push` inmediatamente seguido del `pop`. Eso deja la pila igual, así que es válido en cualquier estado de la pila central.

**P:** (Fuera de las slides, por si sale "jerarquía") ¿Podría hacer una cola wait-free sólo con read/write atómicos?
**R:** No, y es un resultado de Herlihy (no está en las slides): el número de consenso de los registros read/write es 1, y una cola de dos threads resuelve consenso entre 2. No se puede implementar de forma wait-free algo de número de consenso mayor con primitivas de número menor. CAS tiene número de consenso infinito (universal): con CAS se puede construir cualquier objeto wait-free. Conecta con la pregunta de final "¿exclusión mutua con read/write?": se puede (Peterson/Bakery), pero eso es bloqueante. Lo que no se puede con read/write es lo wait-free de objetos como colas.

### Variaciones de problemas de la cursada
- **Lista con claves hash repetidas (guía 4 ej 1).** Solución: ordenar por el par `(key, item)` y todo queda igual. Sin desempate, los nodos con igual clave forman un bloque y hay que recorrerlo entero comparando items. En la optimista/lazy se fija una posición canónica de inserción (fin del bloque) para que dos `add` del mismo item compitan por la misma ventana y la validación detecte el choque. Variación plausible: "¿qué PL cambia?" Ninguno de los exitosos. Los inexitosos y `contains` que no encuentran se linealizan recién al ver el primer nodo de clave mayor (hay que haber recorrido el bloque).
- **Optimista: inanición y locks invertidos (guía 4 ej 4).** (a) La traza add(b)/remove(b) repetida hace fallar siempre la validación de `remove(c)`. (b) Si `add` toma `curr` antes que `pred`, hay deadlock con un `remove` en la misma ventana. Variación: "¿y en la fina con orden invertido?" Lo mismo: cualquier método que rompa el orden total de lista habilita la espera circular. "¿Y si en vez de reintentar, tras k fallos el thread pasa a tomar un lock global?" Se gana starvation-freedom si el lock global es fair y los demás lo respetan, a costo de concurrencia (fuera de las slides).
- **Cola con dos pilas (guía 4 ej 6).** Con pilas `synchronized` pero `deq` haciendo varias operaciones sueltas, no es linealizable: `deq` saca `x` de `in`, se intercala un `enq(y)`, se transfiere en orden roto y el `deq` devuelve `y`. Arreglo: `lockIn` y `lockOut`, y la transferencia `in → out` se hace con **los dos** tomados (siempre `lockOut → lockIn`, así no hay ciclo). `enq` y `deq` corren en paralelo cuando `out` no está vacía. Variación: "¿lock-free?" Ya no es trivial, porque transferir es una operación multi-paso sobre dos objetos (sin un objeto inmutable + CAS no hay atomicidad).
- **ABA en la pila lock-free (guía 4 ej 9) y contador `inc/get/reset` (ej 10).** ABA: la traza pop A / pop B / push A-reciclado; arreglo con sello. Contador: `inc` con CAS loop es lock-free no wait-free; `get` (una lectura) y `reset` (un `set(0)`, no depende del valor viejo) son wait-free. Variación: "¿hay ABA en el contador?" Inofensivo: si el valor volvió a `v`, hacer `v+1` es correcto igual, porque la operación depende sólo del valor y no de una estructura enlazada.

### Trampas / confusiones típicas
- "Lock-free = no usa locks". No: es una garantía de progreso. Un spin-lock con CAS es bloqueante.
- "Locks fair ⇒ starvation-free". Sólo si además no hay reintentos que dependan de los demás. Optimista y lazy tienen locks fair y aun así inanición.
- Poner el PL del `remove` lazy/lock-free en el desenganche: es en el **marcado**.
- Poner el PL del `enq` (cola acotada o M-S) en `tail = e` / el CAS de `tail`: es en el **enganche** de `last.next`.
- Dar un solo PL por método: hay que separar exitoso / inexitoso (y `contains` encontró / no encontró).
- Creer que el PL tiene que ser una instrucción del propio thread (contraejemplo: `contains` lazy que falla).
- Confundir SC con linealizabilidad: SC ignora el tiempo real entre threads y no es composicional.
- Decir que el ABA es un problema de Java: con GC no aparece; es del reciclado manual de memoria.
- En la cola acotada, olvidar que `size` lo usa sólo el productor y que puede ser −1 transitoriamente sin romper nada.
- `contains` optimista sí toma locks (y valida); el wait-free es el de lazy y lock-free.
- Errata de las slides: la slide 104 se titula "Sincronización Optimista: Características" pero habla de la lazy; la 87 dice "los deadlocks se toman en orden creciente" (son los locks).

### Conexiones con otros temas
- **Monitores (sección de monitores):** la cola acotada es un productor/consumidor con dos locks y dos condiciones. `while` + `await` es semántica Mesa, y el lost wakeup se evita igual que en monitores (señalar con el lock tomado). La cola síncrona de la teórica es un monitor con una sola condición, con wake-ups espurios por mezclar productores y consumidores.
- **STM:** la sincronización optimista (recorrer sin lock, validar, reintentar) es la misma idea que una transacción STM. Hereda el mismo perfil de progreso: sin deadlock, pero con posible inanición de una transacción larga que siempre es invalidada por otras cortas.
- **Mensajes / Go:** la cola síncrona (capacidad 0, rendezvous) es un canal sin buffer; la cola acotada es un canal con buffer de tamaño `capacity`. El exchanger de la eliminación es un rendezvous simétrico. Sirve para "modelá una cola con canales": el canal ya trae la sincronización que acá se construye a mano.


---

## 5. Memoria transaccional (STM)
> Teórica: `teoricas/segundo-parcial/06-stm.pdf` · slides clave: pp. 2–8 (idea, ventajas, motivación con `transferir`, intuición del log), pp. 54–57 (por qué `IO` no alcanza: tipos `STM`/`TVar`/`atomically`), pp. 58–63 (contador, composicionalidad, cuentas), pp. 64–69 (`retry`, `check`, `orElse`), p. 70 (no hay IO adentro), pp. 71–80 (buffer, barbero, fumadores). Apunte de práctica `practicas/segundo-parcial/clase-05-apunte-stm.pdf`, §4 (cómo se ejecuta una transacción, conflictos, `retry`) y §6 (carrera con el deadlock, lista enlazada: progreso y composición).

### La idea, como la dirías en voz alta
Con locks, la correctitud depende de que el programador elija qué locks tomar y en qué orden, y eso no compone: si tengo `extraer` y `depositar` bien sincronizados, `transferir` hecho con esos dos o bien deja ver un estado intermedio (la plata no está en ninguna cuenta), o bien me obliga a tomar los dos locks desde afuera, y dos transferencias en sentido opuesto me dan deadlock. STM propone otra cosa: marco un bloque como atómico (`atomic { ... }`, en Haskell `atomically`) y el runtime garantiza que se ejecuta *como si* fuera de una sola vez (atomicidad) y sin ver ni ser visto a medias por otros (aislamiento). La implementación es **optimista**: la transacción corre sin bloquear a nadie, anota en un log local lo que lee (con el valor visto) y lo que quiere escribir; al final valida que lo leído no haya cambiado. Si valida, impacta todas sus escrituras juntas (ese es el punto de linealización); si no, tira el log y re-ejecuta desde el principio. Como una transacción puede correr varias veces, adentro no puede haber efectos irreversibles (IO): Haskell lo impone con tipos (`STM a` vs `IO a`). Para esperar una condición está `retry`: aborta y duerme al thread hasta que alguien commitee un cambio en alguna TVar que la transacción leyó.

### Conceptos que tenés que poder definir con tus palabras
- **Atomicidad** — los efectos de la transacción se hacen visibles todos juntos o ninguno; nadie ve un estado intermedio. Es lo que hace que `transferir` no muestre "plata en el aire".
- **Aislamiento (isolation)** — la ejecución del bloque no se ve afectada por otros threads: es como si corriera solo. Juntos, atomicidad + aislamiento ≈ la A y la I de ACID (slide p. 2).
- **Log / ejecución optimista** — cada transacción escribe en un borrador privado (read set con valores vistos, write set con valores nuevos). Si relee algo que escribió, ve su propio valor. Nada toca memoria hasta el commit.
- **Validación y commit** — al terminar, se chequea que todas las TVars leídas sigan con el valor visto. Sí → se impactan las escrituras de una vez. No → **conflicto**: se descarta el log y se re-ejecuta *inmediatamente*. En el modelo del apunte, un conflicto existe solo porque **otra transacción commiteó**.
- **`TVar a`** — variable transaccional. Solo se lee/escribe con `readTVar`/`writeTVar`, que devuelven `STM`, así que **solo** se pueden usar dentro de una transacción (a diferencia de `IORef`, que cualquiera puede tocar por afuera, slides pp. 54–55).
- **`STM a`** — una *receta* de transacción, que todavía no se ejecuta. Se puede combinar con otras recetas STM (`do`). **`atomically :: STM a -> IO a`** es el único puente a IO: la ejecuta atómicamente.
- **`retry :: STM a`** — aborta la transacción (descarta el log, como un conflicto) pero **no** reintenta enseguida: duerme al thread hasta que otra transacción modifique alguna TVar del read set. Reemplaza al `while (!cond) wait()` de monitores, sin `signal`.
- **`check :: Bool -> STM ()`** — `check b = if b then return () else retry`. La condición que le pasás es la que hace falta para *seguir*.
- **`orElse :: STM a -> STM a -> STM a`** — prueba la primera; si hace `retry`, descarta sus efectos y prueba la segunda; si las dos hacen `retry`, el thread duerme hasta que cambie algo leído por cualquiera de las dos. Sirve para alternativas y prioridades.
- **Composicionalidad** — si las operaciones devuelven `STM` (no `IO`), el que las usa decide qué va junto en un mismo `atomically`, sin conocer su implementación interna. Es *la* ventaja frente a locks.
- **Punto de linealización** — el commit exitoso. Por eso las operaciones de una estructura hecha con STM son linealizables.

### Pseudocódigo que te pueden pedir

**1) Transferir: locks vs STM (motivación de la teórica, pp. 4–8 y 62–63)**
```
// Con locks (Java, slide p. 5): transferir llama a métodos synchronized de dos objetos.
// T1: a.transferir(b, 10)  -> tiene lock de a, pide lock de b
// T2: b.transferir(a, 10)  -> tiene lock de b, pide lock de a     => DEADLOCK (espera circular)
```
```haskell
extraer :: TVar Double -> Double -> STM ()
extraer cta n = do
  saldo <- readTVar cta
  check (saldo >= n)          -- si no alcanza: retry, duermo hasta que cambie cta
  writeTVar cta (saldo - n)

depositar :: TVar Double -> Double -> STM ()
depositar cta n = do
  saldo <- readTVar cta
  writeTVar cta (saldo + n)

transferir :: TVar Double -> TVar Double -> Double -> STM ()
transferir de en n = do       -- composición: dos recetas STM en una
  extraer de n
  depositar en n

-- uso: atomically (transferir a b 4)   -- todo o nada; nadie ve el estado intermedio
-- alternativa: atomically (transferir a c 4 `orElse` transferir b c 4)
```
Las dos transferencias opuestas a la vez: ambas leen `a` y `b`, ambas escriben `a` y `b`. Commitea una; la otra, al validar, ve que `a` cambió → re-ejecuta con los valores nuevos. No hay espera circular porque nadie *retiene* nada mientras espera.

**2) Esperar con `retry` (buffer de la teórica, p. 72) y el deadlock "lógico" del apunte**
```haskell
get :: TVar [a] -> STM a
get b = do
  xs <- readTVar b
  case xs of
    []       -> retry          -- read set = {b}: duermo hasta que alguien escriba b
    (x:rest) -> do writeTVar b rest; return x

-- BUG (apunte §6.1, la carrera): avisar y esperar en la MISMA transacción
corredorMal ready start = atomically (do
  modifyTVar' ready (+1)       -- este incremento vive en el log...
  s <- readTVar start
  check s)                     -- ...y retry lo descarta: ready nunca sube
-- El juez espera ready == n, los corredores esperan start: todos dormidos para siempre.
-- GHC: "thread blocked indefinitely in an STM transaction".
-- Arreglo: dos atomically separados (primero avisar, después esperar).
```

**3) Filósofos: STM evita el deadlock solo si tomás los dos tenedores en UNA transacción (Guía 5, ej. 9)**
```haskell
type Tenedor = TVar Bool        -- True = libre

tomar :: Tenedor -> STM ()
tomar t = do libre <- readTVar t; check libre; writeTVar t False

-- BIEN: los dos juntos. Si falta uno, retry y no me quedo con ninguno.
filosofoOK izq der = forever $ do
  atomically (tomar izq >> tomar der)
  -- comer
  atomically (writeTVar izq True >> writeTVar der True)

-- MAL: un atomically por tenedor. Reaparece la espera circular:
filosofoMal izq der = forever $ do
  atomically (tomar izq)        -- commitea: el tenedor queda "mío"
  atomically (tomar der)        -- todos con su izq, todos en retry esperando der
  ...
-- => deadlock: cada uno duerme esperando una TVar que solo cambiaría si otro, también dormido, avanzara.
```

### Cadena de repreguntas

**P:** ¿Qué problema resuelve STM y por qué no alcanza con locks?
**R:** El de sincronizar sin que la correctitud dependa de elegir y ordenar locks a mano. Los locks no componen: con `extraer` y `depositar` sincronizados, `transferir` o deja ver un estado intermedio entre las dos llamadas, o te obliga a tomar los locks internos de las dos cuentas desde afuera, y con dos transferencias opuestas (a→b y b→a) cada uno tiene un lock y espera el otro: deadlock. Con STM declarás *qué* es atómico (`atomically (transferir a b n)`) y el runtime se encarga.

**P:** ¿Cómo lo implementa? ¿Toma un lock global?
**R:** No (al menos no en el modelo de la materia). Es optimista: ejecuta sin bloquear, registrando lecturas (con el valor visto) y escrituras en un log local; las escrituras no tocan memoria. Al final valida que lo leído siga igual: si sí, impacta todo de una vez (punto de linealización); si no, descarta y re-ejecuta inmediatamente. Ejemplo del apunte: A y B hacen `incrementar` sobre 0; los dos leen 0; A commitea 1; B valida, ve que ya no es 0, re-ejecuta, lee 1, escribe 2. No se pierde ningún incremento.

**P:** ¿Por qué no se puede hacer IO dentro de una transacción? ¿Es una convención o algo más?
**R:** Porque una transacción puede ejecutarse varias veces (cada conflicto la re-ejecuta, cada `retry` la aborta) y el log solo sabe deshacer escrituras a TVars, no un `print` ni un misil lanzado. Si imprimieras adentro, el mensaje saldría una vez por intento, incluso en intentos que después se descartan. Además rompería el aislamiento: mostrarías un estado que quizá nunca se confirma. En Haskell no es convención: `print :: IO ()` no tipa en un `do` de `STM`, y `atomically` es la única puerta de STM a IO, no al revés. La teórica muestra por qué `atomic :: IO a -> IO a` no serviría: nada impide tocar una `IORef` por fuera de la transacción (pp. 54–55). Patrón correcto: calcular adentro, `return` del resultado, imprimir afuera.

**P:** ¿STM puede tener deadlock?
**R:** Depende de qué llames deadlock. **Deadlock por locks (espera circular reteniendo recursos): no.** La transacción no retiene nada mientras corre ni mientras espera: un `retry` descarta el log y el thread duerme sin "tener" ninguna TVar. Por eso la slide dice "no introduce deadlocks" (p. 3) y el apunte "como no hay locks, no puede haber deadlock". **Pero sí puede haber un bloqueo permanente de todos (deadlock lógico/de condición)**: un conjunto de threads dormidos en `retry`, cada uno esperando un cambio que solo podría producir otro thread que también está dormido. Ejemplos concretos: (1) el de la carrera del apunte (avisar y esperar en la misma transacción: el aviso se descarta con el `retry`); (2) filósofos tomando cada tenedor en un `atomically` distinto (arriba): si implementás un lock *encima* de TVars y lo retenés entre transacciones, volvés a tener locks y vuelve la espera circular. STM elimina el deadlock que introduce el *mecanismo*, no el que introduce la *lógica* del programa.

**P:** ¿Y qué hace el runtime en ese caso?
**R:** Si GHC detecta que ningún thread vivo puede escribir las TVars por las que un thread está dormido, lo despierta con la excepción `thread blocked indefinitely in an STM transaction` (es lo que muestra el apunte con la carrera). (fuera de las slides) La detección la hace el garbage collector: si las TVars del read set no son alcanzables desde ningún otro thread vivo, nadie podrá despertarlo. No es una detección general de deadlock: si quedan referencias vivas pero lógicamente nadie las va a escribir, el thread duerme para siempre sin excepción.

**P:** ¿Puede haber un `retry` que nunca se despierte aunque haya otros threads escribiendo cosas?
**R:** Sí: `retry` solo despierta ante cambios en TVars **leídas antes del retry, dentro de esa transacción**. Escenarios: (a) la condición depende de algo que no está en una TVar (un valor leído con `readTVarIO` en un `atomically` anterior, el reloj, un archivo): `v <- readTVarIO x; atomically (check (v > 0))` lee cero TVars, así que no hay nada que la despierte; (b) la condición no se cumple nunca por la lógica (espero `saldo >= 1000` y nadie deposita tanto). Por eso la regla: todo lo que forma parte de la condición se lee con `readTVar` *dentro* de la misma transacción que hace `check`.

**P:** ¿Puede haber livelock? Dos transacciones que se abortan mutuamente para siempre.
**R:** En el modelo del profe (validación al commit), una transacción aborta por conflicto **solo porque otra commiteó** algo que ella leyó. Entonces cada aborto implica que alguien progresó: no puede ser que todas se aborten entre sí indefinidamente sin que ninguna termine. Hay **progreso global** (se parece a lock-free). Lo que no hay es progreso *individual*: eso es inanición, no livelock. (fuera de las slides) Matices: (1) en STMs con detección *temprana* de conflictos (encounter-time, típicas en Java/C++), dos transacciones sí pueden abortarse mutuamente en ciclo; se ataca con *contention managers* o backoff, igual que el livelock de `tryLock` con backoff; (2) en GHC, dos commits *simultáneos* que se cruzan podrían en teoría fallar los dos, pero es un caso de carrera fina, no un patrón estable. Y siempre puede haber livelock *del programa* (threads que cambian estado de un lado a otro sin llegar a su objetivo, como los que se ceden el paso en el pasillo): STM no analiza la intención.

**P:** Entonces, ¿puede haber inanición?
**R:** Sí, y es la respuesta "fuerte" que hay que dar. Escenario del apunte: una transacción **larga** que lee muchas TVars (buscar cerca del final de una lista enlazada grande, recorre todos los `next`) y muchos threads con transacciones **cortas** que escriben constantemente el principio de la lista. Cada vez que la larga llega al commit, alguna TVar de su read set cambió → re-ejecuta. Puede no terminar nunca, mientras las cortas commitean sin parar (progreso global sí, individual no). Contraste con la cursada: hand-over-hand en la lista *sí* era libre de inanición. Otras formas: (a) inanición por `retry`: `extraerSi cta 100` se despierta cada vez que cambia `cta`, pero si otros extraen montos chicos y el saldo nunca llega a 100 *en el momento en que re-ejecuta*, vuelve a dormir siempre; (b) no hay orden de llegada: cuando cambia una TVar se despiertan todos los que la leyeron y "gana" el primero que commitea, no el que más esperó (no hay cola FIFO como en un semáforo fuerte); (c) filósofos con los dos tenedores atómicos: no hay deadlock, pero los dos vecinos pueden alternarse y dejar al del medio sin comer nunca.

**P:** ¿Cómo mitigarías la inanición de la transacción larga?
**R:** Achicar el read set (que lea menos: no recorrer toda la lista en una transacción, partir en transacciones más chicas si la semántica lo permite), o dar prioridad/turno explícito (una TVar `turno` o un contador de tickets que las cortas respetan con `check`, reconstruyendo un orden de llegada). (fuera de las slides) Las implementaciones reales a veces escalan a modo pesimista/irrevocable después de N aborts.

**P:** ¿`retry` es busy waiting?
**R:** No. Si reintentara enseguida leería los mismos valores y volvería a caer en el `retry`, quemando CPU. El runtime mira el read set del log y **duerme** al thread; lo despierta cuando otra transacción commitea una escritura en alguna de esas TVars, y ahí re-ejecuta la transacción **entera desde el principio**. El despertar puede ser "en vano" (cambió la TVar pero la condición sigue falsa, o incluso se escribió el mismo valor): entonces vuelve a dormir. Es el `while (!cond) wait()` de Mesa, pero gratis: no hay `signal` que olvidar, ni lost wake-ups, ni "signal a la condición equivocada". Comparado con el conflicto: conflicto → re-ejecución inmediata (con valores nuevos probablemente termina); `retry` → dormir hasta un cambio.

**P:** Si una parte de una transacción compuesta hace `retry`, ¿qué pasa con lo que ya hizo la parte anterior?
**R:** Se descarta **toda** la transacción, incluidas las escrituras previas (apunte §4.2). Por eso `transferir` con `extraer` que hace `check` espera hasta que haya saldo *sin* haber depositado nada. Y por eso no se puede "avisar y después esperar" en el mismo `atomically` (trampa de la carrera). Con `orElse`, en cambio, el `retry` de la primera rama descarta solo los efectos de esa rama y se prueba la segunda.

**P:** ¿Por qué `retry`/`orElse` son composicionales y las variables de condición no?
**R:** Con monitores, "esperar a que A tenga lugar **o** B tenga lugar" no se arma juntando la espera de A y la de B: cada `wait` está atado a un lock y una condición. Con STM, `put a x `orElse` put b x` es una transacción nueva hecha de dos existentes, y si ninguna puede, el thread duerme sobre la unión de los read sets. Del mismo modo, `extraer` (que espera saldo) se mete dentro de `transferir` y la espera "sube" sola a la transacción grande. Lo mismo para `move` entre dos listas del apunte: `remove from k >>= add to k` en un `atomically`; con locks quedaba un instante en que el elemento no está en ninguna.

**P:** ¿Qué diferencia hay entre una transacción que se cuelga en un loop infinito y un thread que se cuelga con un lock tomado?
**R:** El que se cuelga con un lock tomado bloquea a todos los que necesiten ese lock. Una transacción que nunca termina no retiene nada: sus escrituras están en su log privado, nadie las ve, los demás siguen commiteando. Solo pierde ella. Es otra forma de ver por qué el mecanismo no introduce deadlock. (fuera de las slides) Ojo: una transacción puede leer un estado inconsistente mitad viejo mitad nuevo ("zombie") antes de validar; GHC la revalida periódicamente para abortarla si eso la hizo entrar en un loop.

**P:** ¿Cuándo NO usarías STM?
**R:** Cuando hay mucha contención sobre las mismas TVars con transacciones largas (muchos aborts = trabajo tirado e inanición), cuando necesito IO dentro de la sección atómica, o cuando necesito garantías de equidad (orden FIFO, no inanición): ahí un semáforo fuerte, un monitor con cola o hand-over-hand dan más garantías. Ventaja de STM: simplicidad (el código es el secuencial + `readTVar`/`writeTVar` + `atomically`, como granularidad gruesa) con concurrencia de estilo optimista.

### Variaciones de problemas de la cursada
- **Carrera (apunte §6.1)**: `ready :: TVar Int`, `start :: TVar Bool`. Corredor: un `atomically` para avisar, otro para `check start`. Juez: `check (r == n)` y después `writeTVar start True`. *Variación:* "¿y si junto aviso y espera?" → deadlock lógico (el retry descarta el aviso). "¿Y si el juez espera con `check (length arrivals == n)` en vez de `wait`?" → el programa puede terminar antes de que el último imprima: hay que esperar al evento que importa.
- **Lista enlazada con TVars (apunte §6.2)**: el código es el secuencial; dos `remove` de nodos adyacentes entran en conflicto solo (uno lee `b.next` que el otro escribe). *Variación:* "¿qué concurrencia admite frente a la optimista/lazy?" → menos: la validación es conservadora, cualquier escritura en el tramo recorrido hace reintentar. "¿Progreso?" → sin deadlock, sin garantía de no-inanición (hand-over-hand sí la tenía). "¿Cómo hago `move` atómico?" → componer `remove` y `add` en un `atomically`.
- **Pizzería / cola con prioridad (Guía 5, ejs. 5 y 7c)**: `tomarGrande `orElse` tomarDosChicas`; cola con prioridad = `orElse` encadenado alta → media → baja. *Variación:* "¿puede quedar un pedido de baja prioridad sin atender nunca?" → sí, `orElse` es sesgado a la primera rama: si siempre hay de alta, los de baja sufren inanición (de *elementos*, no de threads). Arreglo: alternar el orden o envejecer prioridades.
- **Semáforo con TVar (Guía 5, ej. 2) y RW-lock (ej. 8)**: `acquire = do n <- readTVar s; check (n > 0); writeTVar s (n-1)`. *Variación:* "tomar k permisos atómicamente" → con STM es trivial (k decrementos o `check (n >= k)` en una transacción), con semáforos de verdad no se puede componer. "¿Este semáforo es fuerte?" → no: al liberar se despiertan todos y gana cualquiera; puede haber inanición. RW-lock: igual que en monitores puede haber inanición de escritores si siempre hay lectores; se arregla con una TVar `escritoresEsperando` y que los lectores hagan `check (esperando == 0)`.

### Trampas / confusiones típicas
- "STM no puede tener deadlock" a secas: es cierto para el mecanismo (no hay locks), falso para el programa (todos dormidos en `retry` esperando condiciones que nadie va a producir). Siempre distinguir.
- Confundir livelock con inanición: en STM con validación al commit, si alguien aborta es porque otro commiteó → hay progreso global → lo que puede pasar es **inanición** de una transacción, no que *nadie* avance.
- Creer que `retry` reintenta enseguida (busy waiting). Duerme sobre el read set.
- Leer la condición afuera (`readTVarIO`) y hacer `check` adentro: la transacción no leyó TVars, nunca se despierta, y además hay race entre la lectura y el `atomically`.
- Leer en un `atomically` y escribir en otro "para hacerlo más fino": vuelve la race condition del `IORef` (lo que tiene que ser atómico va en *una* transacción).
- Pensar que las escrituras de una transacción que hace `retry` "quedan": se descartan todas.
- Escribir el mismo valor en una TVar también despierta a los que esperan (despertares inútiles; ver Cine York, R3).
- `orElse` no es elección no determinística justa: siempre prueba primero la izquierda.
- `atomically` no se puede anidar: es `STM a -> IO a`, y adentro de STM no hay IO; la composición se hace con `do` sobre `STM`, poniendo **un** `atomically` afuera.
- Las operaciones de una estructura deben devolver `STM`, no `IO`; si devuelven `IO` perdés la composición.

### Conexiones con otros temas
- **Monitores (Mesa)**: `check cond` ≈ `while (!cond) wait()`, pero sin `signal`: escribir la TVar despierta a los interesados, y re-ejecutar toda la transacción re-chequea la condición (el `while` viene gratis).
- **Listas concurrentes / linealizabilidad**: STM se comporta como la sincronización optimista (recorrer sin locks, validar, reintentar), pero la validación la hace el runtime y es más conservadora; punto de linealización = commit. Progreso: sin deadlock, sin no-inanición (como lock-free vs wait-free).
- **LTS / LTL (sección 9)**: "no hay deadlock del mecanismo pero sí inanición" se escribe como: vale progreso global `□◇commit` (alguien commitea infinitas veces) pero no vale `□(empieza_T → ◇commit_T)` para una transacción T dada; el contraejemplo es un lazo donde las cortas commitean y T vuelve a empezar.


---

## 6. Mensajes y canales (Go)
> Teórica: `teoricas/segundo-parcial/07-mensajes.pdf` · slides clave: pp. 2–8 (idea, sincrónico vs asincrónico), 9–10 (identificación de procesos, canales de primera clase), 15–17 (canales Go y `select`), 18 y 26–28 (canal de respuesta), 20–23 (P3: un canal por dirección), 29–31 (semáforo con canales), 32 (cuenta bancaria como servidor), 33–34 (filósofos), 36–39 (CSP, CCS, π-cálculo). Práctica: `practicas/segundo-parcial/clase-06-mensajes.pdf` (buffer = cola acotada con backpressure, errores frecuentes). Guía 6 (Ej 5: canal asincrónico no acotado con canales sincrónicos).

### La idea, como la dirías en voz alta
Hasta ahora todos los problemas venían de que varios threads tocaban la misma memoria y los interleavings rompían invariantes. La alternativa es **sacar la memoria compartida**: cada proceso tiene su estado privado y la única forma de interactuar es mandar y recibir valores por canales ("don't communicate by sharing memory; share memory by communicating"). Un canal hace dos cosas a la vez: **transporta un dato** y **sincroniza** (el `receive` bloquea hasta que hay dato; el `send`, según el modelo, bloquea hasta que alguien lo toma). Si necesito algo "compartido", lo pongo en manos de **un proceso servidor** que atiende pedidos de a uno: la exclusión mutua sale gratis porque el servidor es secuencial, y las "condiciones" del monitor se vuelven "pedidos que el servidor todavía no acepta o no contesta". Lo que no desaparece es el **deadlock**: ahora aparece como esperas cruzadas entre sends y receives.

### Conceptos que tenés que poder definir con tus palabras
- **Comunicación sincrónica (rendezvous)** — el `send` bloquea hasta que el receptor hace `receive`; el dato pasa de mano en mano. Importa porque te da información: si el send volvió, el otro **ya recibió**. En Go: `make(chan T)` = `make(chan T, 0)`.
- **Comunicación asincrónica** — el mensaje queda guardado en el canal y el emisor sigue. En teoría es un buffer **no acotado**; en la práctica (Go, `make(chan T, n)`) es **acotado**: el send bloquea si el buffer está lleno. La práctica lo remarca: "no es asíncrono", el buffer absorbe ráfagas pero conserva **backpressure**.
- **Identificación indirecta** — los procesos no se nombran entre sí; hablan por canales que se crean como variables y se pasan. Es lo que usa la materia (vs. simétrica/asimétrica directa, p. 9).
- **Canal como ciudadano de primera clase** — se pasa por parámetro, se guarda en estructuras y **se manda por otros canales**. Habilita el patrón canal de respuesta y la topología dinámica (movilidad del π-cálculo).
- **`select`** — espera sobre varias operaciones de canal (recepciones **y envíos**) y ejecuta **exactamente una**; si hay varias listas elige **uniformemente al azar** (no hay prioridad por orden de escritura). Con `default` no bloquea. `select {}` bloquea para siempre.
- **Guarda con canal `nil`** — enviar o recibir sobre `nil` bloquea para siempre, así que un `case` sobre un canal `nil` **nunca se elige**. Es la forma de decir "este tipo de pedido no lo acepto ahora" (el reemplazo del `while (!cond) wait()`).
- **Servidor con estado** — goroutine en loop infinito dueña de un estado privado que atiende un mensaje por vez (cuenta bancaria, semáforo). Es el "monitor" del mundo de mensajes.
- **Canal de respuesta en el mensaje** — el pedido lleva `Reply chan T`; el servidor contesta por ahí. Es la forma estándar de que la respuesta le llegue **a quien la pidió** (pp. 18, 26–28).
- **Movilidad (π-cálculo)** — los nombres (canales) viajan en los mensajes, así que quién habla con quién cambia en ejecución. CSP (Hoare, inspira a Go) sincroniza en etiquetas compartidas por ≥2 procesos; CCS (Milner) sincroniza de a pares; π agrega que los nombres se mandan.

### Pseudocódigo que te pueden pedir

**(a) Cola con canales: acotada con un canal, no acotada con un servidor (Guía 6, Ej 5).**
```go
// Cola ACOTADA y bloqueante: alcanza con UN canal con buffer.
cola := make(chan T, N)
cola <- v          // enqueue: bloquea si hay N elementos (cola llena)
v := <-cola        // dequeue: bloquea si está vacía; sale en orden FIFO

// dequeue que NO bloquea (try): select con default
select {
case v := <-cola: usar(v)
default:          // vacía: sigo sin esperar
}

// Cola NO ACOTADA: un canal no alcanza (su buffer es fijo). Hace falta un proceso
// dueño de la cola, con un canal de entrada y uno de salida (pueden ser sincrónicos).
func AsyncChan(entrada <-chan any, salida chan<- any) {
    var cola []any                       // estado privado: nadie más lo toca
    for {
        var sal chan<- any               // nil => case de salida apagado
        var prox any
        if len(cola) > 0 { sal = salida; prox = cola[0] }   // guarda: "si hay algo"
        select {
        case v := <-entrada:  cola = append(cola, v)        // siempre acepto encolar
        case sal <- prox:     cola = cola[1:]               // ¡select también ENVÍA!
        }
    }
}
```
Con un `if` en lugar de `select` (ej.: "si hay algo, mandalo; si no, recibí") se traba: si hay elementos pero nadie está desencolando, el servidor queda bloqueado en el send y no acepta más encolados. El `select` ofrece **las dos cosas a la vez**.

**(b) Cola con operaciones extra (`size`, `peek`, `tryDequeue`): un solo canal de pedidos + canales de respuesta.**
```go
type Enq  struct{ V T }
type Deq  struct{ Reply chan T }          // bloqueante: se contesta cuando haya
type TryDeq struct{ Reply chan Resp }     // Resp{V T; Ok bool}: contesta YA
type Size struct{ Reply chan int }
type Peek struct{ Reply chan Resp }

func Cola(pedidos chan any) {
    var cola []T
    var esperando []chan T                // dequeuers bloqueados, en orden de llegada
    for {
        switch p := (<-pedidos).(type) {
        case Enq:
            if len(esperando) > 0 {               // había alguien esperando: le paso el dato directo
                esperando[0] <- p.V; esperando = esperando[1:]
            } else { cola = append(cola, p.V) }
        case Deq:
            if len(cola) > 0 {
                p.Reply <- cola[0]; cola = cola[1:]
            } else { esperando = append(esperando, p.Reply) }   // NO bloqueo al servidor
        case TryDeq:
            if len(cola) > 0 {
                p.Reply <- Resp{cola[0], true}; cola = cola[1:]
            } else { p.Reply <- Resp{Ok: false} }
        case Size: p.Reply <- len(cola)
        case Peek: /* igual que TryDeq sin sacar */
        }
    }
}
// Los Reply se crean con buffer 1 por el cliente: el servidor nunca se traba contestando.
```
Cada operación es atómica porque el servidor procesa un mensaje por vez. El `Deq` sobre cola vacía **no se puede** implementar haciendo que el servidor espere: se encola el canal de respuesta y se contesta después (como un `wait` en una condición, pero sin dormir a nadie).

**(c) Semáforo con canales: tres versiones.**
```go
// 1) Directo con buffer: invariante "mensajes en el canal == permisos" (p. 29)
sem := make(chan struct{}, N)
for i := 0; i < N; i++ { sem <- struct{}{} }   // cargo N tokens
<-sem              // acquire: bloquea si no hay tokens
sem <- struct{}{}  // release: devuelve un token

// 2) Servidor con contador y canales SINCRÓNICOS (teórica, p. 30)
func NewSem(n int) (acq, rel chan struct{}) {
    a, r := make(chan struct{}), make(chan struct{})
    go func(p int) {
        for {
            if p == 0 {
                <-r; p = 1               // sin permisos: SOLO acepto release (guarda)
            } else {
                select {
                case <-a: p--            // un acquire se satisface
                case <-r: p++            // un release se satisface
                }
            }
        }
    }(n)
    return a, r
}
// uso: acq <- struct{}{}  /  rel <- struct{}{}   (¡los dos son SEND del cliente!)
```
El `if p == 0` es una guarda escrita a mano; equivalente con `nil`: `var ent chan struct{} = a; if p == 0 { ent = nil }` y un único `select` con `case <-ent` y `case <-r`.

### Cadena de repreguntas

**P:** Modelame una cola con canales. ¿Con un solo canal alcanza?
**R:** Depende de qué cola. Una **cola acotada bloqueante** de capacidad N es exactamente un canal con buffer N: `enqueue` = send (bloquea si está llena), `dequeue` = receive (bloquea si está vacía), y los valores salen en FIFO. Con un solo canal alcanza. Una **cola no acotada** no: el buffer de un canal tiene tamaño fijo, así que necesito un **proceso servidor** dueño de un slice, con canal de entrada y canal de salida (Guía 6, Ej 5).

**P:** ¿Y con un canal sincrónico solo? ¿No es una cola también, porque los emisores bloqueados esperan en orden?
**R:** No como estructura: capacidad 0 significa que no hay valores pendientes; cada "elemento" lo sostiene una goroutine bloqueada en su send. Eso no es encolar y seguir, es esperar a que alguien desencole. La teórica dice que al liberar lugar en un buffer lleno el envío bloqueado se habilita en orden FIFO (p. 16), pero igual el productor está detenido. Con canales sincrónicos la cola tiene que vivir en un servidor (precisamente lo que pide el Ej 5: "suponga que sólo cuenta con canales sincrónicos").

**P:** En el servidor de la cola no acotada, ¿por qué `select` y no "si hay algo lo mando, si no recibo"?
**R:** Porque el send sobre `salida` es bloqueante: si hay elementos y ningún consumidor está leyendo, el servidor queda trabado en el send y deja de aceptar encolados, aunque la cola "no tiene tope". El `select` ofrece **recibir y enviar a la vez** y hace la que esté lista. El `case sal <- prox` con `sal = nil` cuando la cola está vacía es la guarda: no ofrezco salida si no hay nada.

**P:** Ahora quiero `size()`, `peek()` y un `dequeue` que no bloquee. ¿Lo hago sobre el canal con buffer?
**R:** `tryDequeue` sí: `select` con `default`. Pero `size` y `peek` no: un canal no te deja mirar sin sacar, y aunque Go tiene `len(ch)` (fuera de las slides) es una foto vieja apenas la leés: "si `len > 0` entonces desencolo" es un check-then-act con race (otro consumidor te gana y quedás bloqueado). Para operaciones compuestas atómicas necesito el **servidor**: un canal de pedidos con tipos `Enq`, `Deq`, `Size`, `Peek`, `TryDeq` y canales de respuesta. Cada pedido es atómico porque el servidor atiende uno por vez.

**P:** En ese servidor, si llega un `Deq` y la cola está vacía, ¿qué hace?
**R:** No puede bloquearse esperando un `Enq`, porque el `Enq` llega **por el mismo canal** que ya no está leyendo: deadlock. Opciones: (1) **guardar el canal de respuesta** en una cola de dequeuers pendientes y contestarle cuando llegue un `Enq` (en orden de llegada, así hay fairness); (2) separar `Deq` en su propio canal y apagarlo con `nil` mientras la cola esté vacía, así los dequeuers quedan bloqueados en su send. La (2) es más corta, pero no sirve si la condición depende del contenido del pedido (ej. "dame k elementos").

**P:** Bien. Modelame un semáforo con canales.
**R:** La forma directa: un canal con buffer N cargado con N tokens; `acquire` = recibir un token, `release` = devolverlo. Invariante: cantidad de mensajes en el canal = permisos. La forma con interfaz: una goroutine que **es** el semáforo, con un contador `p` y dos canales `acq` y `rel`; cuando `p == 0` solo escucha `rel`, si no hace `select` entre los dos. Ojo: desde el cliente, **acquire y release son ambos send**; lo que bloquea al que hace acquire es que el servidor no le recibe.

**P:** ¿Se puede hacer solo con canales sincrónicos?
**R:** Sí, la versión de la teórica (`NewSem`) usa justamente canales sin buffer: el estado (el contador) vive en la goroutine, no en el buffer. Lo que no se puede con un canal sincrónico **solo** es la versión de tokens, porque necesita que el canal guarde N mensajes. Moraleja: el buffer de un canal es un contador/cola "gratis" pero acotado; si no lo tengo, pongo un proceso con estado.

**P:** ¿Qué diferencias de semántica tiene la versión de tokens con un semáforo de verdad?
**R:** (1) Está **acotado**: un `release` de más bloquea cuando el buffer tiene N tokens, mientras que un semáforo general puede superar su valor inicial; si inicio en 0 con capacidad N, puedo subir hasta N. (2) Nadie controla que el que libera sea el que adquirió (igual que en un semáforo común). (3) Fairness: Go no da garantías de orden entre receptores bloqueados en la spec (fuera de las slides), así que no lo trataría como semáforo fuerte. En la versión servidor, el `select` elige **al azar** entre acquire y release: no hay prioridad.

**P:** ¿Y un `acquire(k)` atómico, que con semáforos no se podía?
**R:** Con el servidor sí: el pedido lleva `k` y un canal de respuesta; si `p ≥ k` le contesto y resto, si no lo encolo en una lista de pendientes y la reviso en cada `release`. No puedo usar la guarda `nil` porque no sé si lo atiendo hasta **leer** el pedido. Si quiero evitar inanición del que pide mucho, atiendo la lista en FIFO estricto (no dejo pasar a uno chico mientras el primero no entra), igual que el "ticket" de monitores.

**P:** En el ejemplo de P3 (p. 20–21) mandás X por `c1` y después leés el resultado por `c1`. ¿Por qué con buffer se rompe?
**R:** Interleaving: P3 hace `c1 <- X` (entra al buffer, no bloquea), `c2 <- Y`, y luego `r1 := <-c1` **antes** de que P1 llegue a su receive: P3 lee su propio X. Con canales sincrónicos no pasa porque cada send de P3 tiene que encontrarse con un receive de otro proceso, y P3 no puede recibir su propio send. Solución: **un canal por dirección** (pedidos hacia el servidor, respuestas hacia el cliente). Y además conviene mandar los dos pedidos antes de esperar respuestas; si hacés `c1 <- X; r1 := <-c3; c2 <- Y` serializás P1 y P2 (p. 23).

**P:** ¿Puede haber deadlock con canales? Dame un escenario.
**R:** Sí: la falta de memoria compartida no elimina la espera circular. Ejemplos: (1) `ch := make(chan int); ch <- 1` en `main` sin receptor; (2) **sends cruzados sincrónicos**: A hace `aB <- x` mientras B hace `bA <- y` y ninguno está en receive (pasa en la Pirámide de la práctica: jefe manda comisión mientras subordinado manda pago); (3) los **filósofos** de Ben-Ari con una goroutine por tenedor: si los cinco hacen `<-izq`, todos esperan `<-der` para siempre. Arreglos: romper la simetría, un semáforo por mensajes que deje sentarse a 4, o un proceso que gestione los tenedores (p. 34); para sends cruzados: buffer, mandar desde una goroutine aparte, o poner el send como `case` de un `select` que también recibe.

**P:** ¿Agregar buffer arregla el deadlock (2)?
**R:** Lo corre de lugar. Con buffer 1 el caso de un solo mensaje cruzado se arregla, pero si cada uno manda dos antes de recibir, vuelve. La práctica lo dice: "agregar buffer no corrige un protocolo incorrecto". El arreglo de fondo es que nadie quede bloqueado en un send mientras otro depende de que él reciba: `select` que ofrezca send y receive a la vez.

**P:** ¿Por qué el canal de respuestas compartido está mal en el generador de números (p. 27)?
**R:** Si varios clientes B comparten un único canal `respuestas`, el número que generó la goroutine para el cliente 1 puede recibirlo el cliente 2. Mientras todos piden lo mismo no importa, pero si cada uno pide números con un tope distinto, recibe números ajenos. Solución: **el canal viaja en el mensaje** (`Request{N, M, Reply}`), uno por cliente/pedido.

### Variaciones de problemas de la cursada
- **Canal asincrónico no acotado (Guía 6, Ej 5):** servidor con slice + `select` entre `<-entrada` y `salida <- cola[0]` con guarda `nil`. *Variación:* "que sea acotada a N" → además apago `entrada` cuando `len == N` (dos guardas), y en ese caso un canal con buffer N ya alcanzaba. *Variación:* "que cuando se cierre `entrada` se vacíe y cierre `salida`" → al ver `ok == false` pongo `entrada = nil`, sigo despachando y cuando la cola queda vacía hago `close(salida)` y termino.
- **Variable compartida (Ej 7):** servidor con mensajes `Read{Reply}` y `Write{v}`. *Variación asincrónica (7b):* el `Write` ya no confirma que impactó; si el escritor necesita saberlo (ej. escribir y después avisar a otro que lea), agrego **ack** por canal de respuesta.
- **Cuenta bancaria (p. 32):** `Put` fire-and-forget, `Get` con respuesta, permite saldo negativo. *Variación:* "que `Get` espere hasta que haya saldo" → no puedo apagar el canal con `nil` (depende del monto), así que encolo los `Get` pendientes y los reviso en cada `Put`; si piden fairness, FIFO estricto.
- **Filósofos (pp. 33–34):** tenedor = goroutine que alterna `forks <- x` / `<-forks` (un canal sincrónico usado como "token"). *Variación:* con un "camarero" semáforo por mensajes inicializado en 4 → sin deadlock (siempre hay uno que consigue los dos).

### Trampas / confusiones típicas
- "Sincrónico/asincrónico" es sobre **el send**. El `receive` bloquea en ambos si no hay dato.
- Canal con buffer **no** es "asincrónico" puro: es asincrónico **hasta llenar**. En teoría el asincrónico es no acotado.
- `select` **no tiene prioridad ni es FIFO entre canales**: elige al azar entre los listos. Prioridad real = `select` anidado con `default`.
- `select` también puede **enviar** (`case c <- x`). Olvidarlo te lleva a servidores que se traban.
- Canal `nil` bloquea para siempre (sirve de guarda). Canal **cerrado**: recibir no bloquea (valor cero, `ok == false`), enviar es `panic`. Un case sobre canal cerrado dentro de un loop queda siempre listo: ponerlo en `nil`.
- El servidor **no debe bloquearse esperando a un cliente** (respuestas con buffer 1, o encolar el pedido pendiente).
- "Si el send volvió, el otro lo procesó" solo vale con sincrónico, y ni siquiera "procesó": solo "recibió".
- Go **no es** pasaje de mensajes puro: se puede compartir memoria (mandar un puntero o un slice comparte el arreglo de fondo).

### Conexiones con otros temas
- **Monitores:** servidor = monitor; mensaje = método; guarda `nil` o cola de pendientes = `while (!cond) wait`; contestar a un pendiente = `signal`. Con mensajes **sí** se puede `acquire(k)` atómico.
- **Actores (sección 7):** una goroutine con un canal `chan any` y un `switch` de tipo es casi un actor; la diferencia fuerte está en el receive selectivo y en a quién pertenece el canal/buzón.
- **STM / semáforos:** `select` ~ `orElse` pero sin preferencia; `select` con `default` ~ `tryAcquire`. Deadlock por espera circular existe en todos los modelos con bloqueo; en STM no hay locks pero puede haber livelock por reintentos.


---

## 7. Modelo de actores (Erlang)
> Teórica: `teoricas/segundo-parcial/08-actores.pdf` · slides clave: pp. 2–8 (qué es un actor, envío asíncrono, mailbox, propiedades del envío, tabla memoria compartida / mensajes / actores), 10–11 (Erlang), 29–35 (pattern matching y guardas), 44–48 (las 3 primitivas: `!`, `spawn`, `receive`; mailbox no acotado), 54–55 (recepción selectiva), 57–61 (pedido con respuesta, tag de correlación, movilidad), 62–65 (procesos registrados), 66–67 (`receive ... after`), 71–76 (contador, actor como FSM, semáforo), 77 (resumen "todo junto").

### La idea, como la dirías en voz alta
Un actor es "un objeto con su propio hilo": tiene **estado aislado** que nadie más toca, una **dirección** (en Erlang, el Pid) y un **buzón** (mailbox) donde se acumulan los mensajes que le mandan. La única forma de interactuar es mandarle un mensaje a su dirección; el envío es **asíncrono** (el emisor sigue de inmediato, sin acuse ni aviso de falla). Cuando el actor recibe un mensaje puede mandar finitos mensajes, crear finitos actores y **elegir el comportamiento con el que va a tratar el próximo mensaje**. Como procesa **un mensaje por vez** sobre su estado privado, no hacen falta locks; y como el mismo modelo funciona igual dentro de una máquina o entre máquinas, se usa en sistemas distribuidos. La diferencia clave con los canales de Go es que el buzón **pertenece a una identidad** (no es un objeto anónimo que cualquiera puede leer) y que el `receive` es **selectivo**: recorre el buzón con patrones y deja ahí lo que no le interesa por ahora.

### Conceptos que tenés que poder definir con tus palabras
- **Actor** — entidad que interactúa solo por mensajes; ante un mensaje puede enviar, crear actores y designar el comportamiento siguiente (p. 2). Importa porque esas tres cosas son **todo** el modelo.
- **Dirección / identidad (Pid)** — no se puede falsificar; se copia y **viaja dentro de los mensajes**, así que la topología se arma en ejecución (p. 45). `self()` da la propia; `register(Alias, Pid)` publica un nombre bien conocido.
- **Mailbox** — buffer asociado a **cada** actor; en Erlang "dinámico, sin cota de tamaño fija" (p. 48). Solo lo lee su dueño.
- **Envío (`Pid ! Msg`)** — no bloqueante, sin acuse ni señal de falla; si el destinatario no existe o murió, se descarta en silencio; entrega **a lo sumo una vez** (p. 6). El mensaje se **copia** al buzón del receptor (p. 47). Excepción: mandar a un **alias** no registrado da `badarg` (p. 65).
- **Orden** — FIFO **por par emisor-receptor**; entre emisores distintos **no hay garantía** (pp. 6, 47).
- **Recepción selectiva (`receive`)** — recorre el buzón en orden de llegada; para cada mensaje prueba los patrones; el **primer mensaje que matchee alguna cláusula** se consume; los que no matchean **quedan en el buzón**; si ninguno matchea, bloquea (pp. 54–55). Sirve para tolerar desorden entre emisores, esperar una respuesta específica o ignorar mensajes "por ahora".
- **Cambio de comportamiento** — se hace por **recursión**: el estado vive en los argumentos del loop (`loop(Val+1)`) y "cambiar de estado" es llamar a otra función (`free()` → `busy()`). El actor es una **FSM** (p. 75).
- **Tag de correlación** — en request-reply, el pedido lleva `{self(), pregunta}` y la respuesta trae algo (p. ej. el Pid del servidor) que el cliente matchea para no confundirla con otro mensaje (p. 57).
- **`receive ... after T`** — timeout en ms si ningún mensaje matchea; permite detectar que una respuesta nunca llegó (pp. 57, 66).
- **Lenguaje de las slides: Erlang** — Ericsson, años 80, telefonía, VM BEAM con scheduler propio; no fue diseñado para actores pero encaja; variables de asignación única, átomos, tuplas con tag, pattern matching y guardas `when`.

### Pseudocódigo que te pueden pedir

**(a) Contador con request-reply (teórica, p. 73) y semáforo como FSM (p. 76).**
```erlang
loop(Val) ->                          % el estado vive en el argumento
  receive
    {From, increment} -> From ! Val + 1, loop(Val + 1);
    {From, value}     -> From ! Val,     loop(Val);
    stop              -> true          % no hay llamada recursiva: el actor termina
  end.

% Semáforo binario: cada estado es "cómo trato el próximo mensaje"
free() -> receive {acquire, From} -> From ! true, busy() end.
busy() -> receive release         -> free()             end.
% En busy() los {acquire, _} NO matchean: QUEDAN en el buzón esperando.
% La recepción selectiva hace de "cola de espera" del semáforo.

acquire(S) -> S ! {acquire, self()}, receive _ -> true end.   % (ojo: ver repreguntas)
release(S) -> S ! release.
```

**(b) Semáforo de N permisos con guarda (variación, mismo estilo que las slides).**
```erlang
sem(N) ->
  receive
    {acquire, From} when N > 0 -> From ! {self(), ok}, sem(N - 1);
    release                    -> sem(N + 1)
  end.

acquire(S) -> S ! {acquire, self()},
              receive {S, ok} -> true end.     % tag: solo acepto LA respuesta del semáforo
```
Es el equivalente exacto de la guarda con canal `nil` de Go: con `N == 0` los `acquire` no matchean y se quedan en el buzón; los `release` sí. Además, cuando `N > 0` el receive toma el **primer** mensaje del buzón que matchee, así que los `acquire` se atienden en orden de llegada al buzón.

**(c) "Escuchar dos tipos de mensajes": Erlang vs Go.**
```erlang
loop(S) ->
  receive
    {put, X}        -> loop(S + X);
    {get, X, From} when X =< S -> From ! {self(), ok}, loop(S - X)   % si no alcanza, queda en el buzón
  end.
```
```go
for {
    select {                      // dos canales: uno por tipo
    case x := <-put:  s += x
    case g := <-get:  ...         // NO puedo filtrar por g.X sin sacarlo del canal
    }
}
```

### Cadena de repreguntas

**P:** ¿Qué es un actor y qué puede hacer cuando recibe un mensaje?
**R:** Es una entidad con estado aislado, una dirección y un buzón, que procesa mensajes de a uno. Al recibir uno puede: mandar un número finito de mensajes a actores cuya dirección conoce, crear un número finito de actores nuevos, y designar el comportamiento para el próximo mensaje. En Erlang: `!`, `spawn` (devuelve el Pid) y `receive`, con el cambio de comportamiento por recursión. No hay estado compartido: si alguien quiere el valor de un contador, le manda un mensaje y espera la respuesta.

**P:** ¿Por qué decís que no hacen falta locks? ¿Entonces no hay problemas de concurrencia?
**R:** No hacen falta locks porque el estado de un actor solo lo toca él y procesa un mensaje por vez: cada mensaje es una "sección crítica" natural (igual que un servidor de Go). Pero problemas hay: la tabla de la p. 8 dice "deadlocks por esperas cruzadas". Escenario: A hace `B ! {req, self()}` y queda en `receive {B, R}`; al mismo tiempo B hace `A ! {req, self()}` y queda en `receive {A, R}`. Los dos pedidos están en los buzones, pero ninguno los atiende porque cada uno está en un receive selectivo que solo matchea la respuesta. También hay condiciones de carrera "de protocolo": el orden entre mensajes de distintos emisores no está definido.

**P:** Comparame Go con actores. ¿En qué se parecen?
**R:** Ambos reemplazan memoria compartida por mensajes; en ambos el patrón central es un **proceso servidor con estado privado** que atiende un mensaje por vez (la cuenta bancaria de Go es prácticamente un actor). En ambos la "dirección" es de primera clase y viaja en mensajes: el canal de respuesta en Go y el `self()` en Erlang son el mismo patrón request-reply, la **movilidad** del π-cálculo. En ambos hay deadlock por esperas cruzadas y se puede poner timeout (`time.After` / `after`).

**P:** ¿Y en qué se diferencian?
**R:** (1) **A quién pertenece**: en Go el canal es una entidad **anónima**, independiente de los procesos; cualquiera que lo tenga puede enviar **y recibir**, y varios pueden leer el mismo (fan-out, worker pool). En actores el buzón está **ligado a una identidad**: muchos pueden mandar, solo el dueño lee. Un proceso Go puede tener muchos canales; un actor tiene un buzón. (2) **Sincronía**: Erlang solo tiene envío asíncrono; Go tiene sincrónico (rendezvous) y con buffer. (3) **Capacidad**: el buzón es no acotado, el envío nunca bloquea (sin backpressure); el canal de Go es acotado, el send bloquea si está lleno. (4) **Recepción**: Erlang recibe **selectivamente por contenido**; Go recibe de un canal en orden FIFO y `select` elige entre canales. (5) **Falla**: mandar a un Pid muerto se descarta en silencio; en Go mandar a un canal cerrado es `panic` y a `nil` bloquea para siempre. (6) **Aislamiento**: Erlang copia el mensaje y no hay memoria compartida; Go permite compartir memoria (mandar un puntero o slice).

**P:** Si quiero que un proceso escuche dos tipos de mensajes, ¿es lo mismo un `receive` de actor que escuchar en dos canales con `select`?
**R:** No. En Go tengo dos opciones y ninguna equivale del todo: (a) **un solo canal** `chan any` con type switch: conservo el **orden de llegada** entre tipos, pero pierdo la selectividad (lo que saco, lo tengo que procesar o guardarlo yo en una cola propia). (b) **Un canal por tipo** + `select`: puedo apagar un tipo con `nil` (selectividad **por canal**, no por contenido), pero pierdo el orden entre canales: si los dos tienen mensajes, `select` elige **al azar**. En Erlang un `receive` con dos cláusulas me da las dos cosas: procesa en orden de llegada al buzón y puede dejar mensajes sin consumir según **cualquier patrón o guarda sobre el contenido** (`when X =< S`).

**P:** En ese `receive` con dos cláusulas, ¿hay prioridad? ¿La primera cláusula gana?
**R:** No es prioridad por cláusula. El receive recorre el **buzón** en orden: toma el primer mensaje y lo prueba contra todas las cláusulas (en orden); si alguna matchea, lo consume. Solo si ese mensaje no matchea ninguna pasa al siguiente. Entonces gana **el mensaje más viejo que matchee algo**; el orden de las cláusulas solo decide qué cláusula se usa para **ese** mensaje. Para dar prioridad real a un tipo hay que hacer dos receives anidados: primero uno solo con el tipo urgente y `after 0`, y si no hay, el general (fuera de las slides, pero es el análogo exacto del `select` anidado con `default` de Go).

**P:** ¿Y la fairness? ¿Quién es más justo, `select` o `receive`?
**R:** `select` elige uniformemente al azar entre los casos listos: probabilísticamente ningún canal queda postergado para siempre, pero no hay orden. El receive de Erlang es **determinista** dado el contenido del buzón: atiende por orden de llegada lo que matchea. Pero si hay mensajes que **nunca** matchean, se quedan para siempre (inanición de esos mensajes) y además cada receive los vuelve a recorrer: el buzón crece sin cota y el receive se vuelve lineal en su tamaño (costo fuera de las slides; que el buzón no tiene cota sí está en p. 48). Por eso es común una cláusula final `_Other -> ...` que descarte o reporte (p. 55).

**P:** ¿Cómo hago request-reply si el envío es asíncrono? ¿Qué puede salir mal?
**R:** El pedido lleva mi identidad (`{self(), pregunta}`), el servidor responde a esa identidad y yo hago `receive` esperando la respuesta. Para no confundirla con otros mensajes de mi buzón uso un **tag de correlación** (p. 57; en `echo3` el cliente matchea `{Pid, Msg}` con el Pid del servidor ya ligado). Si la respuesta nunca llega (el servidor murió y el mensaje se descartó en silencio), quedo bloqueado para siempre: se detecta con `after`.

**P:** Mirá el `acquire` del semáforo de la teórica: `S ! {acquire, self()}, receive _ -> true end`. ¿Ves algún problema?
**R:** El `_` matchea **cualquier** mensaje: si el cliente tenía otra cosa en su buzón (una respuesta vieja, un mensaje de otro actor), el acquire la consume y cree que obtuvo el permiso sin tenerlo: se rompe la exclusión mutua, y encima se perdió el mensaje ajeno. Arreglo: que el semáforo responda `{self(), ok}` y el cliente haga `receive {S, ok} -> true end`. Lo mismo vale para `inc()`/`value()` del contador funcional (`receive Val -> Val`). Con dos pedidos en vuelo al mismo servidor, el Pid no alcanza para distinguir; hace falta un tag único por pedido (`make_ref()`, fuera de las slides).

**P:** ¿Cómo se ve la "cola de espera" del semáforo en actores comparado con Go?
**R:** En Erlang los `acquire` que llegan en estado `busy` quedan **en el buzón del semáforo** sin consumir; cuando pasa a `free`, el receive toma el primero en orden de llegada. En Go (`NewSem`) los que quieren adquirir quedan **bloqueados en su send** sobre el canal `acq` (el servidor no les recibe). Mismo efecto, distinto lugar: en Erlang el cliente **no** está bloqueado en el envío (está bloqueado en su propio receive esperando la respuesta).

**P:** ¿Cómo implementarías un canal de Go con actores, y un actor con Go?
**R:** **Actor con Go**: goroutine + un `chan any` propio (su "buzón") + type switch; el Pid es el canal. Le falta el receive selectivo: lo simulo con una cola interna de mensajes diferidos que reviso en cada cambio de estado, y le falta lo no acotado (necesito una goroutine intermedia como la cola del Ej 5). **Canal con actores**: un actor-canal que guarda una cola; `receive` es mandarle `{get, self()}` y esperar. Un canal **sincrónico** necesita además que el emisor espere un **ack** de que alguien lo tomó, porque el `!` nunca bloquea.

**P:** ¿Qué hay de tolerancia a fallos?
**R:** Las slides dicen que el objetivo de Erlang era "alta concurrencia y tolerancia a fallos, funcionando 24/7" (p. 10), que `spawn` nunca falla (el proceso se crea y muere con error si la función no existe, p. 52) y que el envío no falla. Los mecanismos concretos no están en la teórica (fuera de las slides): **links** y **monitors** para enterarse de que otro proceso murió, procesos supervisores que lo reinician (OTP) y la filosofía "let it crash": como el estado está aislado, la falla de un actor no corrompe a los demás, y se reinicia en vez de programar defensivamente.

### Variaciones de problemas de la cursada
- **Contador (pp. 71–74):** versión "fire and forget" (`inc` sin respuesta, `value` pide con `{From, value}`) vs versión funcional (todo es request-reply y devuelve el valor). *Variación:* "que `value` no devuelva hasta que el contador llegue a K" → cláusula con guarda `{From, valueAt, K} when Val >= K`; los pedidos con K mayor quedan en el buzón y se reintentan solos tras cada `increment` (el receive se reevalúa en cada vuelta del loop). En Go eso requería una lista de pendientes explícita.
- **Semáforo FSM (p. 76):** `free`/`busy`. *Variación:* N permisos con `sem(N)` y guarda `when N > 0`; *variación:* `acquire(k)` atómico con `{acquire, K, From} when K =< N` (ojo: un pedido grande puede sufrir inanición si siguen llegando chicos que matchean antes; para FIFO estricto hay que mantener una cola explícita en el estado).
- **Echo / echo3 / echo4 (pp. 56–64):** muestran Pid viajando en el mensaje y registro de alias. *Variación:* cliente que espera respuesta del echo con `after 1000` para no colgarse si el echo recibió `stop`.
- **Cuenta bancaria de Go (07-mensajes p. 32) pasada a actores:** `{put, F}` y `{get, F, From}`; si se pide que `get` espere saldo, en Erlang alcanza una guarda `when F =< Bal`, en Go había que encolar.

### Trampas / confusiones típicas
- "Actores = no hay deadlock": **falso**, hay esperas cruzadas (p. 8).
- "El receive procesa por prioridad de cláusulas": no, procesa **el mensaje más viejo que matchee**; las cláusulas se prueban sobre ese mensaje.
- Mensajes que no matchean **no se descartan**: quedan en el buzón (memoria y tiempo de escaneo).
- FIFO solo **por par emisor-receptor**; si A le manda a B y a C, y C le reenvía a B, B puede ver el de C antes que el de A.
- `receive _ ->` / `receive Val ->` en un cliente puede robar un mensaje que no era la respuesta.
- Enviar a un **Pid** muerto: silencio. Enviar a un **alias** no registrado: `badarg`.
- El mailbox de Erlang no tiene cota: **no hay backpressure**; un productor rápido puede llenar la memoria del consumidor lento. En Go el buffer acotado frena al productor.
- Las variables son de asignación única: el "estado" no se muta, se pasa al próximo `loop(...)`.

### Conexiones con otros temas
- **Mensajes en Go (sección 6):** servidor con estado ≈ actor; guarda `nil` ≈ cláusula con guarda / patrón que no matchea; `select` con `default` ≈ `receive ... after 0`; canal de respuesta ≈ `self()` en el mensaje.
- **Monitores:** un actor es un monitor donde la "cola de condición" es el propio buzón: los pedidos que no puede atender quedan sin consumir y se reevalúan solos en cada vuelta (como un `while(!cond) wait()` con `signalAll` implícito tras cada mensaje).
- **Álgebras de procesos:** CSP (Go) sincroniza por eventos compartidos; el modelo de actores es asíncrono con direcciones móviles, más cercano a la movilidad del π-cálculo.


---

## 8. Paralelismo (fork-join, work/span, scheduling)
> Teórica: `teoricas/segundo-parcial/10-paralelismo.pdf` · slides clave: pp. 3–6 (threads vs pool, `ForkJoinPool`, fork/join/compute), 7–12 (suma y producto de matrices, Fibonacci), 13–18 (DAG de cómputo, camino crítico), 19 (leyes del work y del span, speedup, paralelismo), 20–21 (análisis de suma y producto), 22–26 (scheduler greedy: cota, 2-aproximación, ejemplo subóptimo), 28–35 (work stealing / work dealing), 37–61 (paralelismo de datos: MapReduce, streams). Guía 8 (cotas numéricas, suma de vector, transpuesta, mergesort con merge secuencial y paralelo).

### La idea, como la dirías en voz alta
Hasta acá la pregunta era cómo hacer que procesos que **comparten** recursos no se rompan (concurrencia: corrección bajo interleavings). Paralelismo es otra pregunta: tengo **un** problema y muchos procesadores, ¿cómo lo termino **más rápido**? (La distinción "concurrencia es estructura, paralelismo es ejecución simultánea" es de la charla de Pike que cita la teórica de mensajes; fuera de las slides de este tema.) La herramienta es **fork-join**: divide & conquer donde las subtareas independientes se lanzan como tareas a un **pool** de threads de larga vida (crear un thread de SO por cada pedacito es caro). Para razonar abstraemos el cómputo como un **DAG** de pasos y medimos dos números: el **work** `T₁` (cuántos pasos hay en total) y el **span** `T∞` (el camino más largo de dependencias). Ningún scheduler puede bajar de `máx(T₁/P, T∞)`, y un scheduler **greedy** cualquiera logra `T₁/P + T∞`, o sea a lo sumo el doble del óptimo. En la práctica eso se implementa con **work stealing**.

### Conceptos que tenés que poder definir con tus palabras
- **Pool de threads** — threads de larga vida que toman tareas cortas; evita el costo de crear/destruir threads y aísla al programador de cuántos procesadores hay. `ThreadPoolExecutor` usa **una** cola (contención); `ForkJoinPool` usa **una deque por worker** + work stealing (p. 5).
- **`fork()` / `join()` / `compute()`** — `fork` lanza la tarea (eventualmente) en el pool; `compute` la ejecuta en el propio worker ya; `join` espera y devuelve el resultado (y el worker **puede tomar otra tarea mientras tanto**, p. 6). `RecursiveTask<T>` devuelve valor; `RecursiveAction` solo efectos.
- **DAG de cómputo** — nodos = pasos; un paso con `fork`/`compute` tiene dos aristas de salida (siguiente paso propio y primer paso de la tarea invocada); el último paso de una tarea forkeada apunta al paso del `join`; con `compute`, al paso siguiente del invocante (p. 14). Acíclico porque las aristas van hacia adelante en el tiempo.
- **Camino crítico** — el camino más largo desde el paso inicial; la cadena de dependencias que **ningún** número de procesadores acorta. En `fib(4)` tiene 8 nodos (p. 16).
- **`T_P` (latencia)** — tiempo mínimo en pasos con P procesadores.
- **Work `T₁`** — pasos con 1 procesador = total de nodos del DAG.
- **Span `T∞`** — pasos con infinitos procesadores = largo del camino crítico (cada nodo corre apenas terminan sus predecesores).
- **Ley del work** `T_P ≥ T₁/P` y **ley del span** `T_P ≥ T∞` — cotas **inferiores** para **cualquier** scheduler (p. 19).
- **Speedup (aceleración)** `T₁/T_P` — lineal si `∈ Θ(P)`. **Paralelismo** `T₁/T∞` — el speedup máximo alcanzable; "cuántas tareas hay en promedio disponibles"; sirve para saber cuántos procesadores vale la pena usar.
- **Scheduler greedy** — en cada paso de ejecución toma hasta P nodos **listos** (predecesores ya hechos) y los ejecuta; nunca deja un procesador ocioso si hay trabajo listo (p. 23).
- **Work stealing** — cada worker tiene su deque: `pushBottom`/`popBottom` (LIFO) para sus tareas; cuando se queda sin nada se vuelve **ladrón**, elige una víctima al azar, hace `Thread.yield()` y le roba la tarea **más vieja** con `popTop()` (pp. 29–31).

### Pseudocódigo que te pueden pedir

**(a) Fibonacci fork-join (teórica, p. 12): fork, compute, join, en ese orden.**
```java
class FibTask extends RecursiveTask<Integer> {
    int arg;
    protected Integer compute() {
        if (arg > 1) {
            FibTask right = new FibTask(arg - 1);
            right.fork();                          // una rama al pool
            FibTask left = new FibTask(arg - 2);
            return left.compute() + right.join();  // la otra la hago yo; join lo más tarde posible
        } else return arg;
    }
}
// T₁(n) = T₁(n-1) + T₁(n-2) + Θ(1) = Θ(φⁿ)      T∞(n) = T∞(n-1) + Θ(1) = Θ(n)
```
Si escribís `right.join() + left.compute()` (la nota de la p. 12 dice que el libro lo hace así), Java evalúa de izquierda a derecha: esperás a la rama forkeada **antes** de arrancar la otra y el span pasa de `máx` a **suma**: serializaste.

**(b) Suma de un vector (Guía 8, Ej 4) y mergesort (Ej 7–8).**
```java
protected Integer compute() {                       // RecursiveTask<Integer>
    if (high - low < UMBRAL) return sumaSecuencial(A, low, high);
    int mid = (low + high) / 2;
    VectorSum left = new VectorSum(A, low, mid);
    left.fork();
    int r = new VectorSum(A, mid + 1, high).compute();
    return left.join() + r;
}
// W(n) = 2W(n/2) + Θ(1) = Θ(n)     S(n) = S(n/2) + Θ(1) = Θ(log n)     paralelismo Θ(n / log n)

// Mergesort con merge SECUENCIAL:  W = 2W(n/2) + Θ(n) = Θ(n log n);  S = S(n/2) + Θ(n) = Θ(n)
//   paralelismo Θ(log n): el merge lineal está entero en el camino crítico.
// Con merge PARALELO (partir por la mediana, span del merge Θ(log² n)):
//   S = S(n/2) + Θ(log² n) = Θ(log³ n);  W sigue Θ(n log n);  paralelismo Θ(n / log² n).
```

**(c) La cota greedy y por qué es 2-aproximación (pp. 24–25).**
```
Pasos de ejecución:  completos  (había ≥ P listos, uso los P)
                     incompletos (había < P listos, ejecuto TODOS los listos)
#completos   ≤ T₁/P   (cada uno ejecuta P nodos y hay T₁ en total)
#incompletos ≤ T∞     (en uno incompleto ejecuto todos los listos, en particular el primer
                       nodo pendiente de todo camino más largo de lo que falta => el span
                       restante baja en 1)
=> T_P(greedy) ≤ T₁/P + T∞ ≤ 2·máx(T₁/P, T∞) ≤ 2·T_P(óptimo)
```

### Cadena de repreguntas

**P:** Hablame de paralelismo. ¿Qué querés medir y cómo?
**R:** Quiero saber cuánto más rápido termina un cómputo con P procesadores. Lo modelo como un DAG de pasos y saco dos números: **work** `T₁` = total de pasos, y **span** `T∞` = camino crítico. De ahí: speedup `T₁/T_P` y paralelismo `T₁/T∞`. Lo interesante es que estos números son del **algoritmo** (del DAG), no de la máquina ni del scheduler: me dicen cuánto paralelismo hay disponible antes de elegir P.

**P:** ¿Qué cotas tenés para `T_P`?
**R:** Dos inferiores que valen siempre: **ley del work** `T_P ≥ T₁/P` (no puedo repartir mejor que perfecto: cada paso de ejecución hace a lo sumo P nodos) y **ley del span** `T_P ≥ T∞` (los nodos del camino crítico tienen que ir uno después del otro). Juntas: `T_P ≥ máx(T₁/P, T∞)`. Y una superior para **greedy**: `T_P ≤ T₁/P + T∞`. Corolario: el speedup nunca supera ni P ni el paralelismo `T₁/T∞`.

**P:** Demostrame la cota greedy.
**R:** Clasifico cada paso de ejecución en **completo** (había al menos P nodos listos y ejecuté P) o **incompleto** (había menos de P y, por ser greedy, ejecuté **todos**). Completos hay a lo sumo `T₁/P`, porque cada uno se come P nodos de los `T₁`. Incompletos hay a lo sumo `T∞`: en un paso incompleto ejecuto todos los nodos listos; el primer nodo de cualquier camino más largo del DAG que falta está listo (si tuviera un predecesor pendiente, el camino sería más largo), así que lo ejecuto y el span de lo que queda baja en 1. Sumando: `T₁/P + T∞`.

**P:** ¿Y por qué decís que es "a lo sumo el doble del óptimo"?
**R:** Porque el óptimo, sea cual sea, cumple las dos leyes: `T_P* ≥ máx(T₁/P, T∞)`. Y `T₁/P + T∞ ≤ 2·máx(T₁/P, T∞)` (una suma de dos números es a lo sumo dos veces el mayor). Entonces `T_P(greedy) ≤ 2·T_P*`. Notá que la demo no compara contra el óptimo directamente (que no conocemos), sino contra la cota inferior que **cualquier** scheduler respeta.

**P:** ¿Hay algo mejor que el scheduler greedy?
**R:** Hay que separar. (1) **El óptimo también es greedy** (p. 26): dejar un procesador ocioso teniendo un nodo listo nunca ayuda, porque adelantarlo no viola dependencias. Lo que importa es **qué** nodos listos elegís. (2) Un greedy cualquiera puede elegir mal: con P = 2 y pasos `A1 → A2`, `B`, `C`, hacer `{B, C}, {A1}, {A2}` tarda 3; `{A1, B}, {A2, C}` tarda 2. La cota garantiza que ninguna elección pasa de `4/2 + 2 = 4`. (3) Pero **ningún** scheduler le gana a cualquier greedy por más de un factor 2, porque ninguno baja de `máx(T₁/P, T∞)`. O sea: lo mejor que podés ganar eligiendo bien es una constante ≤ 2. (4) Elegir el óptimo en general es NP-difícil para P arbitrario y requiere conocer el DAG entero de antemano, que en fork-join se va descubriendo al ejecutar (fuera de las slides). Por eso en la práctica se usa algo **aproximadamente greedy y barato**: work stealing.

**P:** ¿Cuándo el factor 2 importa y cuándo no?
**R:** Si `P ≪ T₁/T∞` (mucho más paralelismo que procesadores), `T₁/P` domina a `T∞` y la cota greedy da `T_P ≈ T₁/P`: speedup casi lineal, greedy es prácticamente óptimo. Si `P ≫ T₁/T∞`, domina `T∞`: agregar procesadores no sirve, el cuello es el span. El peor caso para greedy es cuando los dos términos son parecidos (fuera de las slides: una cadena de largo L más `(P−1)·L` nodos sueltos; el óptimo pone la cadena en un procesador y tarda L; un greedy que prioriza los sueltos tarda casi 2L).

**P:** ¿Cómo funciona work stealing y por qué ese diseño?
**R:** Cada worker tiene una **deque**. Cuando hace `fork`, hace `pushBottom` en la suya; toma trabajo con `popBottom` (LIFO: la tarea más nueva, probablemente caliente en caché). Si se queda sin tareas, elige una víctima al azar, hace `Thread.yield()` (le cede el procesador a algún thread con trabajo) y le roba la **más vieja** con `popTop`. Dueño y ladrones trabajan en **extremos distintos**, entonces casi no compiten: solo el top se implementa lock-free con CAS, y `popBottom` usa CAS solo cuando queda un elemento (ahí sí compite con los ladrones). Si un `popTop` pierde contra otro ladrón devuelve `null` y prueba otra víctima. Además (fuera de las slides) la tarea más vieja en fork-join suele ser la más grande, así que un robo trae mucho trabajo, y está probado que work stealing logra `T₁/P + O(T∞)` esperado.

**P:** ¿Y work dealing?
**R:** Al revés: el sobrecargado reparte. Cada thread, con probabilidad `1/(s+1)` (s = tamaño de su deque, o sea, más probable cuanto **menos** trabajo tiene), elige un socio al azar, toma los dos locks **en orden de ID** (para no tener deadlock) y si la diferencia supera un umbral iguala cargas. Ventaja: mueve muchas tareas de una vez y, con tareas parejas, cada deque queda cerca del promedio. Con stealing, si un thread concentra todo, los ladrones se llevan de a una y compiten por su deque (p. 35).

**P:** En Fibonacci, ¿por qué fork de una rama y compute de la otra, y no fork de las dos?
**R:** Forkear las dos y hacer join de las dos es correcto, pero el worker actual se queda sin hacer nada útil (o salta a otra tarea): desperdiciás un worker y agregás overhead de encolar. Hacer `compute` de una aprovecha el thread actual. Lo que **no** se puede es `join` antes del `compute`: eso serializa (el span suma en vez de tomar máximo).

**P:** Analizame suma y producto de matrices por cuadrantes.
**R:** Suma: 4 subsumas de `n/2` en paralelo + Θ(1): `A₁(n) = 4A₁(n/2) + Θ(1) = Θ(n²)`, `A∞(n) = A∞(n/2) + Θ(1) = Θ(log n)`, paralelismo `Θ(n²/log n)`. Producto: 8 productos de `n/2` en paralelo y después una **suma** de matrices: `M₁(n) = 8M₁(n/2) + Θ(n²) = Θ(n³)`, `M∞(n) = M∞(n/2) + A∞(n) = Θ(log² n)`. Clave: al span le sumo el **span** de la suma (log n), no su work (n²), porque la suma también es paralela. Paralelismo `Θ(n³/log² n)`: con n = 1000, del orden de 10⁷ procesadores.

**P:** ¿Por qué "un thread por cada `c_ij`" no es buen diseño si es tan paralelo?
**R:** Es altamente paralelo y no necesita sincronización, pero son `n²` threads de SO: cada uno tiene stack y bookkeeping, y crearlo/planificarlo/destruirlo cuesta más que el producto escalar que hace. El pool con tareas separa "unidades de trabajo" (muchas, baratas) de "threads" (pocos, del tamaño de la máquina). Y el **umbral** (`THRESHOLD`) corta la recursión para que cada tarea tenga trabajo suficiente que amortice el fork.

**P:** ¿Dónde aparecen problemas de concurrencia en fork-join?
**R:** Si las tareas paralelas escriben en regiones **disjuntas** y leen cosas que nadie modifica mientras corren, no hay races y el resultado es determinista; `join` además da las garantías de memoria para ver lo que escribió la subtarea (p. 44). Si dos `RecursiveAction` escriben la misma posición, hay race. En streams: lambdas **interferentes** (modifican la fuente) o **stateful** (`target.add(s)` en un `parallelStream`) rompen; y la reducción tiene que ser asociativa, si no el resultado cambia entre corridas.

**P:** ¿Y la ley de Amdahl?
**R:** No está en la teórica (fuera de las slides). Si una fracción `p` es perfectamente paralelizable y `1−p` secuencial: `speedup ≤ 1/((1−p) + p/P)`, con tope `1/(1−p)`. Es la misma idea que el paralelismo `T₁/T∞`: la parte secuencial hace el papel del span. El análisis work/span es más fino porque no supone "una parte secuencial y otra perfectamente paralela" sino la estructura real del DAG.

### Variaciones de problemas de la cursada
- **Guía 8, Ej 1 (programas de ajedrez):** `T_P ≈ T₁/P + T∞`; Π′ con la mitad de work gana con 32 procesadores y pierde con 512 → `2 < T∞′ − T∞ < 32`. *Moraleja/variación:* bajar el work alargando el span conviene en máquinas chicas y perjudica en grandes; si te cambian P, rehacé la desigualdad.
- **Guía 8, Ej 3 (acotar `T₁₀` desde `T₄ = 80`, `T₆₄ = 10`):** leyes al revés: `T₁ ≤ P·T_P` (mejor: 320) y `T∞ ≤ T_P` (mejor: 10); enchufadas en la cota ajustada `(T₁ − T∞)/P + T∞` dan `T₁₀ ≤ 41`. Se puede enchufar cotas superiores porque la fórmula es creciente en ambas.
- **Mergesort (Ej 7–8):** con merge secuencial el paralelismo es solo `Θ(log n)`; el cuello es el merge en el span. *Variación:* paralelizar el merge partiendo por la mediana de una mitad y buscando su posición en la otra (búsqueda binaria) → span `Θ(log³ n)`; correctitud: regiones de escritura disjuntas.
- **Transpuesta por cuadrantes (Ej 6):** como la suma de matrices, pero el cuadrante `(i, j)` va al `(j, i)`: `W = Θ(n²)`, `S = Θ(log n)`. *Variación:* "in place" → los cuadrantes no diagonales se intercambian de a pares; hay que forkear el par como una tarea para no tener dos tareas escribiendo el mismo lugar.

### Trampas / confusiones típicas
- Leyes = cotas **inferiores** para todo scheduler; `T₁/P + T∞` = cota **superior** solo para greedy.
- Speedup (`T₁/T_P`, para un P) ≠ paralelismo (`T₁/T∞`, el techo).
- En el span, las llamadas paralelas cuentan **una vez** (`S(n/2)`, no `2S(n/2)`); el combinar entra con **su span**.
- `join` antes de `compute` serializa. Demorar los `join` lo más posible.
- "Greedy = óptimo": no; el óptimo es **un** greedy, pero un greedy cualquiera puede tardar casi el doble.
- Paralelizar duplicando trabajo (llamar dos veces lo mismo) no baja el span y sube el work.
- El modelo es idealizado: procesadores dedicados, un paso = una unidad, costo de fork/robo ignorado (p. 22).

### Conexiones con otros temas
- **Estructuras concurrentes / lock-free:** la deque de work stealing es lock-free con CAS en el top; el pool con una sola cola es un productor-consumidor con contención.
- **Mensajes (sección 6):** el worker pool de Go (fan-out/fan-in) es la versión con canales de "repartir tareas a workers"; el runtime de Go multiplexa goroutines sobre threads del SO (modelo M:N).
- **Exclusión mutua:** fork-join evita la sincronización diseñando tareas sobre datos disjuntos; la única sincronización es `join`.


---

## 9. LTS y lógicas temporales
> Teórica: `teoricas/segundo-parcial/09-LTS-logicas.pdf` · slides clave: pp. 1–3 (por qué modelar; deadlock, livelock, fairness como "preguntas de interés"), pp. 11–12 (LTS, ejemplo PHIL), pp. 14–24 (FSP: STOP, prefijo, recursión, alternativas, índices, guardas), pp. 26–34 (composición paralela: definición, interleaving, acciones compartidas, handshake, equivalencia), pp. 36–42 (no determinismo, ocultamiento/tau, minimización), pp. 43–47 (etiquetado, prefijado `{a,b}::`, recursos compartidos, bisimulación), pp. 48–55 (deadlock, BFS, filósofos, explosión de estados, soluciones: timeout, watchdog, romper simetría), p. 56 (puente con turnos ~ Peterson), pp. 57–59 (lógica modal, LTL: X, [], <>, U, W). Apunte de práctica `practicas/segundo-parcial/clase-07-apunte-logicas.pdf` (modelado paso a paso, LTL, safety/liveness, lazos, fair choice, CTL, bisimulación).

### La idea, como la dirías en voz alta
Para convencernos de que un programa concurrente anda, hasta ahora buscábamos trazas malas a mano; encontrar una prueba que está mal, pero no encontrarla no prueba nada. La propuesta es separar dos cosas: un **modelo** matemático de *todo* lo que el programa puede hacer (un LTS: estados y transiciones etiquetadas con acciones, donde el no determinismo representa al scheduler), y una **especificación** de lo que queremos que cumpla, escrita en una lógica temporal (LTL: "siempre", "eventualmente", "hasta"). Los sistemas se arman componiendo en paralelo LTS chicos: las acciones propias se intercalan (interleaving) y las compartidas sincronizan (las hacen juntos o no las hace nadie), y así un lock o un canal *bloquea* con solo no ofrecer una acción. Con eso, verificar es recorrer: una propiedad de *safety* ("nunca pasa algo malo", como exclusión mutua) se refuta con un camino finito hasta un estado malo; una de *liveness* ("algo bueno termina pasando", como no inanición) se refuta con un lazo infinito que evita lo bueno, y ahí entra la hipótesis de fairness sobre el scheduler. Las herramientas (LTSA/MTSA, SPIN, NuSMV) hacen exactamente esto de forma exhaustiva, con el costo de la explosión de estados.

### Conceptos que tenés que poder definir con tus palabras
- **LTS** — cuádrupla `(S, A, →, s0)`: estados, alfabeto de acciones, relación `→ ⊆ S × A × S`, estado inicial. Las etiquetas son interacciones con el entorno. **Lo que no está en el LTS no puede pasar.** Estados finitos (en FSP).
- **Acción τ (tau)** — cómputo interno, no observable desde afuera. En FSP aparece al ocultar acciones con `\{...}` (o al exponer solo algunas con `@{...}`). Permite minimizar el LTS preservando lo observable (slides 39–42).
- **Ejecución / traza** — ejecución: sucesión alternada de estados y acciones que empieza en `s0` y respeta `→`. Traza: lo que se observa (la secuencia de acciones en la teórica; en LTL, la secuencia de conjuntos de proposiciones que valen en cada estado).
- **No determinismo** — varias salidas desde un estado = el scheduler elige. `(x->P | x->Q)` es elección no determinística; **no** es equiprobable.
- **Composición paralela `M ∥ N`** — estados = pares, alfabeto = unión, inicial = par de iniciales. Acción propia de uno: avanza ese y el otro queda quieto (interleaving). Acción **compartida** (`∈ αM ∩ αN`): solo si los dos la ofrecen, y avanzan juntos (sincronización). Es simétrica y asociativa: con muchos componentes, una acción la hacen juntos todos los que la tienen en su alfabeto.
- **Interleaving** — el modelo de FSP no puede representar dos eventos simultáneos; paralelismo físico se modela como todos los órdenes posibles ("true concurrency" → redes de Petri).
- **Etiquetado `a:P` y prefijado `{a,b}::P`** — `a:P` renombra cada acción `x` de P a `a.x` (instancias distintas). `{a,b}::R` hace que R ofrezca `a.x` y `b.x` por cada `x`: un recurso compartido por `a` y `b`.
- **Deadlock (en el LTS)** — estado alcanzable sin transiciones salientes que no es una terminación correcta. El LTS no distingue deadlock de terminación: lo decidís vos. `STOP` es el proceso que no interactúa más.
- **Explosión de estados** — la composición puede tener hasta `S^C` estados (S por componente, C componentes). Mitigación: construir solo lo alcanzable, partial order reduction, abstraer.
- **LTL** — lógica modal sobre trazas infinitas: `X φ`/`○φ` (siguiente), `[]φ`/`□φ` (siempre), `<>φ`/`◇φ` (eventualmente), `φ U ψ` (φ hasta que ψ, y ψ llega), `φ W ψ` (awaits / weak until: `(φ U ψ) ∨ □φ`). Un LTS satisface φ si **todas** sus ejecuciones la satisfacen.
- **Safety vs liveness** — safety: si se viola, hay un *prefijo finito* que ya la refuta ("nunca pasa algo malo"). Liveness: ningún prefijo finito la refuta; el contraejemplo es una ejecución infinita ("algo bueno termina pasando").
- **Fair choice** — hipótesis sobre el scheduler: una ejecución es válida si, para cada estado que visita infinitas veces, toma infinitas veces cada una de sus transiciones salientes. Descarta lazos que ignoran para siempre una opción habilitada. No afecta safety.
- **CTL / bisimulación** — CTL cuantifica sobre caminos (`A`, `E`): puede decir "siempre es *posible* conseguir el lock" (`AG EF acquired`), que LTL no puede. Bisimulación: equivalencia que ve la ramificación (más fina que igualdad de trazas); bisimilares ⇒ mismas fórmulas LTL y CTL.

### Pseudocódigo que te pueden pedir

**1) Recurso compartido en FSP, con el nombre de quién hace la acción (slides 44–46)**
```
RESOURCE = (acquire -> release -> RESOURCE).
USER     = (acquire -> use -> release -> USER).

||RESOURCE_SHARE = (a:USER || b:USER || {a,b}::RESOURCE).
// a.acquire está en el alfabeto de a:USER y del recurso -> sincronizan esos dos, b no participa.
// Si los usuarios usaran el mismo nombre "acquire" sin prefijo, la acción sería compartida
// por los TRES y la harían juntos: ¡los dos entrarían a la vez! (apunte §1.2)
```

**2) Deadlock clásico y sus arreglos (slides 48, 53–55)**
```
P = (printer.get -> scanner.get -> copy -> printer.put -> scanner.put -> P).
Q = (scanner.get -> printer.get -> copy -> scanner.put -> printer.put -> Q).
||SYS = (p:P || q:Q || {p,q}::printer:RESOURCE || {p,q}::scanner:RESOURCE).
// BFS desde el inicial: p.printer.get, q.scanner.get -> estado sin salidas = deadlock.

// Arreglo 1 (timeout): GETSCANNER = (scanner.get -> ... | timeout -> printer.put -> P)\{timeout}.
//   el timeout es interno (tau): el proceso puede soltar lo que tiene.
// Arreglo 2 (watchdog / preemption): un proceso WATCHDOG = (abort -> WATCHDOG) que fuerza soltar.
// Arreglo 3 (romper simetría): filósofos pares toman left->right, impares right->left
//   (equivale a ordenar los recursos: no hay espera circular).
```

**3) Propiedades típicas en LTL (proposiciones sobre el estado; apunte §3, resumen §3.3)**
```
Exclusión mutua            □¬(critical1 ∧ critical2)                    safety
No inanición (thread i)    □(wait_i → ◇critical_i)                      liveness
Progreso / no deadlock     □((wait1 ∨ wait2) → ◇(critical1 ∨ critical2)) liveness
Entra infinitas veces      □◇critical_i                                 liveness
No entra sin permiso       ¬critical_i W acquired_i                     safety
Alternancia estricta       □(release_i → ○(¬critical_i W release_j))    safety
"Si pide infinitas veces, entra infinitas veces"   □◇request1 → □◇critical1
```
Contraejemplo de safety: un camino finito `s0 … s_malo`. Contraejemplo de liveness: un **lazo** `s0 s1 (s2 s3 s4)ω` cuya vuelta nunca pasa por lo bueno (un estado sin salidas cuenta como lazo de largo 1). Alcanza con buscar lazos porque el LTS es finito: una ejecución infinita que evita lo bueno repite algún estado.

### Cadena de repreguntas

**P:** ¿Para qué modelar un programa concurrente en vez de testearlo?
**R:** Porque los bugs dependen del interleaving y son difíciles de reproducir; un test que pasa no prueba nada (ese interleaving puede no haber ocurrido). Un LTS contiene *todas* las ejecuciones posibles, así que recorrerlo exhaustivamente sí prueba (o refuta con un contraejemplo concreto). Además da un vocabulario preciso para preguntas propias de concurrencia que la teórica lista: deadlock, livelock, interferencia, fairness, atomicidad (slide 3).

**P:** ¿Cómo modelás un programa con memoria compartida como LTS? Ej: dos threads que hacen `if (seat == 0) seat = id`.
**R:** Estado = foto con todo lo necesario para decidir el futuro: `(pc_p, pc_q, seat)`. Cada línea atómica es una transición; un `if` da dos salidas según el valor *en el estado*. Desde el inicial aplicás "cualquier thread no terminado ejecuta su próxima línea" hasta que no aparezcan estados nuevos (10 estados). Aparece `(p2, q2, 0)`: los dos vieron el asiento libre y los dos van a escribir (check-then-act). Lo que no influye en el futuro (variables que nadie lee, locales que no se usan) se saca; lo que lee o escribe algo compartido no se puede pegar a otra línea, porque en el medio puede meterse otro thread.

**P:** ¿Cómo funciona la composición paralela? ¿Por qué MAKERv2 ∥ USERv2 tiene 4 estados y no 9?
**R:** Reglas: acción propia → avanza solo el dueño; acción compartida → avanzan los dos juntos, y solo si los dos la ofrecen. `ready` y `used` son compartidas: USER no puede `use` antes de `ready`, MAKER no puede `make` de nuevo antes de `used`. El producto cartesiano tiene 3×3 = 9 pares, pero desde `(0,0)` solo se alcanzan 4; los otros 5 existen en el producto pero son inalcanzables ("la interacción restringe el comportamiento global", slide 31). Por eso se construye solo lo alcanzable, con BFS.

**P:** Modelás dos threads y un lock y te da que los dos entran juntos. ¿Qué pasó?
**R:** Usaste la misma acción `acquire` en T1, T2 y LOCK: es compartida por los tres, así que la regla de sincronización exige que la hagan juntos y desde `(N,N,libre)` se va a `(C,C,tomado)`. El modelo está mal, no el lock. La acción tiene que decir quién la hace: `acquire.i`/`release.i`, y el lock ofrece las de todos (en FSP: `a:USER || b:USER || {a,b}::RESOURCE`). Ahora `(C,N,tomado)` solo permite `release.1`: 3 estados, ninguno con los dos en C. El lock garantiza exclusión porque *bloquea* acciones de su alfabeto con solo no ofrecerlas.

**P:** Con `{a,b}::RESOURCE`, ¿qué garantiza que el mismo usuario que adquirió sea el que libera? (pregunta de la slide 45)
**R:** El recurso solo no lo garantiza: después de `a.acquire` ofrece tanto `a.release` como `b.release`. Lo garantiza la composición: `b.release` es compartida con `b:USER`, y b, que no adquirió, está parado esperando `b.acquire` (su protocolo es acquire→use→release), así que no ofrece `b.release` y la transición no ocurre. Es un buen ejemplo de que las propiedades son del sistema compuesto, no de una componente.

**P:** ¿Qué es un deadlock en un LTS y cómo lo encontrás?
**R:** Un estado alcanzable sin transiciones salientes que no corresponde a una terminación correcta (el LTS no los distingue: si todos los threads están en `fin` es terminación; si alguno quería seguir, deadlock). Se encuentra con BFS desde el inicial, que además da el camino **más corto** al deadlock (slide 49, costo lineal en las transiciones). Ejemplo printer/scanner: `p.printer.get`, `q.scanner.get` → cada uno tiene un recurso y espera el otro. Guía 7 ej. 2 es lo mismo con `a.lock()`/`b.lock()` en orden inverso.

**P:** ¿Cómo se rompe ese deadlock? ¿Alguna solución introduce otro problema?
**R:** Las de la teórica: (1) **orden / romper simetría** (todos piden en el mismo orden, o filósofos pares e impares al revés): elimina la espera circular; (2) **timeout** (soltar lo que tengo si no consigo lo otro, como acción interna τ); (3) **watchdog** que fuerza a soltar (preemption). El timeout (y el `tryLock` + soltar de la guía) cambia deadlock por posible **livelock**: un ciclo infinito en que p y q toman uno cada uno, se rinden, y repiten sin que ninguno haga `copy`. En el LTS ya no hay estado sin salidas, pero hay un lazo que evita el progreso. Bajo fair choice ese lazo es injusto si en algún estado de la vuelta estaba habilitada la transición que lleva al progreso y nunca se toma.

**P:** Escribime exclusión mutua y ausencia de inanición en LTL. ¿De qué tipo son?
**R:** `□¬(critical1 ∧ critical2)`: safety; si se viola, el momento es el primer estado con los dos en C, y el camino hasta ahí es el contraejemplo. `□(wait_i → ◇critical_i)`: liveness; ningún prefijo la refuta (el thread siempre "todavía podría" entrar), el contraejemplo es un lazo que pasa por `wait_i` y después nunca por `critical_i`. Las proposiciones van sobre estados (`critical_i` vale cuando `pc_i = C`); con proposiciones sobre acciones, "los dos están adentro" no vale en ninguna posición y hay que describir secuencias.

**P:** ¿Y "ausencia de deadlock"? ¿Es lo mismo que no inanición?
**R:** No. Ausencia de deadlock es progreso *global*: si alguien quiere entrar, *alguien* entra: `□((wait1 ∨ wait2) → ◇(critical1 ∨ critical2))`. No inanición es progreso *individual*: cada uno que quiere, entra. No inanición implica no deadlock, no al revés: el canal usado como lock no tiene deadlock pero la goroutine 1 puede quedar afuera para siempre. (Mismo par de nociones que lock-free vs wait-free, y que "STM sin deadlock pero con inanición".) Además, "estado sin salidas" se chequea directamente sobre el LTS; en LTL hay que cuidar la convención: una ejecución que termina se queda en el último estado para siempre (stuttering).

**P:** El canal con buffer 1 usado como lock, ¿cumple `□◇critical1`?
**R:** Sin hipótesis sobre el scheduler, no: el lazo `((N,N,vacío) (N,C,lleno))ω` deja que la goroutine 2 entre y salga para siempre. Es liveness, por eso el contraejemplo es infinito. Pero ese lazo supone que el scheduler, en `(N,N,vacío)`, elige *siempre* `in.2` aunque `in.1` está habilitada. Bajo **fair choice** eso no vale: el estado se visita infinitas veces, así que `in.1` se toma infinitas veces, y la propiedad vale. Regla práctica: bajo fair choice, `□◇p` vale sii toda **componente terminal** alcanzable (conjunto fuertemente conexo sin salidas) tiene algún estado con p; toda ejecución justa termina dando vueltas por una componente terminal entera.

**P:** ¿Fair choice arregla cualquier problema de liveness?
**R:** No. (1) No toca safety: un prefijo malo se puede continuar de forma justa. (2) No arregla estados sin salidas: si el thread 2 puede terminar en el protocolo de turnos estricto (`await turn == i`), se llega a `(W, fin, 2)`: el 1 espera un turno que nadie va a dar, no hay transición que "obligar". El contraejemplo es del protocolo, no del scheduler. Distinto es que el 2 *tarde* para siempre en `otras_cosas()` (lazo `trabaja2`): eso sí es injusto bajo fair choice. Para fair choice, tardar no es lo mismo que terminar. Y al revés: el protocolo de turnos (sin terminación) cumple `□(wait1 → ◇critical1)` incluso *sin* fair choice, porque obliga a alternar.

**P:** ¿Hay propiedades razonables que LTL no puede expresar?
**R:** Sí: "en todo momento todavía es *posible* que el thread consiga el lock". Dos modelos, M1 (los otros le ganan siempre) y M2 (además el dueño del lock puede morir y queda en D sin salida al lock) tienen las **mismas trazas** (`∅ω` y `∅ⁿ{acquired}ω`), así que satisfacen exactamente las mismas fórmulas LTL; pero M1 cumple la propiedad y M2 no. LTL ve ejecuciones de a una, no la ramificación. En CTL: `AG EF acquired`. Ojo: CTL no contiene a LTL (`◇□p` no se expresa en CTL); CTL* contiene a las dos. La equivalencia que sí distingue M1 de M2 es la **bisimulación**.

**P:** ¿Qué significa que dos LTS sean "equivalentes"? (slide 32: MAKERv2 ∥ USERv2 vs el LTS de 4 estados)
**R:** Depende de la equivalencia. Igualdad de trazas: mismo conjunto de secuencias observables. Bisimulación: cada paso de uno lo puede imitar el otro llegando a estados que siguen siendo bisimilares, y viceversa; ve la ramificación (M1/M2 tienen las mismas trazas pero no son bisimilares). Los 5 estados inalcanzables del producto no cambian nada: los dos LTS de la slide son equivalentes. Con τ: la minimización de LTSA junta estados que solo difieren en pasos internos (el `Debate` de 4 estados queda en uno con `talk`) preservando lo observable.

**P:** ¿El modelo de interleaving sirve para razonar sobre programas que corren en paralelo de verdad?
**R:** Para correctitud, en general sí: si cada acción es atómica, una ejecución paralela es equivalente a algún intercalado, y el LTS los tiene todos. Lo que no puede es representar dos eventos *simultáneos* (slide 29); para "true concurrency" están las redes de Petri. El precio de cubrir todos los intercalados es la **explosión de estados** (`S^C`); por eso las herramientas construyen el producto al vuelo, evitan explorar órdenes de acciones independientes que llevan al mismo estado (partial order reduction), o se verifica acotado (2, 3, 4 threads: si aparece contraejemplo es real, si no, no es prueba general).

**P:** ¿Cómo hace una herramienta para verificar una fórmula LTL?
**R:** Niega la fórmula (busca un contraejemplo), traduce `¬φ` a un autómata de Büchi usando las leyes de expansión (`◇φ ≡ φ ∨ ○◇φ`), recorre el producto LTS × autómata y busca un **lazo** que pase infinitas veces por un estado de aceptación. Refutar es barato (corta en el primer lazo), demostrar obliga a recorrer todo. Hay que fijarse dos convenciones de la herramienta: cómo trata los estados sin salida y si asume fair choice (apunte §3.9).

### Variaciones de problemas de la cursada
- **Turnos estrictos (apunte §3.6)**: `await (turn == i)`, al salir `turn = j`. Exclusión mutua vale (invariante: en C el thread i tiene `turn = i`). No inanición vale sin fair choice. *Variación:* si el otro puede terminar, se rompe la no inanición y fair choice no la arregla; si solo puede tardar indefinidamente, fair choice sí la arregla.
- **Guía 7 ej. 12 (Peterson con el turno mal puesto)**: `(y[i], s) = (true, i); await (!y[1-i] || s == i)`. Rompe exclusión mutua: th0 entra con `y[1] = F`, th1 pone `s = 1` y entra porque `s == 1` (camino `(nc,nc,F,F,1) → (w,nc,T,F,0) → (cs,nc,T,F,0) → (cs,w,T,T,1) → (cs,cs,T,T,1)`). Fair choice no ayuda (es safety). *Variación:* con el Peterson correcto (`s = 1-i`, cedo el turno al otro) vale la exclusión mutua; el puente con turnos de la slide 56 es la misma idea (flag por color + turno `bt` que se pasa al salir).
- **Canales Go (apunte §1.6 y Guía 7 ej. 3)**: canal con buffer 1 como lock = mismo LTS de 3 estados que el lock. *Variación:* sin buffer, enviar y recibir son una única acción compartida; si cada goroutine recibe recién después de enviar, nadie recibe → deadlock desde el inicio. En el ej. 3, `go {c2 <- 2; <-c1}` y `main {c1 <- 1; <-c2}` sin buffer se bloquean mutuamente; con `make(chan int, 1)` los envíos no bloquean y termina.
- **Guía 7 ej. 2 / ej. 10 (tryLock con backoff)**: `tryLock` + soltar elimina el deadlock pero aparece el lazo `(TRYING BACKOFF)ω`: `□(TRYING → ◇CRITICAL)` no vale; todo el LTS es una única componente terminal con CRITICAL, así que bajo fair choice pasa a valer. `□(BACKOFF → □¬CRITICAL)` no vale y fair choice no la cambia (safety).

### Trampas / confusiones típicas
- Usar la misma acción en dos threads que comparten un recurso: la composición los obliga a hacerla juntos. La acción dice quién la hace (`acquire.i`).
- El grupo de una acción (propia/compartida) lo decide el **alfabeto**, no el dibujo: una acción en el alfabeto de P que P nunca ofrece queda bloqueada para todos.
- Estado sin salidas ≠ siempre deadlock (puede ser terminación). Y deadlock ≠ inanición ≠ livelock: deadlock = estado sin salidas; livelock = lazo infinito sin progreso de nadie; inanición = lazo donde progresan otros pero no yo.
- `◇` y `□` incluyen la posición actual (`j ≥ i`). `p U q` exige que q llegue; `p W q` no.
- `◇¬free` ("alguna vez reservado") no es lo mismo que `◇□¬free` ("queda reservado para siempre").
- `□(p → ◇q)` vale trivialmente si p nunca vale (implicación con antecedente falso).
- Indexado: la slide de LTL numera posiciones desde 0 (`(h,0) ⊨ P`), el apunte desde 1. Da igual, pero no mezclar.
- Fair choice no arregla safety ni estados sin salidas.
- LTL no expresa "es posible que…" (ramificación); eso es CTL (`EF`).
- `○` es frágil al componer (stuttering): un paso de otro thread no cambia mis proposiciones. "Alterna entre tener y no tener el lock" se escribe con `◇`, no con `○` (Guía 7 ej. 9).

### Conexiones con otros temas
- **Exclusión mutua (sección 1)**: Peterson y compañía se verifican así: exclusión mutua = `□¬(critical0 ∧ critical1)` recorriendo estados alcanzables (invariante inductivo); no inanición = ausencia de lazos malos (con o sin fair choice). El "¿funciona con N procesos?" se responde acotando (verificar con 2, 3, 4) o con una prueba a mano.
- **Pasaje de mensajes / Go / actores**: la composición por acciones compartidas *es* la semántica de un canal sin buffer (rendezvous, CSP de Hoare); un canal con buffer es un LTS más (el buffer) que se compone. Modelar el canal sin buffer como lock muestra el deadlock inmediato.
- **STM (sección 5)**: "sin deadlock pero con inanición" se formaliza como: progreso global `□◇commit` vale, pero `□(empieza_T → ◇commit_T)` falla con un lazo en que las transacciones cortas commitean y T reintenta para siempre.


---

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


---

