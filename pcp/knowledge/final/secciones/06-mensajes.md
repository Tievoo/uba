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
