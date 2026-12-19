## 6. Mensajes y canales (Go)
> Teórica 07-mensajes.pdf

### 6.1 Motivación: sacar la memoria compartida
Todo lo anterior (semáforos, monitores, lock-free, STM) comunica threads **compartiendo memoria**, y los problemas salen de interleavings que rompen invariantes. La alternativa: **eliminar la memoria compartida**. Cada proceso tiene estado privado y se comunica mandando valores.

- **Mensajes**: mecanismo de sincronización que permite enviar y recibir datos a través de canales de comunicación.
- Operaciones sobre un canal `c`: `c.send(v)` y `v = c.receive()`.
- Un canal hace dos cosas a la vez: **transporta un dato** y **sincroniza**.

Ejemplo guía: P3 necesita los resultados de P1 y P2. Sin memoria compartida, P1 y P2 le *mandan* sus resultados.

### 6.2 Sincrónico vs asincrónico
¿Son bloqueantes? Depende del modelo. El `receive` siempre bloquea si no hay dato; la diferencia está en el **send**:

| | Asincrónica | Sincrónica (rendezvous) |
|---|---|---|
| `send` | el mensaje queda en el canal y el emisor sigue | bloquea hasta que el receptor recibe |
| Canal visto como | buffer (en teoría **no acotado**; en la práctica acotado) | sin buffer: el dato pasa de mano en mano |
| Qué sé cuando vuelve el send | nada | que el otro **ya recibió** |

- **Canal**: medio de comunicación entre procesos para intercambiar mensajes; lo tratamos como TAD ignorando la implementación.

### 6.3 Identificación de procesos
¿Cómo se nombra origen y destino?
- **Simétrica directa**: A envía a B y recibe de B (cada uno nombra al otro).
- **Asimétrica directa**: A envía a B, pero recibe "de cualquiera".
- **Indirecta**: los canales no están preasignados; se declaran al principio o durante la ejecución.

En la materia: **identificación indirecta**, canales como variables que se pasan a los procesos al crearlos. Los canales son **ciudadanos de primera clase**: se pasan por parámetro, se guardan en estructuras y **se envían por otros canales**. En general, comunicación asincrónica (Go ofrece ambas).

### 6.4 Go
- Google, 2009 (Griesemer, Pike, Thompson). Compilado, tipado estático, GC.
- Concurrencia **nativa**: goroutines y canales son primitivas del lenguaje. Inspirado en **CSP** (Hoare).
- Lema: *"Don't communicate by sharing memory; share memory by communicating."* (Pike)
- Sintaxis mínima: `:=` declara con inferencia; el único bucle es `for` (`for {}` = while true); sin paréntesis en `if`/`for`.

**Goroutines.** `go f()` lanza `f` concurrentemente. Son muy livianas (pocos KB): el runtime las multiplexa sobre pocos threads del SO (similar a Project Loom). Cuando `main` termina, el programa termina: si no sincronizamos, las goroutines mueren sin correr.

**Canales.**
```go
c := make(chan int)      // sincrónico (= make(chan int, 0))
c := make(chan int, 2)   // con buffer de capacidad 2
c <- v                   // send
v := <-c                 // receive
```
- **Sin buffer** = rendezvous: send y receive se bloquean mutuamente hasta encontrarse.
- **Con buffer n**: asincrónico **hasta llenar**; con el buffer lleno el send bloquea, y al recibir se libera un lugar (en orden FIFO). Receive de canal vacío bloquea.
- Send o receive sobre un canal `nil` **bloquea para siempre**.
- En términos de la teoría: sincrónico ≈ rendezvous; bufferizado ≈ asincrónico con buffer **acotado**. Es decir, conserva *backpressure*: un productor rápido termina frenado.

**`select`.**
```go
select {
case v := <-c1:   ...            // recibir
case c2 <- x:     ...            // ¡también enviar!
case <-time.After(3 * time.Second): ...   // timeout
}
```
- Espera sobre varias operaciones de canal y ejecuta **exactamente una**. Si hay varias listas elige **uniformemente al azar** (no hay prioridad por orden de escritura).
- Si ninguna está lista bloquea; con `default` nunca bloquea. `select {}` bloquea para siempre.
- Truco de guarda: como un `case` sobre un canal `nil` nunca está listo, poner el canal en `nil` "apaga" ese caso (= "este pedido no lo acepto ahora"). (La técnica con `nil` está en la guía oral/práctica; la slide da el `if p == 0` explícito.)

### 6.5 Mensajes con estructura: canal de respuesta
Como el canal es de primera clase, el pedido puede llevar **por dónde contestar**:
```go
type Req struct { X int; Reply chan int }
func Srv(c chan Req)     { req := <-c; req.Reply <- f(req.X) }
func Cliente(c chan Req) { req := Req{5, make(chan int)}; c <- req; y := <-req.Reply }
```
Es la forma estándar de hablar con un servicio en Go: la respuesta le llega **a quien la pidió**.

### 6.6 El ejemplo P1, P2, P3 y sus trampas
- Con un canal por proceso y canales sincrónicos, P3 hace `r1 := <-c1; r2 := <-c2` y funciona.
- Si P3 además les **manda** X e Y por el mismo canal (`c1 <- X`, luego `<-c1`):
  - **Sincrónico**: funciona, cada send de P3 se tiene que encontrar con un receive de otro; P3 no puede leer su propio mensaje.
  - **Con buffer 1**: se rompe. Si P1 no llegó a su receive, P3 lee en `r1` el X que acaba de mandar.
- **Solución: un canal por dirección** (pedidos hacia el servidor, respuestas hacia el cliente).
- Orden de las operaciones: `c1<-X; c2<-Y; r1:=<-c3; r2:=<-c4` aprovecha la concurrencia; `c1<-X; r1:=<-c3; c2<-Y; ...` **serializa** P1 y P2.

### 6.7 Generador de números y múltiples clientes
- A recibe `n` y genera `n` aleatorios. Para atender pedidos concurrentemente: un loop que recibe el pedido y lanza **una goroutine por pedido**.
- Si todos los clientes comparten el canal de respuestas, las respuestas de uno pueden llegarle a otro. Mientras todos pidan lo mismo no importa; si cada uno pide un tope distinto, sí.
- Solución: **el canal viaja en el mensaje** (`Request{N, M, Reply}`). Según el protocolo, lo propone el cliente o lo elige el servidor.

