# Robot de fútbol (≤ 20 cm) — Beca de Robótica, UTN FRP

Robot de fútbol impreso en 3D, controlado con un mando de PS3 por Bluetooth. Este repositorio tiene **todo lo necesario para fabricar, modificar y programar la placa**: proyecto de KiCad, asignación de pines, notas de firmware, puesta en marcha y herramientas.

> **Si sos una IA (o le vas a pasar esta carpeta a una):** leé primero este README completo, después `Firmware/pines.h` (mapa de pines) y por último `KiCad/RobotFutbol/RobotFutbol.kicad_sch` (la fuente de la verdad del circuito). Antes de cambiar el firmware, leé la sección **Reglas de seguridad**: hay límites que protegen motores, batería y componentes.

## Cómo está armado

| Parte | Elección |
|---|---|
| Microcontrolador | **ESP32-WROOM-32E-N4** soldado directo a la placa (SMD, cara de cobre). Se eligió el ESP32 *original* porque el mando PS3 usa Bluetooth Classic, que el C3/S3 no tienen. |
| Mando | PS3 (DualShock 3) con **Bluepad32** (lista de mandos permitidos para que cada robot responda solo al suyo). |
| Alimentación | Batería **2S 18650** con BMS en la batería (6.0–8.4 V). La placa recibe VBAT/GND por header 2.54 mm y tiene un interruptor general (≥ 3 A, o jumper). |
| Reguladores | **Mini 360** ajustado a 5.00 V → **AMS1117-3.3** para el ESP32. Los motores **no** cuelgan del Mini 360: van directo de VBAT. |
| Motores | 2 motores TT de 6 V con módulo **DRV8833** (placa roja) alimentado desde VBAT. El firmware limita el PWM: `duty_max = 6 V / V_bateria`. |
| Pateadores | 3 solenoides 6 V (TAU-0530B) manejados por **IRLZ44N** + diodo 1N4007, 470 µF LESR sobre la alimentación de los pateadores. |
| Sensado | Divisor de batería a ADC (IO34). Sensor de corriente **opcional** (DNP): shunt 0.1 Ω + LM358 → ADC (IO35). Encoders e I2C: pines previstos, resistencias DNP. |
| Indicadores | LED de estado rojo, LED RGB cátodo común. |
| Placa | **Una sola cara** (cobre abajo, componentes THT arriba), pensada para fabricarse en casa (láser ~0.1 mm). Las únicas piezas SMD (ESP32 y AMS1117) van del lado del cobre. |

Puentes de soldadura (**SJ1…SJ8 + SJ_SLP**) quedan abiertos al principio para poner en marcha la placa por etapas.

## Contenido del repositorio

```
KiCad/RobotFutbol/     Proyecto KiCad 9 (esquemático, PCB, huellas y símbolos propios)
KiCad/Huellas/         Huellas del QR de este repo (serigrafía F.SilkS y variante en cobre B.Cu)
Firmware/pines.h       Mapa de pines + constantes de seguridad
Firmware/README.md     Notas y reglas para el firmware
Herramientas/QR_UTN/   Generador de QR con el logo UTN → huella de KiCad
docs/                  Investigación previa (parte quedó superada, ver nota abajo)
```

`docs/Investigacion_previa_pines_y_compatibilidad.md` es la investigación del 30/11/2026, **previa al diseño final**. Sirve de contexto (Bluepad32, mandos PS3, por qué ESP32 original), pero donde contradiga al esquemático o a este README, **manda el esquemático**: por ejemplo, ahí se proponía quitar el Mini 360 y llegar a un ESP32-C3; el diseño final usa Mini 360 → AMS1117 para el ESP32 y motores directos de la batería.

## Mapa de pines (resumen)

Detalle completo, con comentarios, en `Firmware/pines.h`.

| Función | GPIO | Función | GPIO |
|---|---|---|---|
| DRV8833 IN1 / IN2 (motor izq.) | 25 / 26 | Pateador izq. / der. / central | 19 / 23 / 16 |
| DRV8833 IN3 / IN4 (motor der.) | 32 / 33 | Batería (ADC) | 34 |
| nSLEEP (vía SJ_SLP) | 27 | Corriente (ADC, opcional) | 35 |
| nFAULT (activo en bajo) | 13 | Encoder izq. A / B | 36 / 39 |
| LED estado (rojo) | 2 | Encoder der. A / B | 4 / 17 |
| LED RGB R / G / B | 14 / 5 / 15 | I2C SDA / SCL | 21 / 22 |
| GPIO12 | solo punto de test | GPIO18 | libre |

