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