### 6.8 Semáforo con canales
Dos formas:
1. **Directa**: el semáforo *es* un canal con buffer. Invariante: cantidad de mensajes en el canal = permisos. Acquire = recibir un token; release = devolverlo.
2. **Con interfaz**: una goroutine *es* el semáforo y tiene canales para acquire y release. Solo toma pedidos de acquire cuando hay permisos.

```go
func NewSem(n int) (acq, rel chan struct{}) {
    a, r := make(chan struct{}), make(chan struct{})
    go func(p int) {
        for {
            if p == 0 {
                <-r; p = 1              // sin permisos: solo puede llegar un release
            } else {
                select {
                case <-a: p--           // se satisface un acquire
                case <-r: p++           // se satisface un release
                }
            }
        }
    }(n)
    return a, r
}
// uso: acq <- struct{}{}  ...SC...  rel <- struct{}{}
```
- Desde el cliente, acquire y release **son ambos send**. Lo que bloquea al que hace acquire es que el servidor no le recibe.
- El `select` ofrece las dos operaciones a la vez: elección **no determinista**.
- Esta versión anda con canales **sin buffer**: el estado vive en la goroutine, no en el buffer.

### 6.9 Servidor con estado
Generalización: una goroutine en loop infinito que es dueña de un estado privado y atiende **un mensaje por vez** es un objeto compartido (el "monitor" del mundo de mensajes). La exclusión mutua sale gratis porque el servidor es secuencial.
```go
type Put struct{ F float64 }
type Get struct{ F float64; Reply chan float64 }
func Cuenta(in chan Op) {
    bal := 0.0
    for {
        switch op := (<-in).(type) {
        case Put: bal += op.F                    // fire and forget
        case Get: bal -= op.F; op.Reply <- bal   // permite saldo negativo
        }
    }
}
```
Ojo: si una operación tiene que *esperar* (ej. un `Get` hasta que haya saldo), el servidor no puede bloquearse esperando: el `Put` que lo destrabaría llega por el mismo canal. Hay que guardar el pedido pendiente y contestarlo después (guía oral).

### 6.10 Filósofos comensales (Ben-Ari)
Solución naive: **una goroutine por tenedor** que alterna `forks <- x` / `<-forks`. Cada filósofo hace `<-izq; <-der; comer; izq <- x; der <- x`.
- Tiene **deadlock**: si los cinco toman el izquierdo, todos esperan el derecho. Sacar la memoria compartida **no elimina la espera circular**.
- Arreglos de la slide: romper la simetría (uno invierte el orden), un semáforo implementado con mensajes, o un thread que gestione los tenedores.

Notas: Go **no** es pasaje de mensajes puro, se puede compartir memoria; en la práctica se combinan canales con locks.

### 6.11 Álgebras de procesos
Modelos matemáticos donde un sistema concurrente es un **término de un álgebra** y su comportamiento son las interacciones (eventos) con el entorno. Permiten especificar, refinar y razonar formalmente. Típicamente modelan mensajes (una variable compartida se puede ver como un thread que atiende pedidos).

| Álgebra | Autor | Sincronización |
|---|---|---|
| **CSP** | Hoare | etiquetas a las que deben llegar **dos o más** threads (influye en Go) |
| **CCS** | Milner | etiquetas estrictamente **de a pares** (emisor y receptor) |
| **π-cálculo** | Milner, Parrow, Walker | sobre CCS; los **nombres se pueden enviar** por otros nombres → topología dinámica |

Sintaxis del π-cálculo: `P ::= x⟨y⟩.P | x(y).P | P|Q | (νx)P | !P | 0` (salida, entrada, paralelo, nombre nuevo, replicación = servidor eterno, nada).

Pedido con canal de respuesta: `CLIENTE = (νa) x⟨a⟩.a(z).p⟨z⟩.0`, `SERVIDOR = !x(a).a⟨v⟩.0`. Es exactamente el `Reply chan int` de Go. **Movilidad**: los nombres viajan en los mensajes y la topología cambia en ejecución (a diferencia de CSP).

### Para llevarse
- Sincrónico/asincrónico es una propiedad del **send**; el receive bloquea siempre que no haya dato. El buffer de Go es acotado: asincrónico solo hasta llenarse.
- `select` elige **al azar** entre los casos listos y puede tanto recibir como enviar; un canal `nil` apaga un caso.
- Patrones centrales: **canal de respuesta en el mensaje**, **un canal por dirección**, **servidor con estado** (exclusión mutua gratis).
- Sin memoria compartida **sigue habiendo deadlock** (filósofos con goroutines-tenedor, sends cruzados).
- CSP → CCS → π-cálculo: el π agrega movilidad de nombres, que es lo que hace Go al mandar canales por canales.

---

## 7. Modelo de actores (Erlang)
> Teórica 08-actores.pdf

### 7.1 Qué es un actor
**Actor**: entidad computacional básica que interactúa intercambiando mensajes; funciona como un objeto con su propio hilo de ejecución. Cuando recibe un mensaje puede:
- enviar un número finito de mensajes a otros actores,
- crear un número finito de actores nuevos,
- recibir selectivamente el mensaje y **designar el comportamiento para el próximo**.

No hay secuencia fija: las acciones pueden ejecutarse en paralelo. Cada actor es un bucle *tomar mensaje → computar → enviar / crear / cambiar comportamiento*. El único canal de interacción son los mensajes; no hay estado compartido.

**Granularidad**: en el modelo teórico todo es actor (hasta enteros y cadenas); en la práctica un actor es un componente más grande que un tipo primitivo pero chico para mantener la simplicidad.

### 7.2 Comunicación asíncrona y propiedades del envío
- **Comunicación directa**: A1 le manda a A2 si conoce su **dirección**.
- **Procesamiento asíncrono**: A2 procesa en su propio hilo.
- **Mailbox (buzón)**: buffer asociado a **cada** actor; A1 deja el mensaje al final del buzón de A2, y A2 lo procesa cuando está listo.

Propiedades del envío:
- **No bloqueante**: el emisor sigue de inmediato.
- **Sin acuse ni señal de falla**: si el destinatario no existe o murió, el mensaje se descarta en silencio.
- **A lo sumo una vez**: ni reintentos ni duplicados.
- **Orden**: FIFO por par emisor-receptor; entre emisores distintos, sin garantía.

