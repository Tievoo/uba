# Trabajo práctico de promoción
## Redes de Comunicaciones y Cómputo Distribuido - 2do cuatrimestre 2026
### Bruno Tievoli - LU: 838/22

## 1. Introducción
En este informe voy a mostrar mi resolución del Taller 2 de transmisión confiable, con sus ejercicios obligatorios, un ejercicio opcional y un experimento propio. El taller consiste en analizar 3 protocolos sobre UDP, analizar sus diferencias e implementar mejoras para tener una transmisión confiable. Para el ejercicio opcional, elegí la consigna de cambiar CHUNK_SIZE para ver los BMP recibidos en protocolos no confiables, y analizar los motivos. Para todo ejercicio que simula pérdidas, usé seeds para que los resultados sean replicables.

Como experimento propio, decidí utilizar un párrafo particular del disclaimer en la consigna, que explica cómo el protocolo sliding window es más rápido que stop and wait, pero al transmitir paquetes sobre UDP en una máquina local, el tiempo de propagación es despreciable y la velocidad de transmisión enorme, entonces no se notan diferencias. Entonces, me pareció una buena idea implementar un proxy entre ambos puertos, que agregue retardos artificiales, emulando un tiempo de propagación dentro de lo que cabe realista, para analizar las ventajas de Sliding Window sobre Stop and Wait.

## 2. Ejercicios Obligatorios

### 2.1 Análisis del protocolo dumb

a-c) Ver el código del cliente y servidor para el protocolo dumb (ficheros dumb_client_send.py y dumb_server_recv.py respectivamente). Probar transmitir el fichero tux.bmp usando este protocolo. Visualizar el BMP recibido. ¿Es igual al original? En caso de que no, comparar el tamaño del fichero original con el recibido, y tratar de entender qué causó el problema.

La imagen es distinta a la original a simple vista, y con las tres seeds se puede ver cómo la imagen queda corrida por la pérdida, al tener frames que no llegan quedan mal colocados. Se pierden de 11 a 14 frames en los casos analizados. Cada chunk perdido corre todos los bytes siguientes 256 bytes, o 64 píxeles. Como no hay ACK ni #SEQ el receptor no se entera.

![alt text](../codigo/resultados/ej_2_1_dumb.png)

d) Para que dumb funcione, el canal debe entregar todos los frames, exactamente una vez, en orden y sin errores, y el receptor debe ser capaz de procesarlos al ritmo en el que llegan, sin descartarlos por buffer. Probando eso, con --loss 0, la imagen vuelve igual. 

### 2.2 Stop and wait

a) Repetir los pasos de la sección 2.1 usando el protocolo stop and wait

Ocurre algo similar a nivel visual, es decir, la foto está desordenada a ojo, pero lo que ocurre por dentro es distinto. En este caso, se reciben ficheros más grandes que la original. Cuando se pierde un ACK, el emisor retransmite un frame que el receptor ya había escrito, y el receptor vuelve a escribir, porque no sabe distinguir un duplicado. Si probásemos sin pérdidas, funciona correctamente (no tiene motivos para fallar en este entorno). 

Para que funcione correctamente, las condiciones son que el canal no pierda frames ni acks, y que el ack de cada frame siempre llegue antes que el timeout. Como el protocolo en este enunciado no tiene número de secuencia, puede pasar que un ACK que no llega antes que el timeout sea confundido por el ACK de otro frame.

![alt text](../codigo/resultados/ej_2_2a_saw_original.png)

b) Modificar el protocolo para incluir un número de secuencia cuyos valores posibles sean 0 o 1. Usar como referencia el protocolo usado en el libro de Peterson.

Siguiendo el libro de Peterson & Davie, agregué al header un campo seq_num de 8 bits (porque el mínimo enviable es un byte), que solo puede tener por valores a 0 y a 1. El emisor invierte el bit cuando recibe el ACK del número actual. Si le llega un ACK con el bit inverso (estimamos que es un ACK viejo), lo ignora. El servidor responde el ack de todo frame recibido, pero solo escribe el frame si tiene el número esperado. Caso contrario, lo toma como una retransmisión y la descarta. Agregué también un periodo de espera, por si el ack del último frame se pierde, el emisor lo retransmite. Si el servidor ya hubiera cerrado el socket, el emisor quedaría retransmitiendo para siempre. El servidor sigue respondiendo acks hasta que pasan 2 segundos sin tráfico, usando `sock.settimeout(2)`

c) Comprobar que una vez modificado el protocolo, la transmisión del fichero tux.bmp funciona correctamente

