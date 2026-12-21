---
name: joyeria-engastes
description: Parámetros exactos para construir engastes (garras, bisel, pavé) y relieves escultóricos/medallas en Blender con holguras reales de engastador.
---

# Especificaciones de Engaste y Relieve

## 1. Piedras de Referencia (`99_Piedra_Ref`)
- Crea siempre una malla guía de la gema con sus proporciones reales (talla brillante estándar: altura total ≈ `60%` del diámetro; filetín ≈ `3%` del diámetro).
- Coloca el filetín de la piedra alineado con el asiento del engaste.

## 2. Reglas por Tipo de Engaste
- **Engaste en Garras (4 o 6 garras):**
  - El diámetro exterior del círculo de garras debe permitir que la piedra entre en el tercio interior de cada garra (`solape del 30–35%` del diámetro de la garra sobre el filetín).
  - Altura de garra sobre el filetín: dejar `1.2 mm` extra de poste vertical para que el engastador rebaje y doble sobre la corona.
- **Engaste en Bisel (Chatón cerrado):**
  - Holgura interior del asiento respecto a la piedra: `+0.05 mm` de radio (`+0.10 mm` en diámetro total).
  - Grosor de pared del bisel: `0.75 mm` a `0.90 mm`, sobresaliendo `0.60 mm` por encima del filetín para batir el metal.
- **Relieves y Medallas:**
  - Base plana posterior perfectamente nivelada en `Z = 0`.
  - Altura máxima del bajorrelieve: entre `0.8 mm` y `1.8 mm` sobre la base.
  - Evita contrasalidas (undercuts) pronunciadas si la pieza va a llevar molde de silicona.