### 7.3 Estado y concurrencia
- **Actor como FSM**: al cambiar de estado cambia su *message handler* para los próximos mensajes.
- **Aislamiento**: no comparte su estado con nadie.
- **Concurrencia libre de locks**: procesa **un mensaje por vez** sobre su estado aislado, así que no hacen falta locks (cada mensaje es una sección crítica natural).

| | Memoria compartida | Mensajes | Actores |
|---|---|---|---|
| Estado | compartido entre todos | privado; viaja copiado por el canal | aislado: solo el actor lo toca |
| Sincronización | locks, monitores, condiciones | bloqueos del canal, `select` | ninguna: un mensaje por vez |
| Recepción | cualquiera lee lo compartido | FIFO: llega lo que llega | **selectiva**: el actor elige qué procesar |
| Riesgos | carreras, incoherencias, deadlocks | deadlocks por esperas cruzadas | deadlocks por esperas cruzadas |

El mismo modelo anda igual dentro de una máquina y entre máquinas: por eso se usa en sistemas distribuidos.

### 7.4 Erlang: el lenguaje (lo mínimo)
- Ericsson, años 80, telefonía. Objetivo: alta concurrencia y **tolerancia a fallos**, 24/7. Inspirado en Lisp y Prolog. VM **BEAM** con scheduler propio. Open source desde 1998. No fue diseñado para actores, pero encaja (WhatsApp).
- Tipos: enteros de precisión arbitraria (`2#1010`, bignums), flotantes, **átomos** (constantes que se representan a sí mismas, como un enum; `true`/`false` son átomos), **tuplas** (`{persona, 'Juan'}`; si el primer elemento es un átomo es un **tag**, convención para distinguir tipos de datos), listas (`[H|T]`, `++`, `--`), cadenas = listas de enteros.
- Comparación: `==` sin tipo (`1 == 1.0` es true), `=:=` con tipo.
- **Variables**: empiezan con mayúscula, **asignación única**, locales a la función, sin globales; tipado dinámico. Pasaje por valor.
- **Pattern matching** (`=`): liga variables o falla sin ligar nada; se usa para asignar, controlar flujo y desarmar estructuras. `_` matchea cualquier cosa sin ligar.
- Funciones: cláusulas separadas por `;` y terminadas en `.`; se prueban en orden. **Guardas** `when` antes de `->`.
- Módulos (`-module`, `-export([f/1])`), `case ... of ... end`, `if` (limitado), alto orden (`apply/3`).

### 7.5 Las tres primitivas de actores en Erlang
| Modelo de actores | Erlang |
|---|---|
| Enviar | `Pid ! Msg`: asíncrono, sin acuses ni señales de falla |
| Crear | `spawn(Mod, Fun, Args)`: devuelve el **Pid** |
| Recibir y elegir el próximo comportamiento | `receive` con patrones; el próximo comportamiento se fija por **recursión** |

**Direcciones.** Cada actor tiene una identidad que **no se puede falsificar**; se copia y viaja dentro de los mensajes, así que la topología se arma en ejecución. `self()` da la propia; `register(Alias, Pid)` publica un nombre para servicios bien conocidos.

**Envío.** El mensaje se **copia** al buzón del receptor; se almacenan en orden de entrega; FIFO por par. El buzón es un **buffer dinámico sin cota fija** (el envío nunca bloquea: no hay backpressure). El envío nunca falla: si el receptor no existe, se descarta. Excepción: mandar a un **alias** no registrado da `badarg`. `Pid ! Msg` devuelve `Msg`, así que `P3 ! P2 ! P1 ! M` manda a los tres.

**Creación.** `spawn` nunca falla: si la función no existe, el proceso se crea, se devuelve su Pid, y muere con error. Un proceso termina normalmente cuando no le queda código, o anormalmente por un error.

### 7.6 Recepción selectiva
```erlang
receive
  {reset, Board} -> reset(Board);
  _Other         -> {error, unknown_msg}
end
```
- Se recorre el buzón **en orden de llegada**; cada mensaje se prueba contra los patrones.
- El primero que matchee alguna cláusula se consume, se ligan las variables y se ejecuta el cuerpo.
- Los que no matchean **quedan en el buzón** y se sigue con los siguientes. Si ninguno matchea, bloquea.
- Sirve para: tolerar desorden entre emisores, esperar una respuesta específica, ignorar mensajes que no interesan *por ahora*.
- No hay prioridad por cláusula: gana **el mensaje más viejo que matchee algo**.
- **Recepción no selectiva**: ligar a una variable (`Msg ->`) procesa el primero que haya.
- Ojo: lo que nunca matchea se acumula en el buzón para siempre; por eso la cláusula `_Other`.

**Timeouts**: `receive ... after T -> ... end` (T en ms) ejecuta el `after` si en ese lapso no llegó nada que matchee. Con esto salen `sleep(T)` y `send_after(T, Pid, Msg)`.

### 7.7 Request-reply y movilidad
El envío es unidireccional; para preguntar:
- el pedido lleva la identidad del emisor: `{self(), pregunta}`;
- el servidor responde a esa identidad y el emisor se bloquea esperando;
- un **tag de correlación** distingue la respuesta del resto del buzón;
- problema: si la respuesta nunca llega, el emisor espera para siempre (se detecta con timeout).

```erlang
go() -> Pid = spawn(echo3, loop, []),
        Pid ! {self(), hello},
        receive {Pid, Msg} -> io:format("~w~n", [Msg]) end,   % Pid ya ligado: tag
        Pid ! stop.
loop() -> receive
            {From, Msg} -> From ! {self(), Msg}, loop();
            stop        -> true
          end.
```
**Movilidad**: A manda su Pid a B, B se lo pasa a C, y C le escribe a A. Es la misma idea del π-cálculo y del canal de respuesta de Go.

**Patrón común**: crear el proceso, registrar el alias, inicializar el estado (argumentos del spawn) y un loop de recepción-evaluación que recibe, maneja, actualiza el estado y se llama recursivamente con el nuevo estado.

### 7.8 Ejemplos: contador y semáforo
```erlang
loop(Val) -> receive
               increment      -> loop(Val + 1);           % fire and forget
               {From, value}  -> From ! Val, loop(Val);
               stop           -> true                     % sin recursión: termina
             end.
```
La versión "funcional" (`counter2`) registra `counter` y hace que `inc()` y `value()` sean request-reply (`counter ! {self(), increment}, receive Val -> Val end`).

