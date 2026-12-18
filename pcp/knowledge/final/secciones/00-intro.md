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
