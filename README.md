# Regla Comprobada — revisor lógico de código

Aplicación web que **revisa proyectos de Python y Java con lógica proposicional**. Convierte cada `if`, `elif`, `else if` y `while` en una fórmula, prueba con tablas de verdad si la condición es imposible, siempre verdadera o choca con lo que ya se sabe en ese punto, y muestra cada función como un **mapa de ciudad** (grafo dirigido) que un personaje recorre: los cruces son los `if`, las glorietas los bucles, los destinos los `return` y las calles con barrera los caminos imposibles.

Proyecto ABP de **Modelos Discretos para la Ingeniería**, Universidad de las Fuerzas Armadas ESPE, NRC 32798, docente Mgtr. Javier José Cevallos Farías. Grupo 3.

**Avance: 70 %** (Unidad 2, con adelanto de la Unidad 3).

## Cómo abrirlo (sin instalar nada)

- **En línea:** https://jjmuela-commits.github.io/Regla-Comprobada/ (GitHub Pages). Funciona en computadora y en celular; solo hace falta un navegador con internet; el motor en Python se ejecuta dentro del navegador con [Pyodide](https://pyodide.org), así que no hay que instalar Python ni usar la consola.
- **En la computadora:** dentro de la carpeta del proyecto, `python -m http.server 8000` y abrir http://localhost:8000. (Abrir `index.html` con doble clic no funciona: el navegador no deja leer los archivos del motor sin un servidor.)

## Apartados

| Apartado | Qué hace | Tema del sílabo |
|---|---|---|
| Cargar proyecto | Proyecto de ejemplo, carpeta, archivos sueltos, `.zip` o enlace de un repositorio público de GitHub | — |
| Salud del proyecto | Nota de 0 a 100 por archivo y del proyecto: 100 − 15 por cada problema grave − 6 por aviso − 2 por simplificable − 2 por cada punto de complejidad ciclomática sobre 10 | 2.3 Complejidad |
| Errores en el código | El código con las líneas marcadas. Cada hallazgo tiene tres pestañas: **Qué pasa**, **¿Por qué?** (lo que se sabe en ese punto y la tabla de verdad que lo demuestra) y **Arreglar** (antes y después; al aplicarlo se vuelve a revisar y se ve cómo sube la nota) | 1.1 Tautología, contradicción, equivalencia, leyes |
| Mapa de la ciudad | Grafo de flujo de cada función. Un personaje recorre un camino (1×, 2×, 4× o saltar), la narración explica cada cruce y se ilumina la línea de código. «Todas las rutas a la vez» lanza un personaje por camino posible | 3.1 Grafos dirigidos, caminos |
| Pruebas y reporte | Un caso de prueba por camino posible, con los valores que lo provocan, en `unittest` o JUnit 5; reporte en Markdown del proyecto | 2.1 Conteo de caminos |
| Laboratorio | **Permisos:** qué usuario gana o pierde cada permiso entre dos políticas, con el grafo de herencia de roles. **Contraseñas:** cuántas cumplen la política (inclusión-exclusión) y tiempo de fuerza bruta | 1.1.5 Cuantificadores, 3.1 Grafos, 2.1 Combinatoria |
| Recorrido guiado | Guía de 9 pasos para quien usa la herramienta por primera vez: abre el proyecto de ejemplo y explica cada apartado (flechas ← → del teclado) | — |

| | |
|---|---|
| ![Salud del proyecto](capturas/web_1_salud.jpg) | ![¿Por qué? con tabla de verdad](capturas/web_2_porque.jpg) |
| ![Mapa de la ciudad](capturas/web_3_mapa.jpg) | ![Pruebas generadas](capturas/web_4_pruebas.jpg) |
| ![Laboratorio de permisos](capturas/web_5_permisos.jpg) | ![Laboratorio de contraseñas](capturas/web_6_contrasenas.jpg) |

**Proyecto de ejemplo** (`ejemplos/proyecto_biblioteca/`, 3 archivos Python y 2 Java): salud 80, 4 problemas graves, 3 avisos y 2 simplificables; 57 caminos, 10 de ellos imposibles. Por ejemplo, en `login.py` la línea 15 pregunta `if intentos < 3` justo después de un `while intentos < 3` sin `break`: al salir del bucle eso ya es falso, así que el bloque nunca se ejecuta.

