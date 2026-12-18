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