**El actor como FSM**: cada estado es el comportamiento para el próximo mensaje; el estado vive en los argumentos del loop y cambiar de estado es llamar a otra función.
```erlang
new()      -> spawn(fun() -> free() end).
acquire(S) -> S ! {acquire, self()}, receive _ -> true end.
release(S) -> S ! release.
free() -> receive {acquire, From} -> From ! true, busy() end.
busy() -> receive release         -> free()             end.
```
En `busy()` los `{acquire, _}` **no matchean y quedan en el buzón**: la recepción selectiva hace de cola de espera del semáforo. Cuando vuelve a `free()`, toma el más viejo.

Detalle fino (guía oral): el `receive _ -> true` del cliente acepta *cualquier* mensaje, así que podría tomar un mensaje ajeno como si fuera el permiso. Lo correcto es responder con tag (`From ! {self(), ok}`) y hacer `receive {S, ok} -> true end`. Lo mismo vale para `receive Val -> Val` del contador.

Variación con N permisos: `sem(N) -> receive {acquire, From} when N > 0 -> ..., sem(N-1); release -> sem(N+1) end.` La guarda es el análogo del canal `nil` de Go.

### 7.9 Go vs Erlang
| | Canales Go | Actores Erlang |
|---|---|---|
| Dirección | canal **anónimo**, cualquiera que lo tenga envía y recibe | Pid **ligado a una identidad**: muchos envían, solo el dueño lee |
| Sincronía | sincrónico o con buffer acotado | solo asíncrono, buzón no acotado |
| Recepción | FIFO por canal; `select` al azar entre canales | selectiva por **contenido**, en orden de llegada |
| Falla | canal cerrado: `panic` al enviar; `nil`: bloquea | Pid muerto: descarte silencioso |
| Memoria | se puede compartir | el mensaje se copia, nada compartido |

"Escuchar dos tipos de mensajes": en Go elegís entre **orden** (un canal con type switch) o **selectividad por canal** (dos canales + `select`, perdés el orden). Un `receive` de Erlang te da las dos cosas, con el costo de que lo que no matchea se acumula.

Tolerancia a fallos (fuera de las slides): links, monitors, supervisores de OTP y "let it crash". Las slides solo dicen que era el objetivo de diseño.

### Para llevarse
- Actor = estado aislado + dirección + buzón; ante un mensaje: enviar, crear, elegir el próximo comportamiento. Todo eso en Erlang es `!`, `spawn`, `receive` + recursión.
- Envío asíncrono, sin acuse, a lo sumo una vez, FIFO solo por par emisor-receptor, buzón no acotado.
- Recepción selectiva: el mensaje más viejo que matchee; lo demás queda en el buzón (y sirve de cola de espera).
- Un mensaje por vez ⇒ sin locks, pero **sí** hay deadlock por esperas cruzadas.
- Request-reply = `self()` en el mensaje + tag de correlación + `after` para no colgarse.

---

## 8. Paralelismo: fork-join, work/span, scheduling
> Teórica 10-paralelismo.pdf

### 8.1 Motivación: threads vs pool
Cambia la pregunta: ya no es "cómo no romper un recurso compartido" sino "cómo terminar **más rápido** un cálculo usando P procesadores".

Ejemplo: `C = A · B`. Idea directa: un thread por cada `c_ij` (n² threads). Es altamente paralelo y sin sincronización, pero:
- cada thread ocupa memoria (stack, bookkeeping) y crearlo, planificarlo y destruirlo cuesta; para threads del SO es ineficiente (los virtuales de Go/Loom son otra historia).
- **Pool de threads**: threads de larga vida; cada worker espera una tarea (unidad corta de trabajo), la ejecuta y busca la próxima. Bonus: aísla al programador de la plataforma (la cantidad de threads se calibra por máquina).

En Java, `ExecutorService`:
- `ThreadPoolExecutor`: **una única cola** de tareas → contención.
- `ForkJoinPool`: **una cola por worker** + work stealing.

### 8.2 API fork-join
- `RecursiveTask<T>`: devuelve valor. `RecursiveAction`: solo efectos.
- `task.fork()`: corre la tarea (eventualmente) en el pool.
- `task.join()`: espera y da el resultado (el worker puede tomar otra tarea mientras tanto).
- `task.compute()`: hace el trabajo en el propio worker.

**Suma de matrices**: partir en 4 cuadrantes (con `split()`, que apunta a la misma memoria) hasta un `THRESHOLD`; `fork` de las 4 y después `join` de las 4. **Demorar los `join` lo más posible.** Escriben en la matriz de salida, así que son `RecursiveAction`.

**Producto de matrices**: cada cuadrante de C es suma de dos productos:
`C = [A00·B00 A00·B01; A10·B00 A10·B01] + [A01·B10 A01·B11; A11·B10 A11·B11]`.
Se lanzan 8 productos de n/2 a dos matrices auxiliares (`term[0]`, `term[1]`), join de todos, y después la **suma paralela** de los dos términos.

**Fibonacci**:
```java
protected Integer compute() {
    if (arg > 1) {
        FibTask right = new FibTask(arg - 1);
        right.fork();                               // una rama al pool
        FibTask left = new FibTask(arg - 2);
        return left.compute() + right.join();       // la otra la hago yo; join al final
    } else return arg;
}
```
Fork de una rama, compute de la otra, join después. Nota de la slide: el libro hace primero el `join` (al revés de lo que explica). Con `right.join() + left.compute()`, Java evalúa de izquierda a derecha: esperás la rama forkeada antes de arrancar la otra y **serializás**.

### 8.3 DAG de cómputo
Para analizar la capacidad de paralelización se abstrae de las instrucciones: el cómputo se divide en **pasos** y solo importan predecesores y sucesores según `fork`, `join` y `compute`.
- **DAG**: cada nodo es un paso.
- Un paso con `fork()` o `compute()` tiene **dos aristas de salida**: al siguiente paso de su tarea y al primero de la tarea invocada.
- Con `compute()`: arista del último paso de la invocada al siguiente paso del invocante.
- Con `fork()` de t′ en t: hay en t un paso con `join()` de t′, y el último paso de t′ apunta a ese paso.
- Es acíclico porque las aristas van siempre hacia adelante en el tiempo.
- **Camino crítico**: el camino más largo desde el paso inicial; la cadena de pasos interdependientes que da una cota mínima a la ejecución. En `fib(4)` tiene **8 nodos**.

