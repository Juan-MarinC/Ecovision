# Patrones de redacción de prompts para resultados visuales precisos

> Extraídos de los tres prompts leídos (STRATA, ATLAS y CHAPTER; ver `PROMPTS_FACTORY_RESEARCH.md` §3) y de
> lo que muestran las vistas previas. Se describen **patrones**: no se reproduce texto de los originales. Los
> ejemplos «específicos» de este documento son de redacción propia, pensados para EcoVision.

## 1. Por qué un modelo genera interfaces genéricas

Cuando una instrucción deja huecos, el modelo los rellena con la media de lo que ha visto:

- botones redondeados con degradado;
- `fade-in` de 300 ms en cada sección;
- tarjetas iguales en rejilla de tres;
- una sombra suave;
- un `ease-in-out`.

Los tres prompts leídos cierran esos huecos con siete mecanismos.

## 2. Los siete mecanismos

### P1. El estado depende de una variable, no de una línea de tiempo

Cada propiedad visual es una **función** del progreso del scroll, del tiempo activo o de la posición del
puntero. El modelo no tiene que decidir «cómo se anima»: calcula un valor.

- **Genérico:** «Haz que la imagen aparezca suavemente al hacer scroll».
- **Específico:** «`p` = progreso del recorrido limitado a [0, 1]. Recorte de la imagen: `inset(calc(50% −
  50%·p))`. Escala: de 0,92 a 1 entre p = 0,2 y p = 0,8, con interpolación lineal. Al volver hacia arriba, los
  valores se recalculan desde `p`: no hay una animación de vuelta aparte».

La reversibilidad sale sola, porque no hay dos animaciones (ida y vuelta) que puedan desincronizarse.

### P2. Ventanas de fase numéricas

Cada elemento tiene un tramo de progreso propio. «Sale entre 0,05 y 0,40» se puede comprobar; «sale al
principio» no.

### P3. Extremos forzados

Se fija el estado exacto en 0 y en 1. Así se evita el error típico del modelo: un efecto que se queda a medias
porque el último fotograma no llega a `1`.

### P4. Restricciones negativas que cierran atajos

Se nombra la imitación barata que el modelo usaría y se prohíbe:

- «no es una onda SVG falsa»;
- «sin fundido inventado entre imágenes»;
- «no añadas secciones».

Es la instrucción con más efecto por palabra.

### P5. Jerarquía declarada

Un «contrato» dice qué gana en caso de conflicto: primero la integración en el producto (su marca, su
contenido y sus rutas), después los detalles de la demo. Al mismo tiempo protege lo que sí define el efecto:
duraciones, curvas, correspondencia con el scroll y movimiento reducido.

### P6. Requisitos de ingeniería no negociables

Presupuesto de fps, pausa fuera de pantalla y con la pestaña oculta, objetos reutilizados y limpieza al
desmontar. Dichos como requisito y no como sugerencia, el modelo no los omite.

### P7. Verificación incluida en el propio prompt

Una matriz de tamaños de pantalla, el sentido inverso, el tacto real y el movimiento reducido. El prompt
termina diciendo **cómo se comprueba** que está bien hecho.

**Bonus: honestidad sobre la adaptación.** ATLAS declara en qué difiere de su original y pide no afirmar
paridad. Evita que el resultado se venda como copia exacta y obliga a explicitar las decisiones.

## 3. Del genérico al específico: plantillas de contraste

Ilustrativas y de redacción propia, no extraídas del sitio.

| Tema | Genérico | Específico |
|---|---|---|
| Botón | «Crea un botón animado moderno» | Geometría (alto 52 px, radio 4 px, relleno 0 24 px), estado inicial, disparador (`:hover` con puntero fino, `:focus-visible`, `:active`), qué se desplaza (la etiqueta sube 100 % y entra la copia de abajo en 220 ms con `cubic-bezier(.2,.7,.2,1)`), qué hace el icono, foco (anillo de 3 px desplazado 2 px) y movimiento reducido (solo cambia el color) |
| Titular | «Anima el titular» | Divide en líneas **después** del layout; cada línea va en una máscara `overflow: clip`; entra con `translateY(105%)` → 0, escalonada 80 ms y 600 ms cada una; solo la primera vez que la página se pinta; el texto real queda en el DOM para el lector de pantalla |
| Galería | «Una galería bonita» | Número de fotos y su orden, proporción de cada marco, qué foto es la ancla, el pie (lugar, fecha, autor y licencia), qué **no** se altera (color, recorte de evidencias), y estados con foco y sin JavaScript |
| Transición | «Transición suave entre secciones» | Qué elemento persiste entre secciones, qué variable lo mueve, ventana de fase, qué pasa si se vuelve atrás, alternativa sin soporte y con movimiento reducido |
| Paleta | «Colores modernos y ecológicos» | Hex de cada rol (fondo, tinta, acción, superficie, acento), pares de contraste medidos, qué color nunca va sobre cuál y qué color marca cada estado del reporte |

## 4. Anatomía recomendada de un prompt de EcoVision

Combina los siete mecanismos y corrige las debilidades de los originales: sintaxis telegráfica,
identificadores internos del sitio, órdenes de descarga y marcas ajenas.

```
1. Objetivo visual          — qué debe sentir y entender el vecino; 1–2 frases.
2. Contexto del producto    — página, componente, contenido REAL, restricciones fijas (CSP, recursos
                              propios, sin dependencias nuevas, WCAG 2.2 AA).
3. Composición              — rejilla, proporciones, jerarquía tipográfica, tokens de color por rol.
4. Modelo de estado         — variable (scroll / tiempo activo / puntero / clic) → propiedades.
5. Tabla de fases / estados — reposo, hover, foco, activo, deshabilitado, cargando; ventanas numéricas.
6. Comportamiento           — puntero, tacto, teclado; qué ocurre al volver atrás.
7. Restricciones negativas  — atajos prohibidos y efectos fuera de lugar.
8. Accesibilidad            — controles reales, foco visible, nombres accesibles, 2.2.2, reduced-motion.
9. Responsive               — 390, 820 y 1440 px; qué se simplifica en móvil.
10. Rendimiento             — solo transform/opacity/clip-path; pausa fuera de pantalla; sin bucles ociosos.
11. Criterios de aceptación — lista verificable, incluida la matriz de pruebas y axe sin violaciones.
```

## 5. Reglas de estilo para redactar

1. **Números con unidad**, nunca adjetivos: «220 ms», no «rápido».
2. **Un efecto por prompt.** Un prompt que pide hero, botones y galería a la vez produce tres cosas medias.
3. **Nombrar el contenido real** (textos, fotos y su licencia). Con lorem ipsum, el modelo rellena con estética
   genérica.
4. **Decir qué se conserva** del producto antes de decir qué se añade.
5. **Prohibir explícitamente** el atajo esperado del modelo.
6. **Terminar con criterios de aceptación** que una persona pueda comprobar en dos minutos.
7. **No pedir descargas** ni recursos remotos, y no citar marcas como referencia de estilo.
