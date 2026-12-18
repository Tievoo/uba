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