### 8.4 Métricas
- **Latencia `T_P`**: tiempo mínimo (en pasos) con P procesadores.
- **Work `T₁`**: pasos con un procesador = total de pasos del programa.
- **Span `T∞`**: pasos con infinitos procesadores = largo del camino crítico (cada paso corre apenas terminan sus predecesores).

Cotas:
- **Ley del work**: `T_P ≥ T₁/P` (no se puede repartir mejor que perfecto).
- **Ley del span**: `T_P ≥ T∞` (no se pueden romper dependencias).
- **Speedup** (aceleración) `T₁/T_P`; lineal si `∈ Θ(P)`.
- **Paralelismo** `T₁/T∞`: el speedup **máximo** alcanzable; mide cuántas tareas hay disponibles en promedio y ayuda a elegir P.

Al plantear recurrencias: en el **span** las llamadas paralelas cuentan **una vez**, y lo que se combina después entra con **su span**, no su work.

| | Work | Span | Paralelismo |
|---|---|---|---|
| Suma matrices | `A₁(n) = 4A₁(n/2) + Θ(1) = Θ(n²)` | `A∞(n) = A∞(n/2) + Θ(1) = Θ(log n)` | `Θ(n²/log n)` |
| Producto matrices | `M₁(n) = 8M₁(n/2) + Θ(n²) = Θ(n³)` | `M∞(n) = M∞(n/2) + Θ(log n) = Θ(log² n)` | `Θ(n³/log² n)` (n = 1000 → ~10⁷ procesadores) |
| Fibonacci (guía oral) | `Θ(φⁿ)` | `Θ(n)` | — |

### 8.5 Estimar T_P: scheduler greedy
El análisis está **fuertemente idealizado**: siempre hay procesador, procesadores dedicados y en cantidad fija, un paso de ejecución completa un paso del DAG. En la realidad hay tareas → threads → procesadores.

**Scheduler greedy**: en cada paso de ejecución toma hasta P pasos **listos** (predecesores ya hechos) y los ejecuta. Cómo elige no da igual, pero los teoremas valen para cualquier elección.

**Teorema (cota)**: con greedy, `T_P* ≤ T₁/P + T∞`.
Idea: los pasos de ejecución son **completos** (había ≥ P listos) o **incompletos** (< P, y por ser greedy se ejecutan todos).
- Completos ≤ `T₁/P`: cada uno consume P nodos de los T₁.
- Incompletos ≤ `T∞`: en uno incompleto se ejecuta el primer nodo de cada camino crítico de lo que falta (está listo, si no el camino sería más largo), así que el span restante baja en 1.

**Teorema (2-aproximación)**: `T_P* ≤ 2·T_P`. Porque el óptimo cumple `T_P ≥ máx(T₁/P, T∞)` y `T₁/P + T∞ ≤ 2·máx(T₁/P, T∞)`. La demo no compara con el óptimo directamente, sino con la cota inferior que cualquier scheduler respeta.

**Suboptimalidad**: el óptimo **también es greedy** (el que elige mejor). Ejemplo con P = 2 y pasos `A1 → A2`, `B`, `C`: `{B,C},{A1},{A2}` tarda 3; `{A1,B},{A2,C}` tarda 2. Ninguna elección greedy pasa de `4/2 + 2 = 4`.

Lectura práctica (guía oral): si `P ≪ T₁/T∞` domina `T₁/P` y el speedup es casi lineal; si `P ≫ T₁/T∞` domina el span y sumar procesadores no sirve.

### 8.6 Distribución de trabajo: stealing y dealing
¿Cómo se balancea la carga entre workers?
- **Work dealing**: los sobrecargados le pasan tareas a los menos cargados (¿cuándo y a quién?).
- **Work stealing**: el que se queda sin tareas le roba a otro. Elegir a quién es más sencillo.

**Pool con work stealing**:
- Cada worker tiene una **deque** propia. Del lado *bottom*: `pushBottom()` y `popBottom()` (LIFO). Nunca se encola por el *top*.
- Al inicio, todas vacías; a un worker se le da la tarea inicial. `fork()` hace `pushBottom()` en la deque propia.
- Un worker sin tareas se vuelve **ladrón**: elige una **víctima al azar** y le roba la tarea **más vieja** con `popTop()`. Si está vacía, prueba otra.
- Antes de robar hace `Thread.yield()`: cede el procesador a algún thread que tenga tarea pero no procesador.
- El dueño trabaja con tareas nuevas, probablemente calientes en caché; el ladrón con viejas. **Extremos distintos → poca contención.**

```java
public void run() {
    int me = ThreadID.get();
    RecursiveAction task = queue[me].popBottom();
    while (true) {
        while (task != null) { task.compute(); task = queue[me].popBottom(); }  // propio
        while (task == null) {                                                 // ajeno
            Thread.yield();
            int victim = ThreadLocalRandom.current().nextInt(queue.length);
            if (!queue[victim].isEmpty()) task = queue[victim].popTop();
        }
    }
}   // corre para siempre; para terminar: barrera de terminación
```
Implementación: solo el dueño hace push/popBottom, sin contención. Los ladrones compiten en `popTop()`: **top lock-free con CAS**; si pierde contra otro ladrón (o está vacía) devuelve `null` y el perdedor **no espera**, prueba otra víctima. Cuando queda **un solo elemento**, `popBottom` también usa CAS porque ahí el dueño compite con los ladrones. Idealmente la deque es linealizable (el libro da versiones acotada y no acotada).

**Work dealing**: cada thread rebalancea con probabilidad `1/(s+1)` (s = tamaño de su deque: más probable cuanto menos trabajo tiene); elige un socio al azar, toma los locks de las dos colas **en orden de thread ID** (sin deadlock) y si la diferencia supera un umbral iguala cargas. Ventajas: mueve muchas tareas por intercambio (con stealing, si uno concentra todo, los ladrones se llevan de a una y compiten por su deque) y, con tareas parejas, la carga esperada de cada deque queda cerca del promedio.

### 8.7 Paralelismo de datos
Misma tarea sobre un conjunto grande de datos: se reparten los **datos** y varios threads corren el mismo código (≠ repartir tareas distintas). Dos técnicas: MapReduce y streams.

