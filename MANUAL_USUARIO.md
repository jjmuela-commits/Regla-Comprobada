# Manual de usuario — Regla Comprobada (versión 70 %)

# Parte A. Aplicación web (recomendada)

## A1. Abrirla

- **Con internet:** entra a https://jjmuela-commits.github.io/Regla-Comprobada/. La primera vez tarda unos segundos en preparar el motor de Python dentro del navegador; abajo a la izquierda aparece «Motor listo» cuando termina. No hay que instalar nada ni usar la consola.
- **Sin internet en la página, pero con el proyecto descargado:** abre una terminal en la carpeta del proyecto, ejecuta `python -m http.server 8000` y entra a http://localhost:8000. (La primera carga sí necesita internet para bajar Pyodide y los íconos.)

## A2. Cargar un proyecto

En **Cargar proyecto** hay tres opciones:

1. **Abrir el ejemplo:** un sistema de biblioteca con 5 archivos (3 de Python y 2 de Java) que tiene errores lógicos a propósito.
2. **Tu proyecto:** arrastra una carpeta, archivos `.py` / `.java` o un `.zip` al recuadro, o usa los botones «Elegir carpeta» y «Archivos o .zip». Se ignoran los demás tipos de archivo.
3. **Desde GitHub:** pega el enlace de un repositorio público (por ejemplo `https://github.com/usuario/repositorio`) y pulsa «Revisar repositorio». Se leen hasta 120 archivos.

Los archivos no salen de tu computadora: todo se revisa dentro del navegador.

## A3. Salud del proyecto

La nota grande va de 0 a 100: verde (85 o más) sano, ámbar (65 a 84) necesita revisión, rojo (menos de 65) problemas serios. Cada problema grave resta 15, cada aviso 6, cada condición simplificable 2, y cada punto de complejidad ciclomática por encima de 10 resta 2. La lista ordena los archivos del que más ayuda necesita al más sano; haz clic en uno para ver sus errores.

## A4. Errores en el código

- A la izquierda eliges el archivo; en el centro está el código con las líneas marcadas (rojo: grave, ámbar: aviso, azul: se puede simplificar; gris: líneas relacionadas).
- Haz clic en una línea de color o en un hallazgo de la derecha. Cada hallazgo tiene tres pestañas:
  - **Qué pasa:** explicación corta, la condición, la sugerencia y las variables lógicas (p1, p2…).
  - **¿Por qué?:** lo que ya se sabe al llegar a esa línea y la tabla de verdad que lo demuestra. En una rama imposible no hay ninguna fila donde «lo que ya se sabe» y «la condición» sean verdaderos a la vez.
  - **Arreglar:** el antes y el después. «Ver archivo arreglado» muestra el archivo completo con el cambio y «Aplicar arreglo» lo aplica, vuelve a revisar y avisa cómo cambió la nota. Con «⬇» se descarga el archivo.

## A5. Mapa de la ciudad

Elige una función en la lista de arriba (las que tienen ⚠ tienen caminos imposibles).

| En el mapa | En el código |
|---|---|
| Persona azul | quien ejecuta la función |
| Cruce amarillo con calles «sí» y «no» | `if`, `elif`, `else if` |
| Glorieta morada y calle «↺ otra vuelta» | `while`, `for` |
| Bandera verde (roja si es error) | `return` (`raise` / `throw`) |
| Barrera roja | camino imposible, demostrado con la tabla de verdad |
| Lugar gris punteado | código muerto, al que nunca se llega |

- Haz clic en un **camino** de la derecha para que el personaje lo recorra. Arriba se narra cada paso y abajo a la derecha se ilumina la línea de código. En un camino imposible, el personaje choca con la barrera y regresa.
- **1× 2× 4×** cambian la velocidad y **⏭** salta al final. **Todas las rutas a la vez** lanza un personaje de distinto color por cada camino posible.
- Haz clic en un lugar del mapa para ver su línea; si tiene un «!», se muestra el hallazgo.
- Los botones de lupa acercan, alejan o muestran el mapa completo.

## A6. Pruebas y reporte

Elige una función: la tabla muestra un caso de prueba por cada camino posible, con los valores que lo provocan y lo que devuelve, y abajo el código de las pruebas (`unittest` para Python, JUnit 5 para Java) para copiar o descargar. Las pruebas traen comentarios con los datos que hay que preparar. «Descargar reporte (.md)» genera un informe del proyecto en Markdown, listo para pegar en GitHub.

## A7. Laboratorio

