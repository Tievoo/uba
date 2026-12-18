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
