---
name: joyeria-impresion-resina
description: Orientación, parámetros y base sin deformar para imprimir joyas en la Anycubic Photon clásica con resina calcinable Siraya Cast. Úsala SIEMPRE después de exportar el STL y antes de laminar, o si una impresión sale con líneas, con la base ensanchada o despegada.
---

# Impresión en resina: Anycubic Photon clásica + Siraya Cast

Va después de `joyeria-base-cad` (malla auditada y STL con su contracción). Aquí no se cambia el diseño: se decide cómo se coloca y con qué parámetros se imprime. Fuentes y dudas en `referencias/fuentes-impresion.md`.

## 1. Datos de la máquina
- Píxel 0,047 mm. Capa de 0,025 a 0,1 mm. Volumen 115 x 65 x 155 mm.
- Pregunta una sola vez, si no se sabe, qué Cast usa (Purple, True Blue, Royal Blue...), con qué altura de capa y con qué programa lamina. Si no responde: 0,05 mm y Chitubox, y dilo.

## 2. Inclinación para que no salgan líneas
Ángulos medidos **desde la plataforma**: 0 es tumbada, 90 es de pie.

- **Cara plana:** ángulo = arctan(altura de capa ÷ píxel). A 0,05 mm, **47°**; a 0,025 mm, **28°**. Así cada capa avanza un píxel justo y el escalón es regular.
- Solo vale si la pieza gira **en línea con los bordes de la pantalla**, no en diagonal.
- Con capa de 0,05 mm, evita dejar una cara vista entre 1° y 28°: ahí cada escalón ocupa más de 2 píxeles y es donde más se marca.
- **En curvas no hay ángulo perfecto** (aros, relieves): siempre queda alguna zona casi paralela a la capa. Se elige dónde cae, y se lleva a lo que menos se ve o mejor se lima.

| Pieza | Punto de partida a 0,05 mm | Soportes en |
| --- | --- | --- |
| Medalla, pin o placa plana | 47°, cara vista hacia arriba | dorso y canto inferior |
| Anillo con piedra o garras | 30° desde la posición de pie, cabeza arriba | parte baja del aro |
| Sello o anillo con cara plana y pesada | de 30 a 45°, cabeza arriba; manda la cara plana | parte baja del aro |
| Alianza lisa | 30° desde la posición de pie | un solo lado del aro, por fuera |

La fila de medallas sale de la fórmula; las demás son [orientativo]. **Calcula siempre la pieza real:**

```powershell
$blender = "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"
& $blender -b -P orientar_pieza.py -- stl="C:\ruta\pieza.stl" tipo=anillo
& $blender -b -P orientar_pieza.py -- stl="C:\ruta\medalla.stl"
```

Los scripts están en `scripts/`. Con Blender abierto: `runpy.run_path(RUTA, init_globals={"OPCIONES": {"stl": ..., "tipo": "anillo"}}, run_name="__main__")`.

- En el script, 0° es como está modelada: la medalla tumbada y **el anillo de pie**.
- Compara de 0 a 90°, enseña líneas, soportes en la zona vista, superficie por capa y horas, y guarda un STL ya girado y elevado 5 mm. El original no se toca.
- Si la capa es de 0,025 mm, añade `capa=0.025`. Para imponer un ángulo, `inclinacion=40`.
- `SIN ORIENTAR`: no cabe sin poner soportes en lo que se ve. Díselo, no fuerces el ángulo.
- El porcentaje de líneas sirve para comparar posturas de la misma pieza, no predice el acabado. Las horas son una estimación.
- El criterio de Jesús manda sobre el cálculo.
- Cuida además: antialiasing activado, y nada de huecos en forma de copa mirando a la pantalla (hacen ventosa).

## 3. Parámetros de partida (Siraya Cast en la Photon original)

| Parámetro | Valor | Origen |
| --- | --- | --- |
| Altura de capa | 0,05 mm | guía de Siraya |
| Exposición normal | 18 s | guía de Siraya |
| Capas de base | 5 | guía de Siraya |
| Exposición de base | 80 s | guía de Siraya |
| Elevación | menos de 50 mm/min | guía de Siraya |
| Resina | 25-35 °C, agitada y removida | guía de Siraya |
| Soportes | medios o más, punta gruesa | Siraya |