Aún con 1% de pérdida, el fichero llegó idéntico en cada prueba (seeds 1 a 5), lo mismo para 10% de pérdida con múltiples seeds. Al agregar el número de secuencia, toda retransmisión innecesaria (por timeout o por ack perdido) llega al receptor con el número del frame anterior. Entonces, se identifica como duplicada y no la escribe.

d) ¿Qué condiciones debería cumplir el canal para que el protocolo modificado funcione
correctamente?

El protocolo modificado tolera pérdidas de frames y acks, duplicaciones y demoras arbitrarias, siempre que el canal no reordene paquetes. Con 1 bit sólo se pueden distinguir el frame actual y el anterior, así que una copia vieja que llegue después de un frame más nuevo con el mismo bit se acepta como nueva. Obviamente también hace falta tener loss < 100%.

### 2.3 Sliding window

a-b) Ver brevemente el código de slidingwindow_client_send.py, correspondiente al emisor para el protocolo sliding window. Completar slidingwindow_server_recv.py para que reciba ficheros usando el protocolo de sliding window.

En el cliente veo un código prearmado, similar a Stop and Wait, con la gran diferencia de que se pueden mandar múltiples frames sin recibir un ACK antes, en una (quién lo diría) sliding window. Cada frame tiene su propio timer. Si vence, el emisor reenvía. Se guarda el LFR (last frame received) y un frame se escribe solo si su número es LFR +1. Se responde con un ack acumulativo, es decir, el ack enviado es de "recibí todo hasta este número". 

En el servidor agregué el mismo periodo de espera que en stop and wait. A ojo de Claude, corregí un bug en el cliente que descartaba los timers con `sequence_number < last_ack_recvd` en lugar de `<=`, y retransmitía innecesariamente el frame que ya tenía ACK. 

c) Al igual que con Stop and Wait, probé con seeds 1 a 5, con 1% de pérdida y 10% de pérdida, todo llegó correctamente. Cabe destacar, que al funcionar con Go-Back-N, las iteraciones con 10% de pérdidas fueron considerablemente más lentas (no medí, pero cada envío duró aproximadamente un minuto como mínimo, mientras los de 1% de pérdida tardaban menos de 10 segundos)

## 3. Ejercicio opcional

Como ejercicio opcional elegí el siguiente.

Probar cambiar el CHUNK_SIZE en common.py a diferentes valores y visualizar el BMP recibido cuando se usan protocolos de transmisión no confiables.

Para lograr esto, modifiqué common.py para que el CHUNK_SIZE se lea desde una variable de entorno (para testing más sencillo). Cada fila de tux.bmp ocupa 1060 bytes, es decir, 265 píxeles de 4 bytes cada uno. Busqué específicamente probar números que sean y no sean múltiplos de cada uno de estos valores para ver los resultados. Me quedé con los siguientes: 64, 255, 256, 1060, 1061, 4240. Estos 6 se subdividen en tres tipos, y por consiguiente, tres tipos de resultado:

- 64 y 256, como múltiplos de 4, hacen que cada pérdida corra la imagen x cantidad de píxeles (16 o 64 respectivamente). 

- 255 y 1061, como intencionalmente no múltiplos de las filas ni del píxel, logran que al perder un chunk se corren los canales, por consiguiente cambian los colores.

- 1060 y 4240, siendo estos 1 y 4 filas, logran que al perder chunks, se pierdan filas. Ambos números son >= que el tamaño de la fila, así que las mismas llegan bien. A ojo, parece que las imágenes quedan "achatadas". 

Todas las pruebas se corrieron con el protocolo dumb, que es el único protocolo no confiable que quedó en el código.

![alt text](../codigo/resultados/opc_chunk_size.png)


## 4. Experimento adicional: Throughput de stop and wait vs sliding window

El disclaimer del taller dice que sliding window es más rápido que stop and wait, pero que en localhost no se nota. Para verlo armé canal.py, un proxy entre cliente y servidor que agrega 10 ms de retardo por sentido, limita la tasa a R = 2 Mbit/s y puede perder frames. Con frames de 263 bytes, T_tx ≈ 1,05 ms y un ciclo frame + ACK debería durar 21,1 ms, pero midiendo con stop and wait me dio 23,2 ms, por overhead de python y del proxy. Cada corrida transfiere tux.bmp entero.

#### Parte A: sin pérdidas

Corrí ventanas de 1 a 64, 3 veces cada una. Lo esperable es

goodput(W) = min(W · L / (T_tx + RTT), R · L / F)

con L y F los bits de datos y totales de un frame, W frames por ciclo hasta llenar el enlace.

![Goodput vs tamaño de ventana](../codigo/resultados/exp1_ventana.png)