UART0 (IO1/IO3) va al header del CP2102; IO0 = boot, EN = reset. Pines de *strapping* (IO0, 2, 5, 12, 15): no forzar niveles al arrancar. IO34/35/36/39 son solo entrada.

## Reglas de seguridad para el firmware

1. **Límite de PWM de motores:** `duty_max = 6 V / V_bateria` (motores de 6 V alimentados con 6.0–8.4 V).
2. **Failsafe:** si no llegan datos del mando durante más de ~400 ms, motores y pateadores a cero.
3. **Batería baja:** por debajo de ~6.6 V (2S), apagar motores y pateadores (el BMS corta más abajo, esto protege antes).
4. **Pateadores:** pulso de 15–30 ms y enfriamiento ≥ 1 s por pateador. Verificar la resistencia real de la bobina (≈ 10 Ω → ≈ 0.84 A de pico con 8.4 V).
5. **nFAULT (IO13)** en bajo: poner todo a cero y no rearmar hasta revisar.
6. Al arrancar, todas las salidas a nivel seguro (motores libres, pateadores en 0) **antes** de iniciar Bluetooth.
7. Si se puebla el sensor de corriente: `I_total = I_shunt / duty`, calibrar el offset en reposo.

## Puesta en marcha (placa nueva)

Con **todos los puentes SJ abiertos**:

1. Comprobar continuidad VBAT–GND (que no haya corto). Conectar la batería y medir VBAT en `TP_VBAT`.
2. Cerrar **SJ1** → ajustar el Mini 360 a **5.00 V** → cerrar **SJ2** (medir los 5 V del LDO) → cerrar **SJ3** (medir 3V3).
3. Programar por UART (BOOT a GND, reset EN–GND). Probar LEDs y lectura de VBAT.
4. Cerrar **SJ4** (VM del DRV8833). Medir nFAULT con tester; cerrar **SJ_SLP** solo si se cortó el puente J2 del módulo.
5. Probar motores con duty bajo.
6. Cerrar **SJ6** y probar un pateador con pulso corto (15 ms).
7. Opcional: **SJ7** y poblar LM358 y el resto del bloque de sensado. **SJ5** saca 5 V auxiliares. **SJ8** (5 V del CP2102): cerrar **solo con la batería desconectada**.

Capacitores LESR (C1/C3 y el de los pateadores): medir ESR, máximo 0.1 Ω donde lo indica el esquemático.

## Abrir el proyecto de KiCad

- Abrir `KiCad/RobotFutbol/RobotFutbol.kicad_pro` con **KiCad 9**.
- El PCB ya trae embebidas sus huellas. Para editar el esquemático/huellas hacen falta además las bibliotecas externas que lista `fp-lib-table`: `Espressif` ([Espressif-KiCad-Libraries](https://github.com/espressif/kicad-libraries)) y una biblioteca personal `mi biblioteca` (de ahí sale, por ejemplo, la resistencia vertical `R_Axial_DIN0204_L3.6mm_D1.6mm_P2.54mm_Vertical`). Ajustá las rutas en *Preferencias → Gestionar bibliotecas de huellas* si no existen en tu PC.
- Las huellas/símbolos propios del proyecto están en `RobotFutbol.pretty` y `RobotFutbol.kicad_sym`.

## Fabricar

- Una cara, cobre abajo. Componentes THT por arriba, ESP32 y AMS1117 soldados del lado del cobre.
- Puntos de test (`TP_*`) y puentes (`SJ*`) son pads solo en cobre inferior.
- Antena del ESP32 hacia el borde de la placa, lejos del Mini 360, la batería y los motores. Pad central de GND del ESP32: 4–5 puentes de alambre y lijar el cobre de abajo.
- Verificá con calibre la huella del Mini 360 (las dimensiones se tomaron aproximadas).

## Herramienta: QR con logo UTN

`Herramientas/QR_UTN/` genera, para cualquier link, un QR con el logo de la UTN en el centro (corrección de errores H, se lee con el celular) como huella de KiCad lista para usar. Ver `Herramientas/QR_UTN/README.md`.

## Contribuir / modificar

1. Descargá el repo (`Code → Download ZIP` o `git clone`).
2. Pasale la carpeta a tu IA de preferencia: este README + `Firmware/pines.h` + el esquemático alcanzan para tener todo el contexto.
3. Si cambiás el circuito, actualizá `Firmware/pines.h` y la tabla de este README.

Autor: Joaquín (@cologit) — Ingeniería Electrónica, UTN Facultad Regional Paraná.