**Cómo decide:** cada comparación o llamada se vuelve una variable lógica (p1, p2…) y `edad >= 18` se reconoce como la negación de `edad < 18`. En cada punto se sabe qué es cierto: los `if` que lo rodean, las ramas anteriores que no se cumplieron, los `return` tempranos (cláusulas de guarda) y los bucles que ya terminaron. Si el código reasigna una variable o llama a un método suyo, se olvida lo que se sabía de ella. Por eso puede pasar por alto algún problema, pero lo que marca es seguro.

## Integrantes (Grupo 3)

- Jordy Jair Muela Mera
- Kleber Samir Zambrano Mena

## El problema que resuelve

Las reglas con las que un sistema decide solo (un permiso, un bloqueo de cuenta, una política de contraseñas) se corrigen a mano y casi nunca se comprueba que la versión nueva haga lo mismo que la anterior. Dos errores típicos:

- **De Morgan mal aplicado:** escribir `not u and not k` en lugar de `not (u and k)`. Coinciden en 2 de las 4 combinaciones, así que una prueba rápida no lo detecta.
- **Implicación mal entendida:** escribir `admin -> mfa` para decir «el administrador necesita MFA». Como `p -> q` es verdadero cuando `p` es falso, **todo el que no es administrador obtiene el permiso**. En la política de ejemplo, ese error le da `borrar_usuario` a 4 usuarios que no debían tenerlo.

Las mismas reglas viven dentro del código como `if`. Ahí los errores son bloques que nunca se ejecutan, condiciones que siempre se cumplen o ramas `elif` tapadas por una anterior; el programa corre igual y nadie lo nota.

Regla Comprobada prueba todas las combinaciones, señala la fila culpable, **revisa los `if` de un archivo de código** y, para una política de permisos, dice **qué usuario o rol gana o pierde cada permiso** antes de publicar el cambio.

## Versión de escritorio (Tkinter)

La versión anterior, con las mismas funciones de lógica en pestañas, sigue disponible con `python main.py`.

### Pestañas de la versión de escritorio

| Pestaña | Qué hace | Tema del sílabo |
|---|---|---|
| 1. Detective | Tabla de verdad de dos reglas, fila culpable; reconoce contrapositiva, recíproca e inversa | 1.1 Cálculo proposicional, equivalencia |
| 2. Simplificar | Simplifica paso a paso con 11 leyes (incluye implicación material y bicondicional) | 1.1.3 Leyes de la lógica |
| 3. Laboratorio | Interruptores y focos para probar una combinación | 1.1.2 Proposiciones |
| 4. Karnaugh | Mapas de Karnaugh comparados (código Gray) | Equivalencia |
| 5. **Revisar código** | Abre un archivo `.py` o `.java`, convierte cada `if` / `elif` / `else if` / `while` en una regla lógica y marca en el código las condiciones que nunca o siempre se cumplen, las ramas inalcanzables, las partes que sobran y las que se pueden simplificar (con la sugerencia escrita en el mismo lenguaje) | 1.1 Tautología, contradicción, equivalencia; 3.2 Árboles (árbol sintáctico) |
| 6. **Permisos** | Carga dos políticas JSON (roles, herencia, usuarios, acciones), dice quién gana o pierde permisos, cuantifica por rol (∀ / ∃) y exporta la regla a Python o SQL | 1.1.5 Cuantificadores, 3.1 Grafos |
| 7. **Contraseñas** | Valida una contraseña y cuenta las que cumplen la política con inclusión-exclusión; variaciones y tiempo de fuerza bruta | 2.1 Combinatoria, 2.2 Probabilidad |
| 8. **Árboles** | Árbol binario de la regla con preorden (notación polaca), inorden y postorden (polaca inversa, evaluada con pila); árbol de decisión reducido con el mejor orden de preguntas (prueba los n! órdenes) | 3.2 Árboles |
| 9. **Complejidad** | Un ejemplo real del programa por cada orden O(1) … O(n!), con tiempos medidos para n = 10, 100, 1000 y estimados cuando no se pueden medir | 2.3 Complejidad algorítmica |