Stop and wait logra 88 kbit/s, apenas el 4,4% del enlace, lo mismo que W = 1. El goodput crece linealmente con W, coincidiendo con el modelo con ciclo medido (menos de 2,5% de diferencia), hasta saturar en W ≈ 22, el producto ancho de banda x retardo en frames. Ahí llega a 1915 kbit/s, casi 22 veces stop and wait.

#### Parte B: con pérdidas

Después agregué pérdidas de frames y ACKs, de 0,1% a 10%, comparando stop and wait con W = 8 y W = 32, con timeout de 100 ms y 2 repeticiones por punto.

![Goodput vs pérdidas](../codigo/resultados/exp1_perdidas.png)

W = 32 resultó muy frágil con 0,1% de pérdida (2 o 3 frames perdidos) ya cae un cuarto, y con 1% pierde dos tercios. Las retransmisiones siempre salen en múltiplos de la ventana, porque al tener el receptor ventana 1 (Go-Back-N), descarta todo lo que llega después de un frame perdido y el emisor reenvía la ventana entera. Podría ser distinto con SACK, pero ¡no me queda espacio para seguir experimentando! Stop and wait, en cambio, casi no se inmuta, ya que cada pérdida le cuesta un timeout y nada más. Con 5 y 10%, W = 8 y W = 32 rinden casi igual y la ventaja sobre stop and wait baja a menos de 3 veces, aunque son pérdidas poco realistas, en redes con casos críticos. Sentí que igualmente era interesante mirarlo.

En conclusión, sliding window aprovecha muchísimo mejor el enlace cuando el RTT es grande frente a T_tx, pero con receptor de ventana 1 esa ventaja se pierde rápido con pérdidas. Un receptor con ventana más grande (selective repeat) debería aguantarlas mucho mejor.

## 5. Conclusiones

Como se sospechaba, Sliding Window aprovecha el enlace muchísimo más que Stop and Wait cuando hay un tiempo de propagación no despreciable (y con un valor moderado de 10ms). Con pérdidas la ventaja se reduce mucho, principalmente porque nuestra implementación de sliding window ocupa Go-Back-N, entonces las ventanas grandes fallidas pueden perder muchos datos. La mayor dificultad fue evitar overhead de python, por eso el experimento lee lo printeado por cada proceso en vez de hacerlo por otros métodos que agregan overhead. Caso contrario, lo medido difería de lo teórico innecesariamente. Aún así quedan unos 2ms de overhead por ciclo, por eso muestro ambos resultados teóricos. 

## 6. Uso de chatbots

Durante la resolución del tp y armado del informe, use en todos los prompts a Claude Opus 5.5. Inicialmente, después de la resolución de cada ejercicio obligatorio en código, pedí al modelo una revisión del código para ver si estaba bien. No recibí ningún feedback destacable, a excepción de 1. la sugerencia de implementación del periodo de espera con sock.settimeout(2), y el bug en el cliente de sliding window mencionado previamente.

Posteriormente, Claude armó el compilado de las imagenes de cada ejercicio bajo el prompt

"armá imagenes side-by-side para cada ejercicio con los resultados que tenemos, es decir, una imagen que contenga original vs todas las resultantes de dumb, una de stop and wait, una del opcional, etc"

También maquetó el armado general que los archivos canal.py y exp.py.

"para el experimento adicional quiero que comparemos realmente las diferencias de throughput entre stop and wait y sliding window. armemos un proxy que intercepte cliente y servidor de ambos protocolos (podés modificarlos), y les agregue un retardo que se pueda definir en variables para simular el tiempo de propagación. armá tambien un archivo que corra el experimento, comparando multiples valores de W posibles. Quiero poder modificar cualquier variable relevante al experimento desde el archivo."

Con eso devolvió una versión inicial de exp.py y canal.py. Por algún motivo, se tomó la libertad de decidir que la prueba iba a ser con un .bin que represente los primeros 128 KiB de tux.bmp, y corregí para que use todo el archivo. Posteriormente pedí

"comparemos también las diferencias de goodput con distintos valores de probabilidad de loss. dejame elegir una lista de valores" a lo que agregó esa funcionalidad en exp.py (y la posibilidad de psarle loss a canal.py)

y por último le pedí que arme el código para plotear los resultados obtenidos.

Además, este pdf fue generado por claude en base a un .md con mis respuestas. Bajo este prompt, claude convirtió mi .md en un .html junto con un generar.py que armaba este pdf, bajo este prompt

"armá un pdf en base al archivo informe.md. mantené las respuestas y consignas como están, podes agregar formato a títulos y encabezados como veas pertinente, y formatea expresiones matematicas crudas a latex o similar (T_tx a $T_{tx}$ y demás). Además, compará con la consigna la cantidad de palabras por sección permitidas y decime si me paso."