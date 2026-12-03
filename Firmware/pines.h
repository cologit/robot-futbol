// pines.h - Asignacion de pines del robot de futbol (ESP32-WROOM-32E-N4)
// Fuente de la verdad: KiCad/RobotFutbol/RobotFutbol.kicad_sch (etiquetas entre bloques).
// Si cambias el esquematico, actualiza este archivo.
#pragma once

// --- Motores: modulo DRV8833 (OUT1/OUT2 = motor izquierdo, OUT3/OUT4 = motor derecho) ---
// Cada entrada lleva 1 kohm en serie en la placa. PWM en UNA entrada, la otra en 0/1.
// IN1 IN2: 1 0 = avance, 0 1 = reversa, 1 1 = freno, 0 0 = libre.
#define PIN_DRV_IN1   25   // motor izquierdo
#define PIN_DRV_IN2   26   // motor izquierdo
#define PIN_DRV_IN3   32   // motor derecho
#define PIN_DRV_IN4   33   // motor derecho
#define PIN_DRV_SLEEP 27   // nSLEEP/EEP: llega al modulo solo si el puente SJ_SLP esta cerrado. Pulldown 100k en placa.
#define PIN_DRV_FAULT 13   // nFAULT/ULT: activo en BAJO (pull-up 10k a 3V3 + 10k en serie)

// --- Pateadores (3 solenoides 6 V, MOSFET IRLZ44N, compuerta activa en ALTO, pulldown 100k) ---
#define PIN_KICK_L    19   // izquierdo
#define PIN_KICK_R    23   // derecho
#define PIN_KICK_C    16   // central

// --- Medicion ---
#define PIN_VBAT_ADC  34   // ADC1, solo entrada. Divisor 47k/15k: Vpin = 0.242 * VBAT (2.03 V con 8.4 V)
#define PIN_ISENSE    35   // ADC1, solo entrada. Sensor de corriente OPCIONAL (DNP): 0.57 V por amperio de shunt, fondo de escala ~5.8 A

// --- Encoders (resistencias pull-up 10k DNP: poblar solo si se usan) ---
#define PIN_ENC_L_A   36   // solo entrada
#define PIN_ENC_L_B   39   // solo entrada
#define PIN_ENC_R_A    4
#define PIN_ENC_R_B   17

// --- I2C (pull-ups 4k7 DNP) ---
#define PIN_I2C_SDA   21
#define PIN_I2C_SCL   22

// --- Indicadores ---
#define PIN_LED_STATUS 2   // LED rojo con 330 ohm a GND (activo en alto) - pin de strapping, no forzar nivel
#define PIN_LED_R     14   // LED RGB catodo comun, 680 ohm por canal
#define PIN_LED_G      5   // (IO5 es pin de strapping)
#define PIN_LED_B     15   // (IO15 es pin de strapping)

// --- Sin conectar / reservados ---
// IO12: solo punto de test (TP_GPIO12). Es pin de strapping (MTDI): no conectar nada que lo suba al arrancar.
// IO18: libre (no conectado).
// IO0: boot (pull-up 10k + header BOOT). EN: reset (RC 10k/1uF + header RESET).
// UART0 (IO1 TX, IO3 RX) va al header del CP2102 con 220 ohm en serie.

// --- Limites de seguridad (ver Firmware/README.md) ---
#define VMOTOR_NOMINAL_V   6.0f    // motores TT de 6 V: duty_max = VMOTOR_NOMINAL_V / V_bateria
#define VBAT_CORTE_V       6.6f    // por debajo: motores y pateadores a cero (bateria 2S, BMS en la bateria)
#define FAILSAFE_MS        400     // sin datos del mando por mas de esto: todo a cero
#define KICK_PULSO_MS      15      // pulso tipico del pateador (15-30 ms)
#define KICK_ENFRIAR_MS    1000    // enfriamiento minimo entre pulsos del mismo pateador