**MapReduce**:
1. Dividir la entrada en fragmentos independientes.
2. Cada fragmento es una tarea **mapper** que produce pares (clave, valor).
3. **Grouping** por clave: para cada k, la lista de sus valores.
4. Cada lista es una tarea **reducer** que produce `output_k`.
5. Mapa de salida (clave, output).

El framework coordina las fases; mappers y reducers son `RecursiveTask` de un pool fork-join; el usuario solo escribe dos funciones (vía `Supplier`s). `call()` forkea los mappers, hace join + grouping, forkea los reducers y junta. Todo el paralelismo lo da el `ForkJoinPool` (con work stealing) y las **garantías de memoria de `join()`**.
- **WordCount**: mapper cuenta palabras de su fragmento (`map.merge(word, 1L, +)`), reducer suma.
- **KMeans**: mapper asigna cada punto al centro más cercano; reducer calcula el baricentro de cada cluster; se itera hasta que los centros se muevan menos de ε (centros iniciales por método de Forgy).

**Streams** (Java): pipeline de valores desde una fuente (posiblemente no acotada) hacia un destino.
- Transformaciones **funcionales** (no mutan, devuelven nuevos): sin estado mutable compartido no hay carreras.
- Intermedias (`map`, `filter`, `flatMap`) son **lazy**; una operación terminal (`collect`, `reduce`, `forEach`) dispara el cómputo y permite fusionar en un solo recorrido. La terminal consume el stream.
- `parallelStream()`: el runtime parte en substreams, opera en paralelo y combina con `ForkJoinPool`. Control fino con `Spliterator`. Paralelizar cuesta: con pocos elementos gana el secuencial.
- Si las operaciones no son asociativas/conmutativas, el resultado puede cambiar entre corridas; el orden de `forEach` también.
- Lambda **interferente**: modifica la fuente (`ConcurrentModificationException`). Lambda **stateful**: depende del entorno (`target.add(s)` en paralelo → carrera). Las lambdas deben tener **transparencia referencial**.
- KMeans con streams: `groupingByConcurrent` para agrupar y `parallelStream().reduce(Point::plus)` para el baricentro.

### Para llevarse
- Pool de threads + tareas; `ForkJoinPool` con una deque por worker. Fork una rama, compute la otra, **join al final**.
- Work `T₁` = nodos del DAG; span `T∞` = camino crítico; paralelismo `T₁/T∞` = techo del speedup.
- Leyes (inferiores, para todo scheduler): `T_P ≥ T₁/P`, `T_P ≥ T∞`. Greedy (superior): `T_P ≤ T₁/P + T∞` ⇒ a lo sumo 2× el óptimo.
- Work stealing: dueño LIFO por abajo, ladrón roba la más vieja por arriba, víctima al azar, top lock-free con CAS.
- Paralelismo de datos: MapReduce sobre fork-join; streams con lambdas sin interferencia ni estado.

---

## 9. LTS y lógicas temporales
> Teórica 09-LTS-logicas.pdf

### 9.1 Por qué modelar
Los programas concurrentes son difíciles de construir bien y sus errores difíciles de replicar (Therac-25). Un test que pasa no prueba nada: ese interleaving puede no haber ocurrido. Además, tener un modelo matemático es interesante como disciplina.

Preguntas de interés:
| Compartidas con programas secuenciales | Particulares de concurrencia |
|---|---|
| postcondiciones, invariantes de ciclo, aserciones, terminación | **deadlock, livelock, interferencia, fairness, atomicidad**, propiedades de dominio |

¿Cuál es "el WHILE" de la concurrencia? Las **álgebras de procesos**: CSP (Hoare, base de Go) y **FSP** (variante de CSP que garantiza modelos finitos). FSP tiene sintaxis; su semántica son **LTS**; sobre LTS hay nociones de **equivalencia**. La herramienta es **LTSA** (Imperial College), extendida en DC-UBA como **MTSA** (sistemas modales, MDPs, síntesis de controladores): compila FSP a LTS y los analiza.

### 9.2 LTS
**LTS** (Labelled Transition System): `(S, A, →, s0)` con estados (finitos), alfabeto de acciones, transiciones `→ ⊆ S × A × S` y estado inicial.
- Las etiquetas modelan **interacciones con el entorno**.
- La acción especial **τ (tau)** modela cómputo interno, no observable.
- Lo que no está en el LTS no puede pasar.

Ejemplo `PHIL`: estados 0..6 con `sitdown, right.get, left.get, eat, left.put, right.put, arise`. Una **ejecución** alterna estados y acciones (`0, sitdown, 1, right.get, 2, …`); la **traza** es lo observable (`sitdown, right.get, left.get, …`).

### 9.3 FSP
- `STOP`: el proceso que no puede interactuar más. `lts(STOP) = ⟨{s}, {}, {}, s⟩`.
- **Prefijo** `(x -> P)`: hace x y luego se comporta como P.
- **Recursión**: `SWITCH = (on -> off -> SWITCH).` Subprocesos locales con coma: `SWITCH = OFF, OFF = (on -> ON), ON = (off -> OFF).` Acciones en minúscula, procesos en mayúscula.
- **Alternativa** `(x -> P | y -> Q)`: puede interactuar por x o por y. Preguntas de la slide: ¿quién elige? (el entorno/scheduler), ¿hay input vs output? (no, solo acciones), ¿qué significa que una acción no esté habilitada? (que en ese estado no puede ocurrir).
- **Índices** (azúcar): `BUFF = (in[i:0..3] -> out[i] -> BUFF).`, con parámetros `BUFF(N=3)`, `const`, `range`, y cómputo en índices (`SUM`).
- **Guardas** (azúcar): `(when B x -> P | y -> Q)`: x solo si B. Ej.: `COUNT[i:0..N] = (when(i<N) inc -> COUNT[i+1] | when(i>0) dec -> COUNT[i-1]).` y el `COUNTDOWN`.
- Vínculo con autómatas: un LTS es como un autómata finito sin estados de aceptación.

### 9.4 Composición paralela
`(P || Q)`: ejecución concurrente; `lts(P||Q) = lts(P) || lts(Q)`. Construye un modelo con **todas** las ejecuciones posibles; una vez compuesto, es un proceso secuencial.

Reglas (estados = pares; alfabeto = unión; inicial = par de iniciales):
- **Acción propia** de uno: avanza ese, el otro queda quieto → **interleaving**. `ITCH || CONVERSE` tiene 2 × 3 estados.
- **Acción compartida** (en ambos alfabetos): ocurre solo si **los dos** la ofrecen, y avanzan juntos → **sincronización**.

