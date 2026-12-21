---
name: joyeria-engastes
description: Parámetros exactos para construir engastes (garras, bisel, pavé) y relieves escultóricos/medallas en Blender con holguras reales de engastador. Úsala al colocar piedras, hacer chatones o garras, o modelar una medalla con relieve.
---

# Especificaciones de Engaste y Relieve

Aplica antes las reglas de `joyeria-base-cad`. Las medidas son las del taller de Jesús; las marcadas **[orientativo]** son genéricas y hay que confirmarlas con él la primera vez.

## 1. Piedras de Referencia (`99_Piedra_Ref`)
- Crea siempre una malla guía de la gema con sus proporciones reales (talla brillante estándar: altura total ≈ `60%` del diámetro; filetín ≈ `3%` del diámetro).
- Coloca el filetín de la piedra alineado con el asiento del engaste.
- Reparto del `60%` que usa el script [orientativo]: corona `14.5%`, filetín `3%`, pabellón `42.5%`; tabla `57%` del diámetro.
- Pide el diámetro real medido con calibre. Si hay varias piedras, usa la mayor del lote.

## 1b. Crear Piedra y Engaste con el Script
Para brillantes redondos en garras o bisel, no lo modeles a mano: usa `scripts/crear_engaste.py`, que ya aplica las medidas del punto 2.

```python
import runpy
RUTA = r"RUTA_DE_LA_SKILL/scripts/crear_engaste.py"
runpy.run_path(RUTA, init_globals={"OPCIONES": {"tipo": "garras", "garras": 4, "diametro": 5, "z": 13.1}},
               run_name="__main__")
```

- Opciones: `tipo` (`garras` o `bisel`), `diametro`, `garras` (4 o 6), `garra_d`, `pared`, y `x`, `y`, `z` del centro del filetín.
- El script dice cuánto baja el engaste desde el filetín. Con ese dato calcula `z` para que la galería inferior entre en el aro, y comprueba en `vista_perfil` que se tocan de verdad.
- Es un punto de partida: después adapta la base del engaste a la curva del aro.

## 2. Reglas por Tipo de Engaste
- **Engaste en Garras (4 o 6 garras):**
  - El diámetro exterior del círculo de garras debe permitir que la piedra entre en el tercio interior de cada garra (`solape del 30–35%` del diámetro de la garra sobre el filetín).
  - En números: centro de la garra a `radio de la piedra + 0.17 × diámetro de la garra`. Con piedra de `5 mm` y garra de `0.95 mm`, a `2.66 mm` del eje.
  - El `30–35%` está contrastado con fuentes del oficio. Al cortar el asiento, no pasar nunca del `50%` de la garra.
  - Altura de garra sobre el filetín: dejar `1.2 mm` extra de poste vertical para que el engastador rebaje y doble sobre la corona.
- **Engaste en Bisel (Chatón cerrado):**
  - Holgura interior del asiento respecto a la piedra: `+0.05 mm` de radio (`+0.10 mm` en diámetro total).
  - Grosor de pared del bisel: `0.75 mm` a `0.90 mm`, sobresaliendo `0.60 mm` por encima del filetín para batir el metal.
  - Apoyo bajo el filetín: `15%` del diámetro de la piedra, con la luz inferior abierta para limpiar y dejar pasar la luz [orientativo].
- **Pavé y Granos Compartidos (medidas contrastadas; ver `referencias/fuentes-engaste.md`):**
  - Separación entre filetines: `0.25 mm` por defecto; nunca menos de `0.15 mm`.
  - Grano: `0.50 mm` de diámetro **en el modelo**; nunca menos de `0.45 mm`. Es la única excepción a los `0.65 mm` de detalle: nombra el objeto `Granos` para que la auditoría aplique su propio mínimo.
  - Altura del grano sobre el filetín: `0.50` a `0.65 mm`. Más largo se parte al limpiar la cera o la resina.
  - Taladro bajo cada piedra: del `65%` al `75%` de su diámetro. Si se modela, `0.4 mm` de paso como mínimo y una profundidad de hasta el doble del diámetro; si no cumple, marca el centro y se taladra en metal.
  - Margen de metal a cada lado de la fila: `0.5 mm`.
  - En superficies curvas, orienta cada piedra según la normal y mide la separación en los filetines, que es donde se juntan.
  - Las fuentes no dan valores propios para plata: antes de la primera serie, funde una muestra pequeña.
- **Relieves y Medallas:**
  - Base plana posterior perfectamente nivelada en `Z = 0`, con la cara hacia `+Z`.
  - Espesor de la base: `0.85 mm` como mínimo, medido **sin** contar el relieve.
  - Altura máxima del bajorrelieve: entre `0.8 mm` y `1.8 mm` sobre la base.
  - Canto perimetral a la altura del punto más alto del relieve, o algo por encima, para protegerlo del roce [orientativo].
  - Comprime la profundidad: lo cercano (rostro, manos) arriba; lo lejano (fondo del manto), casi pegado a la base.
  - Hunde el relieve en la base al menos `0.1 mm`: si solo se apoya, la unión puede fallar.
  - Trazo mínimo de letras: `0.65 mm`, como cualquier detalle.
  - Evita contrasalidas (undercuts) pronunciadas si la pieza va a llevar molde de silicona.

## 3. Antes de Dar el Engaste por Bueno
- [ ] La piedra entra desde arriba sin chocar con el bisel ni con las galerías.
- [ ] La culata no asoma por dentro del aro ni toca el dedo.
- [ ] Garras a la misma altura y repartidas por igual.
- [ ] Hay sitio para que entre la herramienta de engastar entre piedra y piedra.
- [ ] Las holguras se han medido **antes** de aplicar la contracción de fundición.
