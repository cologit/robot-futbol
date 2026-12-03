# Firmware

**Estado:** el firmware todavía no está subido a este repo. Esta carpeta define el contrato con el hardware.

- `pines.h`: asignación de pines y límites de seguridad. Incluirlo desde el programa.
- Plataforma prevista: ESP32 (Arduino/ESP-IDF) + **Bluepad32** para el mando PS3 (Bluetooth Classic).
- Lógica prevista:
  - Stick izquierdo Y = avance/retroceso, stick derecho X = giro (mezcla arcade). Configurable.
  - L2/R2 (analógicos) pueden dosificar la fuerza del golpe (duración del pulso dentro de los límites de `pines.h`).
  - Lista de mandos permitidos (allowlist de Bluepad32) por robot.
- PWM: LEDC del ESP32. Motores: PWM en una sola entrada del DRV8833, la otra fija. Aplicar siempre `duty_max = 6 V / V_bateria`.
- Leer VBAT con el divisor de la placa: `VBAT = Vpin / 0.242` (calibrar con tester; el ADC del ESP32 no es lineal en los extremos).

Reglas de seguridad: ver la sección correspondiente del README principal (failsafe, corte por batería baja, límites de pateadores, nFAULT).