**Concurrencia vs paralelismo** (slide): concurrencia = procesamiento *lógicamente* simultáneo, puede ser interleaved en una unidad; paralelismo = *físicamente* simultáneo, varias unidades. FSP es un modelo de **interleaving**: no puede representar dos eventos simultáneos (para *true concurrency*: redes de Petri, estructuras de Kripke).

Ejemplos:
- `MAKER = (make -> ready -> MAKER)`, `USER = (ready -> use -> USER)`: `ready` sincroniza.
- **Handshake** (acción con acknowledge): `MAKERv2 = (make->ready->used->MAKERv2)`, `USERv2 = (ready->use->used->USERv2)`. El producto tiene 3×3 = 9 pares pero solo **4 alcanzables**: "la interacción restringe el comportamiento global". ¿Es equivalente al LTS de 4 estados? Sí: lo inalcanzable no cuenta.
- **Sincronización múltiple**: `MAKE_A || MAKE_B || ASSEMBLE` comparten `ready` y `used` los tres.
- **Procesos compuestos** se pueden componer de nuevo; `||` es conmutativa y asociativa.

### 9.5 No determinismo, ocultamiento, minimización
- `(x -> P | x -> Q)`: elección **no determinística** entre P y Q. Ej.: `COIN = (toss -> HEADS | toss -> TAILS)`. **No determinismo ≠ equiprobable.** El juego `PLAY || COIN` (dos caras o dos cecas seguidas) muestra cómo un proceso observa los resultados.
- **Ocultamiento**: `P\{a}` convierte `a` en τ; `P@{a}` deja visible solo `a`. En FSP no se escribe `tau` literal.
- `Debate = Philosopher || Charlatan`: con las acciones internas ocultas, la **minimización** junta estados que solo difieren en pasos τ preservando la semántica observable.

### 9.6 Etiquetado, prefijado y recursos compartidos
- **Etiquetado** `a:P`: prefija con `a.` cada acción de P. Instancias: `a:SWITCH || b:SWITCH`, `forall[i:1..N] s[i]:SWITCH`.
- **Prefijado** `{a1,..,ax}::P`: cada acción `n` pasa a ofrecerse como `a1.n, …, ax.n`. Sirve para **recursos compartidos**:
```
RESOURCE = (acquire -> release -> RESOURCE).
USER     = (acquire -> use -> release -> USER).
||RESOURCE_SHARE = (a:USER || b:USER || {a,b}::RESOURCE).
```
- `a.acquire` es compartida entre `a:USER` y el recurso; `b` no participa.
- Pregunta de la slide: ¿cómo asegura el modelo que el que libera es el que adquirió? El recurso solo no: después de `a.acquire` ofrece `a.release` y `b.release`. Lo garantiza la composición: `b:USER` no ofrece `b.release` porque no adquirió. Es una propiedad del sistema compuesto.
- Trampa (guía oral): si los usuarios usaran `acquire` sin prefijo, la acción sería compartida por los tres y la harían **juntos**: entrarían los dos a la vez.

**Bisimulación y abstracción**: un protocolo emisor/canal/receptor con `error` y `ack`, restringido a `@{msg, entrega}`, es equivalente (≈) a un proceso abstracto `msg -> entrega`. Se verifica que la implementación se comporta como la especificación. (La bisimulación, como equivalencia que ve la ramificación y no solo las trazas, está desarrollada en el apunte de práctica.)

### 9.7 Deadlock
```
RESOURCE = (get -> put -> RESOURCE).
P = (printer.get -> scanner.get -> copy -> printer.put -> scanner.put -> P).
Q = (scanner.get -> printer.get -> copy -> scanner.put -> printer.put -> Q).
||SYS = (p:P || q:Q || {p,q}::printer:RESOURCE || {p,q}::scanner:RESOURCE).
```
- **Deadlock en el LTS**: estado alcanzable sin transiciones salientes (que no sea una terminación correcta; el LTS no distingue, lo decidís vos).
- **BFS** desde el inicial encuentra el camino **más corto** al deadlock; complejidad `|Δ|` (lineal en transiciones). Acá: `p.printer.get, q.scanner.get`.
- **Filósofos**: `FORK = (get -> put -> FORK)`, `DINERS(N=5) = forall[i] (phil[i]:PHIL || {phil[i].left, phil[(i-1+N)%N].right}::FORK)`.
- **Explosión de estados**: peor caso `S^C` (S estados por componente, C componentes). Hay algoritmos que no construyen todo el espacio (*partial order reduction*).

Soluciones:
1. **Timeouts**: `GETSCANNER = (scanner.get -> copy -> ... | timeout -> printer.put -> P)\{timeout}`. El timeout es interno: el proceso suelta lo que tiene. (Puede cambiar deadlock por **livelock**: ambos toman, se rinden y repiten.)
2. **Preemption vía watchdog**: `WATCHDOG = (abort -> WATCHDOG)` compartido con p y q fuerza a soltar.
3. **Romper simetría**: `PHIL(I)` con `when (I%2==0)` toma left→right y los impares right→left.

**Puente con turnos**: `BRIDGE[nr][nb][wr][wb][bt]` deja entrar rojos si no hay azules y (no hay azules esperando o el turno `bt` es rojo), y al salir pasa el turno. Es la idea del **algoritmo de Peterson**: flag + turno que se cede.

### 9.8 Lógica temporal lineal (LTL)
**Lógica modal**: formaliza razonamiento con modalidades ("necesariamente", "posiblemente"); agrega a los operadores clásicos `[]` (necesidad, box) y `<>` (posibilidad, diamond).

**LTL**: dado un conjunto de proposiciones atómicas Π, fórmulas con booleanos y los operadores `X` (next), `[]` (always), `<>` (eventually), `U` (until), `W` (awaits). Una interpretación es una **traza infinita** `h: Nat → 2^Π` (en cada posición, qué proposiciones valen).
- `(h,i) ⊨ X P` sii `(h,i+1) ⊨ P`
- `(h,i) ⊨ [] P` sii `(h,j) ⊨ P` para todo `j ≥ i`
- `(h,i) ⊨ <> P` sii `(h,j) ⊨ P` para algún `j ≥ i`
- `(h,i) ⊨ P U Q` sii existe `j ≥ i` con `(h,j) ⊨ Q` y `(h,k) ⊨ P` para todo `i ≤ k < j`
- `(h,i) ⊨ P W Q` sii `(h,i) ⊨ P U Q` o `(h,i) ⊨ [] P` (Q puede no llegar nunca)
- `h ⊨ P` si `(h,0) ⊨ P`. Un LTS satisface P si **todas** sus ejecuciones la satisfacen.

