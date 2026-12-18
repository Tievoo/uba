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
