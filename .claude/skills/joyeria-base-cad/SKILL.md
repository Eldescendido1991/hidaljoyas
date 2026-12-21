---
name: joyeria-base-cad
description: Reglas técnicas, medidas de taller en España/UE (tallas Tatum), tolerancias de fundición, auditoría automática de mallas y exportación a STL para impresión 3D en Blender. Úsala SIEMPRE antes de crear, modificar o exportar cualquier joya (anillo, medalla, colgante, pin).
---

# Reglas de Taller y Geometría 3D

Las medidas de esta skill son las del taller de Jesús: no las cambies por tu cuenta. Las marcadas **[orientativo]** son genéricas: pregúntale su valor la primera vez que hagan falta.

## 0. Orden de Trabajo
1. **Ficha antes de modelar:** tipo de pieza, medida total, talla (si es anillo), piedras con su diámetro real, metal y si se imprime para fundir directo o para hacer caucho. Pregunta solo lo que falte y no puedas deducir.
2. **Escena** con las unidades y los nombres del punto 1.
3. **Volumen general** a medida real. Comprueba tamaño y silueta con `joyeria-qa-visual` antes de meter detalle.
4. **Piedras y engastes** con `joyeria-engastes`.
5. **Detalle y relieve.**
6. **Auditoría, control visual y exportación** (puntos 4 y 5).
7. **Orientación e impresión** con `joyeria-impresion-resina`.

Si la pieza se esculpe en ZBrush, la guía es `medallas-relieve-cofrade`; su STL se puede importar en Blender y pasar por los puntos 4 y 5 de esta skill.

## 1. Configuración Obligatoria de Escena
- **Unidades:** Milímetros reales (`1 unidad Blender = 1 mm`, `unit_settings.scale_length = 0.001` y `length_unit = 'MILLIMETERS'`).
- **Ejes y Origen:** Centro geométrico o centro del aro en `(0, 0, 0)`. Vista frontal hacia `-Y`, altura hacia `+Z`.
- **Medallas, colgantes planos y pins:** excepción. Se modelan tumbados, con el dorso en `Z = 0`, la cara hacia `+Z` y centrados en X e Y. Su cara se ve en `vista_superior`, no en la frontal.
- **Jerarquía limpia:** Separa cada parte en objetos nombrados (`01_Aro`, `02_Chaton`, `03_Garras`, `04_Relieve`, `99_Piedra_Ref`) dentro de una colección con el nombre de la referencia.
- **El nombre decide el espesor que exige la auditoría:** usa palabras como `Aro`, `Base`, `Medalla`, `Colgante`, `Cuerpo`, `Chaton`, `Bisel`, `Garras`, `Alambre`, `Granos`, `Asa`, `Reasa`, `Relieve` o `Texto`.
- **Las partes se solapan, no se rozan:** mete cada una al menos `0.1 mm` dentro de la vecina [orientativo]. Dos caras justo en el mismo plano rompen la unión.
- **Cortadores booleanos y pruebas:** ocúltalos o ponles prefijo `QA_`. Lo oculto no se audita ni se exporta.

## 2. Estándares de Fabricación (Plata 925 / Oro 18k)
- **Espesor mínimo estructural:** `0.85 mm` en cuerpos de anillo y bases de medalla/colgante. Nunca bajar de `0.65 mm` en detalles decorativos. Única excepción: los granos de pavé (ver `joyeria-engastes`).
- **Alambres y garras:** Diámetro bruto mínimo `0.95 mm` (para quedar en `0.80 mm` tras repaso y pulido).
- **Asas y reasas (colgantes/medallas):** Grosor mínimo de hilo `1.1 mm` y paso interior mínimo `2.5 mm` para cadenas estándar.
- **Tallas de anillo (España / Tatum):** Usa la fórmula `Diámetro interior (mm) = (Talla + 40) / π` (ej. Talla 12 = `16.55 mm`, Talla 14 = `17.19 mm`, Talla 16 = `17.83 mm`).
- **Contracción de fundición:** Preguntar antes de exportar el STL definitivo si se aplica factor de escalado compensatorio (`+1.5%` a `+2.5%`). Valor habitual de Jesús: factor `1.02` (`+2%`); propónselo y espera su confirmación.