Ojo: `[]` y `<>` incluyen la posición actual; `U` exige que Q llegue, `W` no.

### 9.9 Propiedades típicas (apunte de práctica, fuera de las slides)
| Propiedad | LTL | Tipo |
|---|---|---|
| Exclusión mutua | `[]¬(critical1 ∧ critical2)` | safety |
| No inanición | `[](wait_i → <>critical_i)` | liveness |
| Progreso / no deadlock | `[]((wait1 ∨ wait2) → <>(critical1 ∨ critical2))` | liveness |
| Entra infinitas veces | `[]<>critical_i` | liveness |
| No entra sin permiso | `¬critical_i W acquired_i` | safety |

- **Safety** ("nunca pasa algo malo"): si se viola, hay un **prefijo finito** que lo muestra (camino hasta el estado malo).
- **Liveness** ("algo bueno termina pasando"): ningún prefijo la refuta; el contraejemplo es un **lazo** infinito que evita lo bueno (como el LTS es finito, alcanza con buscar lazos).
- No inanición ⇒ no deadlock, no al revés (mismo par que wait-free / lock-free).
- **Fair choice**: si un estado se visita infinitas veces, cada transición saliente se toma infinitas veces. Descarta lazos que ignoran para siempre una opción habilitada; **no** arregla safety ni estados sin salidas.
- Las herramientas niegan la fórmula, la traducen a un autómata de Büchi y buscan un lazo de aceptación en el producto.
- LTL no expresa "siempre es *posible* que…" (ramificación); eso es CTL (`AG EF acquired`). Bisimilares ⇒ mismas fórmulas LTL y CTL.

### Para llevarse
- Modelo (LTS, escrito en FSP) + especificación (LTL) + recorrido exhaustivo, en vez de buscar trazas malas a mano.
- Composición: acciones propias se intercalan, compartidas sincronizan; bloquear = no ofrecer la acción. Por eso las acciones tienen que decir **quién** las hace (`a:USER`, `{a,b}::RESOURCE`).
- Deadlock = estado alcanzable sin salidas; BFS da el camino más corto. Arreglos: timeout, watchdog, romper simetría.
- Costo: explosión de estados `S^C`.
- LTL: `X`, `[]`, `<>`, `U`, `W` sobre trazas infinitas; safety se refuta con prefijo finito, liveness con lazo.

---

## 10. Cuadro comparativo final
> Basado en la sección 10 de la guía oral.

Idea transversal: todos los mecanismos tienen el mismo poder expresivo (cualquiera simula a otro), pero cambia **dónde vive la espera, qué garantiza el mecanismo y qué compone**. El mecanismo puede sacar un tipo de problema, pero la lógica del programa siempre puede reintroducir esperas circulares: la pregunta es "¿lo introduce el mecanismo o el programa?".

**Tabla 1: espera, exclusión mutua y composición**

| Mecanismo | Dónde vive la espera | Cómo se logra la exclusión mutua | ¿Compone? |
|---|---|---|---|
| read/write (Peterson, Bakery) | busy waiting sobre registros compartidos (flags, turno, tickets) | protocolo de entrada/salida con registros atómicos | no |
| Semáforos | cola del semáforo (el proceso se bloquea en `wait`) | semáforo binario `mutex` inicializado en 1 | no: el orden de los `wait` puede dar deadlock |
| Monitores | cola de entrada del lock + colas de las condiciones (`while (!c) wait()`) | implícita: un thread por vez adentro del monitor | no: locks anidados/ajenos, estado intermedio visible |
| Lock-free (CAS) | no hay espera bloqueante: loop de reintento del CAS | no la hay: atomicidad por CAS sobre un punto de linealización | cada objeto linealizable compone; operar sobre dos objetos atómicamente, no |
| STM | `retry` bloquea la transacción hasta que cambie una TVar leída; además reintentos por conflicto | transacciones atómicas y aisladas (commit o aborto) | **sí**: operaciones (`>>`) y esperas/alternativas (`orElse`) |
| Canales (Go) | proceso bloqueado en send/receive; pedidos no aceptados quedan bloqueados en su send (guarda `nil`) | proceso servidor dueño del estado: un mensaje por vez | por protocolo (request-reply, canal de respuesta); atómico entre dos servidores, no |
| Actores (Erlang) | el emisor nunca espera; el receptor en `receive`; los pedidos no atendibles quedan en el **buzón** | estado aislado del actor: un mensaje por vez | igual que canales: por protocolo (`self()` + tag) |

**Tabla 2: liveness**

| Mecanismo | ¿Deadlock? | ¿Livelock? | ¿Inanición? |
|---|---|---|---|
| read/write | no en los correctos | sí en intentos fallidos (ambos ceden) | no en Peterson/Bakery; sí en los intentos |
| Semáforos | sí, por orden de `wait` (filósofos, P/C con `mutex` antes de `vacíos`) | — | sí con semáforos débiles; no con fuertes (FIFO) |
| Monitores | sí: `wait` sin `signal`, monitores anidados | — | Mesa: barging posible; Hoare: fair |
| Lock-free (CAS) | no (no hay locks) | no: si un CAS falla es porque otro tuvo éxito | **sí** (lock-free ≠ wait-free) |
| STM | el mecanismo no; el programa sí (todos en `retry` esperando algo que nadie hará) | no con validación al commit (si abortás, otro commiteó) | **sí**: transacción larga vs muchas cortas |
| Canales (Go) | sí: sends cruzados sin buffer, filósofos con goroutines-tenedor | — | `select` al azar: probabilísticamente justo, sin garantía FIFO |
| Actores (Erlang) | sí: esperas cruzadas en `receive` selectivo | — | mensajes que nunca matchean quedan para siempre en el buzón |

En LTL: progreso global ≈ `[]<> alguien_avanza`; no inanición ≈ `[](quiere_i → <>entra_i)` para todo i. Lock-free y STM cumplen la primera y no la segunda.
