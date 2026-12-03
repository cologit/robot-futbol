# Generador de QR con logo UTN (huella de KiCad)

Convierte cualquier link en una **huella de KiCad** (`.kicad_mod`): un QR con el logo de la UTN en el centro que se sigue leyendo perfecto con el celular.

## Usar

**Doble clic en `Generar_QR_UTN.bat`** (necesita Python 3 instalado; no hace falta instalar nada más: la librería de QR viene en `segno_vendor.zip`). Te pregunta:

1. El link.
2. Capa: `F.SilkS` (serigrafía, por defecto) o `B.Cu` (cobre espejado + apertura de máscara, se lee mirando la placa por abajo).
3. Tamaño del módulo (0.6 mm por defecto → un QR de 37×37 módulos mide ≈ 22 mm).
4. Nombre de la huella.
5. Si querés copiarla **automáticamente a tu librería de KiCad** (`.pretty`). Recuerda la carpeta elegida para la próxima vez (`qr_utn_config.json`).

Deja en la misma carpeta el `.kicad_mod` y una vista previa `.svg` (abrila en el navegador y probala con el celular antes de fabricar).

Por línea de comandos:

```
python qr_utn.py https://github.com/usuario/repo --nombre QR_MiRepo --capa F.SilkS --instalar "D:\ruta\Images.pretty"
```

## Hacer un .exe (opcional)

`Crear_EXE.bat` instala PyInstaller y genera `Generar_QR_UTN.exe` (un solo archivo, funciona sin Python). Hay que correrlo una vez en Windows.

## Detalles

- Corrección de errores **H (30 %)**. El rectángulo central borrado para el logo se limita al 15 % del área del QR.
- El logo son polígonos vectoriales tomados de `UTN-logo-11x11.kicad_mod`.
- Si el link es largo, el QR crece. Para 40 caracteres da versión 5 (37×37).
- En KiCad: después de copiar la huella, cerrá y abrí el editor de PCB (o actualizá la librería) para verla.
- Librería de QR: [segno](https://github.com/heuer/segno) (BSD), incluida en `segno_vendor.zip` (`LICENSE_segno.txt`).