- **Permisos:** compara la política de notas versión 1 con la versión 2 (o carga tus propios `.json`). La tabla usuarios × acciones marca en rojo (+) los permisos que alguien gana, en ámbar (−) los que pierde y con ✔ los que se mantienen. A la derecha está el grafo dirigido de herencia de roles.
- **Contraseñas:** escribe una contraseña (no se guarda ni se envía) para ver si cumple la política y en cuánto tiempo se descifraría. Ajusta el largo mínimo, las clases exigidas y la velocidad del atacante para ver el conteo por inclusión-exclusión paso a paso.

## A8. Recorrido guiado

Pensado para quien usa la herramienta por primera vez. «Empezar el recorrido» abre el ejemplo y recorre 9 pasos (salud, un error real, su tabla de verdad, el mapa, todas las rutas, el arreglo, las pruebas y el laboratorio). Usa los botones o las flechas ← → del teclado; Esc para salir.

# Parte B. Versión de escritorio (Tkinter)

## 1. Instalación y arranque

1. Instala Python 3.9 o superior (en Windows marca «Add Python to PATH»).
2. Descarga o clona el proyecto y abre una terminal en su carpeta.
3. Ejecuta `python main.py` (en algunos equipos, `python3 main.py`).

No hace falta instalar librerías: solo se usa la biblioteca estándar de Python y Tkinter.

## 2. Pantalla principal

Arriba está el selector **Caso**, con ocho casos de ejemplo. Debajo aparece la historia del caso y una ficha por variable (por ejemplo, `a` = es administrador). Al elegir un caso, Detective, Simplificar, Laboratorio, Karnaugh y Árboles se llenan solos. Revisar código, Permisos, Contraseñas y Complejidad funcionan por su cuenta (en ellas se oculta el selector de casos).

Cada pestaña muestra primero el resultado en una **tarjeta de color**: verde ✔ = correcto, rojo ✘ = hay un problema, amarillo ! = atención. Los detalles largos están en secciones plegables (▸): haz clic en el título para abrirlas.

### Cómo escribir una regla

| Quiero decir | Se escribe | También vale |
|---|---|---|
| no p | `not p` | `!p`, `~p`, `¬p` |
| p y q | `p and q` | `p && q`, `p ∧ q` |
| p o q | `p or q` | `p \|\| q`, `p ∨ q` |
| si p entonces q | `p -> q` | `p => q`, `p → q`, `p implies q` |
| p si y solo si q | `p <-> q` | `p <=> q`, `p ↔ q`, `p iff q` |

Los nombres de variables usan letras, dígitos y guion bajo (`es_admin`, `mfa`). Usa paréntesis cuando dudes del orden.

## 3. Pestañas

### 1. Detective
Escribe la regla original y la nueva, y pulsa **Comparar** (o Enter). La tabla muestra todas las combinaciones; las filas rojas (✘) son las culpables. La tarjeta de la derecha da el veredicto y un ejemplo de fila culpable. Si las dos reglas son implicaciones, una segunda tarjeta dice si la nueva es la **contrapositiva** (equivalente), la **recíproca** o la **inversa** (no equivalentes).

### 2. Simplificar
Escribe una regla y pulsa **Simplificar**. Arriba se ve cuántos operadores había antes, cuántos quedan y el ahorro. La tabla tiene un paso por fila: la ley usada, cómo queda la regla y ✔ si sigue dando lo mismo. Selecciona un paso para leer qué dice la ley.

### 3. Laboratorio
Cada casilla es una variable (marcada = V). Los dos focos muestran qué decide cada regla. Si no coinciden, encontraste una fila culpable.

### 4. Karnaugh
Para reglas de 2 a 4 variables, dibuja los dos mapas; las celdas rojas son las combinaciones donde difieren.

### 5. Revisar código
1. Al abrir ya está cargado un ejemplo en Python. Usa **Ejemplo Java** para ver el mismo código en Java, o **Abrir archivo…** para revisar uno tuyo (`.py` o `.java`). También puedes pegar o editar código en el cuadro y pulsar **Revisar**.
2. La tarjeta de arriba resume lo encontrado; las cifras cuentan los problemas graves (rojo), los avisos (amarillo) y las condiciones que se pueden acortar (azul).
3. Las líneas con problemas se colorean en el código. Haz clic en una línea coloreada o en un hallazgo de la lista: la línea queda enmarcada y, si el problema viene de otra línea (por ejemplo, un `if` anterior que ya atrapa esos casos), esa otra línea se sombrea en gris.
4. Debajo se ve la **sugerencia**, escrita en el mismo lenguaje del archivo, y las variables lógicas de la condición.

