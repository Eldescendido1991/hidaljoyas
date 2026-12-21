---
name: joyeria-qa-visual
description: Genera renders de control desde 4 ángulos (superior, frontal, perfil y 3/4) para que Claude inspeccione visualmente la joya antes de aprobarla.
---

# Protocolo de Control Visual (QA)

1. Tras generar o modificar la geometría, ejecuta `scripts/render_vistas.py` en Blender.
2. El script guardará 4 imágenes (`vista_frontal.png`, `vista_perfil.png`, `vista_superior.png`, `vista_3_4.png`) en la carpeta temporal del sistema (`qa_joya`).
3. Inspecciona visualmente esas 4 imágenes buscando:
   - Garras flotantes o desalineadas respecto a la piedra.
   - Intersecciones sucias o booleanas con artefactos en el aro.
   - Asas de colgante demasiado finas, cerradas o descentradas.
4. Si detectas algún defecto visual, corrige el modelado y repite el QA antes de entregar.