### Capturas de la versión de escritorio

| | |
|---|---|
| ![Revisar código](capturas/5_revisar_codigo.png) | ![Permisos](capturas/6_permisos.png) |
| ![Detective con la recíproca](capturas/1_detective_reciproca.png) | ![Simplificador](capturas/2_simplificar.png) |
| ![Contraseñas](capturas/7_contrasenas.png) | ![Árboles](capturas/8_arboles.png) |
| ![Complejidad](capturas/9_complejidad.png) | |

## Cifras que reproduce el programa

- Política de contraseñas de 8 caracteres sobre 94 símbolos: 94⁸ ≈ 6,10 × 10¹⁵ contraseñas; las que tienen mayúscula, minúscula y dígito son ≈ 2,97 × 10¹⁵ (48,7 %). A 10¹⁰ intentos/s, probarlas todas toma ≈ 3,4 días; las de solo minúsculas (26⁸) caen en ≈ 21 segundos.
- Código de ejemplo (`ejemplos/codigo/`): el mismo control de acceso escrito en Python y en Java; en los dos se revisan 16-18 condiciones y aparecen los mismos 8 hallazgos (3 bloques que nunca se ejecutan, 3 condiciones que sobran o siempre se cumplen y 2 simplificables).
- Regla del descuento: de 14 a 3 operadores (78 % menos).
- Política de notas v1 → v2: `ver_notas` equivalente (De Morgan), `borrar_usuario` con implicación mal usada (4 usuarios ganan el permiso) y `exportar_notas` con error de precedencia (el administrador sin MFA gana el permiso).

## Cómo ejecutar la versión de escritorio

Requisitos: Python 3.9 o superior con Tkinter (incluido en Windows y macOS; en Linux: `sudo apt install python3-tk`). No hay que instalar librerías.

```
git clone https://github.com/jjmuela-commits/Regla-Comprobada.git
cd Regla-Comprobada
python main.py
```

La versión entregada en la Unidad 1, con su historial de cambios, sigue en https://github.com/kszambrano3-stack/Proyecto.

El manual de uso, pestaña por pestaña, está en [MANUAL_USUARIO.md](MANUAL_USUARIO.md).

## Gramática de las reglas (BNF)

Precedencia, de mayor a menor: NO, Y, O, IMPLICA (asocia a la derecha), SSI.

```
regla         ::= bicondicional
bicondicional ::= implicacion { SSI implicacion }
implicacion   ::= disyuncion [ IMPLICA implicacion ]
disyuncion    ::= conjuncion { O conjuncion }
conjuncion    ::= negacion { Y negacion }
negacion      ::= NO negacion | primario
primario      ::= VARIABLE | CONSTANTE | "(" bicondicional ")"

SSI       ::= "<->" | "<=>" | "↔" | "iff" | "ssi"
IMPLICA   ::= "->"  | "=>"  | "→" | "implies" | "implica"
O         ::= "or"  | "||"  | "|" | "∨"
Y         ::= "and" | "&&"  | "&" | "∧"
NO        ::= "not" | "!"   | "~" | "¬"
CONSTANTE ::= "true" | "false"
VARIABLE  ::= (letra | "_") { letra | dígito | "_" }   (que no sea palabra reservada)
```

## Formato de una política de permisos (JSON)

```json
{
  "nombre": "Sistema de notas - versión 1",
  "roles": { "estudiante": [], "docente": [], "coordinador": ["docente"], "admin": ["coordinador"] },
  "atributos": ["mfa", "es_titular", "periodo_abierto"],
  "contexto": { "periodo_abierto": true },
  "usuarios": [ { "nombre": "eva", "roles": ["admin"], "atributos": { "mfa": true } } ],
  "acciones": { "borrar_usuario": "admin and mfa" }
}
```

`"coordinador": ["docente"]` significa que el coordinador hereda los permisos del docente. La herencia es un **grafo dirigido**: los roles efectivos de un usuario son los vértices alcanzables desde sus roles (recorrido en profundidad) y el programa rechaza la política si el grafo tiene un ciclo. Hay ejemplos en la carpeta `ejemplos/`, incluido uno con un ciclo.

## Estructura del código (Modelo - Vista - Controlador)