| Hallazgo | Qué significa |
|---|---|
| ✘ Nunca se cumple | La condición es una contradicción (`a and not a`): ese bloque es código muerto. |
| ✘ Este bloque nunca se ejecuta | Con lo que ya se sabe en ese punto (los `if` de afuera o las ramas anteriores) la condición no puede cumplirse. |
| ! Siempre se cumple | Es una tautología (`edad >= 18 or edad < 18`): el `if` no filtra nada. |
| ! Ya se cumple en este punto | Lo de afuera ya garantiza la condición; si es un `elif`, basta con `else`. |
| ! Una parte sobra | Parte del `and` u `or` ya está decidida por lo que se sabe. |
| i Se puede simplificar | Hay una condición más corta y equivalente (absorción, De Morgan…). |

Cómo decide: cada comparación o llamada (`edad < 18`, `usuario.esAdmin()`) es una variable lógica; `edad >= 18` se reconoce como «no `edad < 18`». Lo que se sabe de una variable se olvida si el código la vuelve a asignar o llama a un método suyo (`sesion.renovar()`), para no dar falsas alarmas. Por eso puede pasar por alto algún problema, pero lo que marca es seguro.

### 6. Permisos
1. Al abrir, ya están cargadas las políticas de ejemplo del sistema de notas (v1 y v2). Para usar las tuyas, pulsa **Cambiar…** en «Antes» o en «Después» (el formato está en el README).
2. Pulsa **Comparar**.
3. **Resumen:** la tarjeta dice si el cambio es seguro y qué acción afecta a más usuarios; las cifras cuentan los permisos ganados, los perdidos y las reglas que cambian de verdad.
4. **Usuarios × acciones:** cada celda es un usuario y una acción. Rojo (+) = gana el permiso (revisar: puede ser un hueco de seguridad); amarillo (−) = lo pierde; verde (✔) = lo tiene igual que antes; vacío = no lo tiene.
5. **Ver la regla de cada acción** (plegable): la regla de antes y la de ahora, y si es igual, equivalente o distinta.
6. **Herencia de roles:** una flecha A → B significa que A hereda los permisos de B. Si el archivo tiene un ciclo, el programa lo rechaza y muestra el ciclo.
7. **Exportar una regla a Python o SQL** (plegable): elige una acción y pulsa **Python** o **SQL** para obtener la condición lista para pegar en el código; **Copiar** la envía al portapapeles.

### 7. Contraseñas
1. Escribe una contraseña en «Probar» (no se guarda ni se envía a ningún lado). La barra de fuerza va de **Débil** a **Muy fuerte** según cuánto tardaría el atacante en adivinarla; cada requisito se marca con ✔ o ✘.
2. En «Política» ajusta el largo mínimo, las clases exigidas (mayúscula, minúscula, dígito, símbolo) y la velocidad del atacante.
3. A la derecha: cuántas contraseñas existen, cuántas cumplen la política y cuánto tarda probarlas todas, con una tabla por largo. **Ver el cálculo paso a paso** (plegable) muestra la inclusión-exclusión término por término.

### 8. Árboles
Escribe una regla (o elige un caso arriba) y pulsa **Dibujar**.
- **Izquierda:** árbol binario de la regla y, debajo, sus recorridos: preorden (notación polaca), inorden y postorden (polaca inversa). Los operadores van resaltados.
- **Derecha:** árbol de decisión reducido: cada nodo es una pregunta (rama V o F) y las hojas dicen SÍ o NO. El programa prueba todos los órdenes de preguntas (n!) y muestra el que necesita menos preguntas; debajo se ve el orden de preguntas y la comparación con el peor orden. Con más de 6 variables usa el orden alfabético.

### 9. Complejidad
Pulsa **Medir tiempos**. Cada fila es una parte real del programa con su orden de crecimiento. Los tiempos marcados con ≈ (filas amarillas) son estimaciones, porque medirlos tomaría más que la edad del universo. Pasa el mouse sobre la gráfica para ver f(n) en cada tamaño.

## 4. Mensajes de error frecuentes

| Mensaje | Qué hacer |
|---|---|
| «Falta cerrar un paréntesis» | Revisa que cada `(` tenga su `)`. |
| «Carácter no válido» | Usa solo letras, dígitos, `_`, paréntesis y los conectivos de la tabla. |
| «Hay demasiadas variables» | La tabla de verdad admite hasta 8 variables (2⁸ = 256 filas). |
| «La herencia de roles tiene un ciclo» | Un rol no puede heredarse a sí mismo; corrige el JSON. |
| «usa nombres que no son roles ni atributos» | Declara el nombre en `roles` o en `atributos` del JSON. |

## 5. Pruebas automáticas

```
python -m unittest discover -s pruebas -t .
```

Deben pasar las 94 pruebas.
