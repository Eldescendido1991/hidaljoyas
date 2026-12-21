---
name: joyeria-base-cad
description: Reglas técnicas, medidas de taller en España/UE (tallas Tatum), tolerancias de fundición y auditoría automática de mallas 3D en Blender. Úsala SIEMPRE antes de crear, modificar o exportar cualquier joya.
---

# Reglas de Taller y Geometría 3D

## 1. Configuración Obligatoria de Escena
- **Unidades:** Milímetros reales (`1 unidad Blender = 1 mm`, `unit_settings.scale_length = 0.001` y `length_unit = 'MILLIMETERS'`).
- **Ejes y Origen:** Centro geométrico o centro del aro en `(0, 0, 0)`. Vista frontal hacia `-Y`, altura hacia `+Z`.
- **Jerarquía limpia:** Separa cada parte en objetos nombrados (`01_Aro`, `02_Chaton`, `03_Garras`, `04_Relieve`, `99_Piedra_Ref`) dentro de una colección con el nombre de la referencia.

## 2. Estándares de Fabricación (Plata 925 / Oro 18k)
- **Espesor mínimo estructural:** `0.85 mm` en cuerpos de anillo y bases de medalla/colgante. Nunca bajar de `0.65 mm` en detalles decorativos.
- **Alambres y garras:** Diámetro bruto mínimo `0.95 mm` (para quedar en `0.80 mm` tras repaso y pulido).
- **Asas y reasas (colgantes/medallas):** Grosor mínimo de hilo `1.1 mm` y paso interior mínimo `2.5 mm` para cadenas estándar.
- **Tallas de anillo (España / Tatum):** Usa la fórmula `Diámetro interior (mm) = (Talla + 40) / π` (ej. Talla 12 = `16.55 mm`, Talla 14 = `17.19 mm`, Talla 16 = `17.83 mm`).
- **Contracción de fundición:** Preguntar antes de exportar el STL definitivo si se aplica factor de escalado compensatorio (`+1.5%` a `+2.5%`).

## 3. Verificación Automática Obligatoria
Antes de dar por terminado el modelo o exportar `.stl` / `.3mf`:
1. Ejecuta `scripts/auditar_malla.py` dentro de Blender.
2. Si reporta errores (escala no aplicada, bordes *non-manifold* o vértices sueltos), corrígelos antes de continuar.
3. Oculta o excluye cualquier objeto con prefijo `99_` antes de exportar el archivo final.