```
index.html                           página de la aplicación web
web/                                 estilos.css, motor.js (Pyodide y carga de archivos), mapa.js (ciudad
                                     y personajes), vistas.js, laboratorio.js, app.js (navegación)
main.py                              punto de entrada de la versión de escritorio
ejemplos/                            políticas JSON, código y proyecto_biblioteca/ de ejemplo
reglacomprobada/
    web_api.py                       puente entre la página y el motor (JSON)
    modelo/                          lógica pura, sin pantalla
        nodo.py                      árbol de expresión (not, and, or, ->, <->)
        analizador_expresion.py      gramática y análisis descendente recursivo
        simplificador.py             11 leyes lógicas paso a paso
        relacion_condicional.py      contrapositiva / recíproca / inversa
        exportador_regla.py          regla -> condición de Python o SQL
        codigo/                      lectores de Python (ast) y Java, revisor de condiciones,
                                     grafo_flujo.py (mapa, caminos, complejidad ciclomática),
                                     proyecto.py (salud, por qué, arreglos, pruebas, reporte)
        permisos/                    política de acceso, grafo de roles, comparador
        seguridad/                   política de contraseñas y conteo combinatorio
        arboles/                     árbol binario, recorridos, árbol de decisión
        complejidad/                 casos O(1) ... O(n!) y medición de tiempos
    vista/                           ventana Tkinter y una clase por pestaña
        componentes.py               tarjeta de veredicto, cifras, medidor, plegables
    controlador/                     un controlador por pestaña
pruebas/                             94 pruebas automáticas (unittest)
```

**Criterio de diseño de la interfaz:** cada pestaña muestra primero el resultado en una tarjeta de color con ícono (verde ✔, rojo ✘, amarillo !) y pocas palabras; las cifras clave van en grande y los detalles (cálculo paso a paso, reglas completas, exportación) quedan en secciones plegables. Así se entiende el resultado sin leer párrafos.

## Pruebas

```
python -m unittest discover -s pruebas -t .
```

94 pruebas: proyecto de ejemplo (salud 80 y hallazgos esperados), grafo de flujo (complejidad, caminos, aristas sí/no, vueltas de bucle, calles cerradas), cada arreglo automático sube la salud del archivo, pruebas generadas para unittest y JUnit, lectura de .zip, revisor de código (los ejemplos de Python y Java dan los mismos hallazgos, se olvida lo que se reasigna, comentarios y cadenas de Java, lambdas), analizador (notaciones, precedencia, → y ↔, errores), comparador, simplificador (300 reglas aleatorias con → y ↔ que deben quedar equivalentes), contrapositiva/recíproca, exportación a Python (se ejecuta el código generado) y SQL, grafo de roles (herencia, ciclos, matriz de adyacencia), comparador de políticas, contraseñas (inclusión-exclusión contra fuerza bruta), árboles (notación polaca y pila), árbol de decisión y complejidad.

## Plan por unidades

- **Unidad 1 (hecho):** analizador, tabla de verdad, Modo Detective, simplificador, laboratorio y mapas de Karnaugh.
- **Unidad 2 (70 %, hecho):** → y ↔, sistema de permisos con exportación a Python/SQL, módulo de contraseñas (combinatoria) y pestaña de complejidad (notación O).
- **Unidad 3 (100 %, pendiente):** autómata finito / máquina de estados para el bloqueo de cuenta por intentos fallidos (3.3), recorridos BFS del grafo de roles y árbol recubridor (3.2.2), interfaz pulida, informe final y exposición.

## Referencias

- Rosen, K. H. (2019). *Discrete mathematics and its applications* (8.ª ed.). McGraw-Hill Education.
- Kolman, B. y Busby, R. C. (1986). *Estructura de matemáticas discretas para la computación*. Prentice-Hall.
- Ferraiolo, D. F., Sandhu, R., Gavrila, S., Kuhn, D. R. y Chandramouli, R. (2001). Proposed NIST standard for role-based access control. *ACM Transactions on Information and System Security, 4*(3), 224–274.
- Karnaugh, M. (1953). The map method for synthesis of combinational logic circuits. *Transactions of the AIEE, Part I, 72*(5), 593–599.