## 3. Modelar para Imprimir y Fundir
- **Curvas lisas:** aros con 128 segmentos o más; hilos y garras con 32 [orientativo]. Las facetas se ven en el metal pulido.
- **Bordes vivos:** suaviza las aristas exteriores con un bisel de `0.1` a `0.2 mm` [orientativo].
- **Encuentros con radio:** evita pasar de golpe de una zona gruesa a una fina; un radio en la unión ayuda a que el metal llene bien.
- **Sin huecos cerrados:** un vaciado interior sin salida atrapa resina. Ábrelo por el dorso.
- **Detalle que sobreviva al pulido:** exagera un poco los rasgos y surcos bajos.
- **Escultura densa:** por encima de unos 600.000 triángulos la auditoría no busca autointersecciones. Reduce la malla con el modificador Decimate sin perder detalle visible.
- **Orientación, soportes y bebederos:** no los añadas al modelo salvo que Jesús lo pida. La inclinación, los parámetros y la base sin deformar están en `joyeria-impresion-resina`.

## 4. Verificación Automática Obligatoria
Antes de dar por terminado el modelo o exportar `.stl` / `.3mf`:
1. Ejecuta `scripts/auditar_malla.py` dentro de Blender.
2. Si reporta errores, corrígelos y repite. No sigas con errores pendientes ni bajes los mínimos del script para que pase.
3. Lee también los avisos y cuéntale a Jesús los que dejes sin resolver.
4. Pasa el control de `joyeria-qa-visual`.

```python
import runpy
RUTA = r"RUTA_DE_LA_SKILL/scripts/auditar_malla.py"
r = runpy.run_path(RUTA, init_globals={"OPCIONES": {"talla": 14}}, run_name="__main__")
print(r["RESULTADO"]["ok"])
```

Pon siempre `talla` en los anillos. Usa `piezas_separadas: 1` solo si la pieza lleva partes sueltas a propósito, como una reasa móvil.

| Qué comprueba | Cómo se arregla |
| --- | --- |
| Unidades y escala sin aplicar | Ajusta la escena; `Ctrl+A` > Escala |
| Malla abierta, aristas o vértices sueltos | Cierra huecos, une por distancia, borra caras internas |
| Normales hacia dentro | Modo edición, `Shift+N` |
| Partes que no se tocan | Acércalas hasta que se solapen |
| Espesor por debajo del mínimo | Engorda la zona de las coordenadas que indica |
| Diámetro interior distinto de la talla | Corrige el aro con la fórmula del punto 2 |

**Lo que no comprueba:** contrasalidas, paso interior de las asas, altura del relieve, holgura de la piedra y zonas donde se juntan dos partes. Eso se revisa a ojo y con las medidas de `joyeria-engastes`.

## 5. Exportación
1. **Pregunta la contracción** (punto 2), proponiendo su `+2%` habitual. El script no exporta sin ella. Se escribe en %: el factor `1.02` es `contraccion: 2`.
2. Ejecuta `scripts/exportar_stl.py`: repite la auditoría, une todas las partes en un solo cuerpo, aplica la contracción y guarda el STL en milímetros. No toca la escena y deja fuera lo que lleve `99_` o `QA_` y lo oculto.
3. Dile a Jesús la ruta del archivo, la medida final, la contracción aplicada y el peso orientativo.

```python
r = runpy.run_path(r"RUTA_DE_LA_SKILL/scripts/exportar_stl.py",
                   init_globals={"OPCIONES": {"contraccion": 2.0, "talla": 14}}, run_name="__main__")
```

- No escales la pieza a mano para compensar: la contracción se aplicaría dos veces. Pregunta también si el programa de la impresora ya compensa.
- La talla se comprueba **antes** de la contracción, así que el aro del STL medirá más que la talla pedida. Es correcto.
- El peso usa densidades orientativas (plata 925: 10,36 g/cm³; oro 18k amarillo: 15,5) y no cuenta bebederos ni lima.

**Sin sesión abierta de Blender, desde PowerShell en Windows** (cambia la versión por la instalada):
```powershell
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b pieza.blend -P auditar_malla.py -- talla=14
```
