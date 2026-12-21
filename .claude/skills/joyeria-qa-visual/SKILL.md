---
name: joyeria-qa-visual
description: Genera renders de control de una joya en Blender desde 6 ángulos (frontal, perfil, superior, 3/4, trasera e inferior), más un detalle opcional, para que Claude la inspeccione visualmente antes de aprobarla. Úsala tras crear o modificar geometría y siempre antes de exportar.
---

# Protocolo de Control Visual (QA)

1. Tras generar o modificar la geometría, ejecuta `scripts/render_vistas.py` en Blender.
2. El script guarda `vista_frontal.png`, `vista_perfil.png`, `vista_superior.png`, `vista_3_4.png`, `vista_trasera.png` y `vista_inferior.png` en la carpeta temporal del sistema (`qa_joya`). Encuadra la pieza solo, pone su propia luz y deja la escena como estaba.
3. **Abre y mira las imágenes una a una.** Que el script termine sin errores no significa que la pieza esté bien.
4. Si detectas algún defecto visual, corrige el modelado y repite el QA antes de entregar.
5. Di qué has mirado y qué has visto. Si algo no se aprecia, saca un detalle en vez de darlo por bueno.

```python
import runpy
RUTA = r"RUTA_DE_LA_SKILL/scripts/render_vistas.py"
r = runpy.run_path(RUTA, init_globals={"OPCIONES": {"detalle": "03_Garras"}}, run_name="__main__")
print(r["ARCHIVOS"])
```

- `detalle`: nombre de un objeto. Añade `vista_detalle.png` encuadrada en él.
- `resolucion`: lado de la imagen en píxeles (1000).
- Colores: `01` gris, `02` azul, `03` naranja, `04` verde, `99` piedra en rosa.
- La cámara no tiene perspectiva, y el script indica cuántos milímetros abarca cada imagen: sirve para estimar tamaños.
- Usa el motor Workbench, que necesita tarjeta gráfica. En Windows con Blender abierto funciona sin tocar nada.

## Qué Buscar

**En todas las piezas**
- Intersecciones sucias o booleanas con artefactos en el aro.
- Partes que parecen unidas en una vista y en otra se ven separadas.
- Facetas visibles en curvas que deberían ser lisas.
- Proporciones: ¿se lee la pieza de un vistazo, reduciéndola a su tamaño real?

**Anillos con piedra**
- Garras flotantes o desalineadas respecto a la piedra (`vista_superior` y `vista_detalle`).
- Engaste apoyado de verdad en el aro (`vista_perfil` y `vista_frontal`).
- Culata que asoma por el interior (`vista_inferior` y `vista_frontal`).

**Medallas y colgantes**
- La cara está en `vista_superior`; el dorso, en `vista_inferior`: debe verse plano, sin relieve que lo atraviese.
- Asas de colgante demasiado finas, cerradas o descentradas.
- Relieve por encima del canto (`vista_perfil`).
- Texto del derecho y legible; rostro y manos reconocibles.

El control visual no sustituye a `auditar_malla.py`: uno ve la forma y el otro mide espesores, talla y malla cerrada. Hacen falta los dos.