Son para **arrancar**, no definitivos: cambian con el desgaste de la pantalla, la temperatura y el color de la resina. Para 0,025 mm no hay valor oficial localizado: hay que calibrar, no lo inventes. Si Jesús tiene un perfil que le funciona, ese manda.

## 4. Que la cara pegada a la plataforma no se deforme
La base se ensancha ("pata de elefante") por dos motivos: las primeras capas llevan mucha más luz y, al empezar cada una, la plataforma aún está escurriendo resina.

**Regla principal: ninguna cara vista ni con medida exacta va pegada a la plataforma.** Se eleva unos 5 mm y se apoya en soportes; así la deformación se queda en la balsa.

Si una pieza tiene que ir apoyada, ajusta en este orden y **cambia una sola cosa por prueba**:
1. Nivela la plataforma y trabaja con la resina templada.
2. Añade pausa antes de encender la luz en las primeras 20 capas: de 20 a 40 s [orientativo, probado por su autor en otra impresora]. En Chitubox es `Light-off delay`; comprueba con el cronómetro que la pausa ocurre con la plataforma ya quieta.
3. Baja la exposición de base poco a poco (80, 70, 60 s...) mientras no se despegue. Siraya Cast agarra peor que una resina normal: no saltes de golpe a valores de resina estándar.
4. Lo que quede, corrígelo en Chitubox con `Bottom Tolerance Compensation`, y sin capas de transición a la vez.
5. Último recurso: chaflán de 0,3-0,5 mm en el canto apoyado, solo si el diseño lo admite y Jesús lo aprueba [orientativo].

### Medirlo
`& $blender -b -P pieza_prueba.py -- salida="C:\ruta\prueba.stl"` crea una pieza de 10 x 15 x 10 mm. Se imprime **tal cual, apoyada y sin soportes**.

1. Lávala y sécala. Mide el ancho (10,00 mm) arriba, lejos de la base: es A.
2. Mide el mismo ancho en el borde pegado a la plataforma: es B.
3. **Deformación por lado = (B − A) ÷ 2.** Ejemplo: A 10,02 y B 10,32 dan 0,15 mm por lado.
4. Si pasa de 0,05 mm [orientativo], aplica el paso siguiente de la lista y repite.
5. A distinto de 10,00 no es problema de base: es exposición normal o contracción de la resina.
6. Mira las cuatro rampas (60, 47, 20 y 28°) con luz rasante: enseñan qué ángulo marca menos en su máquina.

Apunta fecha, color de resina, temperatura, parámetros, A y B. Lo que mida Jesús sustituye a los valores de esta guía.

## 5. Después de imprimir
- Guantes: la resina sin curar irrita y puede causar alergia.
- Lava 3-4 min con etanol de 95 % o isopropílico y pincel. Seca del todo; si queda brillo o tacto pegajoso, repite.
- Cura 10 min o más, 5 más si es grande. No bajo el agua.
- Quita los soportes con cuidado: la pieza sale blanda. Los soportes no hacen de bebedero.
- Quemado: sigue la guía de Siraya y la del revestimiento; está enlazada en las referencias.

## 6. Si algo sale mal

| Qué se ve | Primero prueba |
| --- | --- |
| Líneas en una cara plana | ángulo de la fórmula y giro alineado con la pantalla |
| Bandas a una altura concreta | más soportes y menos velocidad de elevación |
| Base ensanchada | punto 4, en orden |
| Se despega de la plataforma | nivelar, templar la resina, subir la exposición de base |
| Detalle comido o garras gordas | bajar la exposición normal de segundo en segundo |
| Pieza que se cae de los soportes | puntas más gruesas y más soportes |

## 7. Al entregar
Di: ángulo elegido y por qué, dónde van los soportes, altura y horas aproximadas, y qué parámetros son de partida y cuáles ha medido Jesús.
