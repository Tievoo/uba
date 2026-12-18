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
