# Robot de fútbol (máx. 20×20×20 cm) — Investigación de compatibilidad y pines

Fecha: 30/11/2026. Estado: investigación previa al esquemático. Todo lo marcado **[verificado]** salió de una fuente citada al final; lo marcado **[mi estimación]** o **[a validar en banco]** NO está verificado.

---

## 0. Resumen: lo que cambia el diseño

1. **El ESP32-C3 NO puede hablar con un mando de PS3.** El DualShock 3 usa Bluetooth Classic (BR/EDR) y el C3 solo tiene BLE. Bluepad32 lo dice explícito: el único ESP32 con Classic es el ESP32 original (S3, C3, C6 y H2 no). **[verificado]**
2. **La sincronización por cable USB "robot ↔ mando" no se puede hacer desde el robot.** El DS3 solo se empareja por USB (el host le escribe la dirección "master"), y el C3 no puede ser host USB. El ESP32 original directamente no tiene periférico USB. Solo S2/S3/P4 son host, y esos no tienen Classic. **[verificado]** Alternativas en la sección 1.
3. **La Mini 360 NO sirve para sacar 6 V de la batería 2S.** Su umbral no es 1 V: la regla práctica de la hoja del módulo es que la salida debe estar al menos 2 V por debajo de la entrada, y el chip (MP2307) tiene ciclo de trabajo máximo del 90 %. Para 6 V necesitás ~7–8 V de entrada; la batería baja de 8 V enseguida. **[verificado]** Propuesta: **sacar ese buck y alimentar el DRV8833 directo de la batería** limitando el PWM (sección 2).
4. **El DRV8833 usa 4 pines de control (AIN1, AIN2, BIN1, BIN2), no 3**, más nSLEEP y nFAULT opcionales. Rango de VM 2.7–10.8 V, 1.5 A RMS por puente (encapsulados PWP/RTY). **[verificado]**
5. **El LED RGB discreto es mala idea en el C3**: el C3 tiene 6 canales PWM (LEDC); motores (4) + golpeadores (2) ya los llenan, y un RGB discreto necesitaría 3 más. Un LED direccionable (WS2812) usa 1 pin y no consume canales LEDC. **[verificado: 6 canales PWM]**

**Recomendación central:** pasar a un **ESP32 original** (ej. NodeMCU-32S que ya usaste en el robot de laberinto, o cualquier módulo WROOM-32 chico) y usar **Bluepad32** con allowlist. Se mantiene el mando PS3, y de yapa se acaba el problema de falta de pines. Si querés quedarte con el C3 Super Mini, hay que cambiar el mando por uno BLE (o armar un mando propio con ESP-NOW) — ver 1.4.

---

## 1. Mando PS3 ↔ ESP32

### 1.1 Compatibilidad de chip
| Chip | Bluetooth Classic (DS3/DS4/DualSense/Switch) | BLE |
|---|---|---|
| ESP32 original | Sí | Sí |
| ESP32-C3 / S3 / C6 / H2 | **No** | Sí |

Con C3 solo funcionan gamepads BLE (Bluepad32 indica "subset"; Xbox Wireless aparece con asterisco, depende del modelo/firmware). **[verificado]**

### 1.2 Biblioteca
- Usar **Bluepad32** (activo; allowlist persistente en NVS) en lugar de `Ps3Controller` (jvpernis/esp32-ps3), que según un foro ya no se mantiene (hay forks). **[verificado]**
- Foros reportan que los **mandos PS3 truchos** a veces no conectan con la biblioteca Ps3Controller aunque el original sí. Comprar 1 mando extra para probar los clones antes de comprar 10. **[verificado: reportes de foro, no de Bluepad32]**

### 1.3 Evitar que un mando se conecte al robot equivocado
El DS3 guarda **una sola** dirección "master" y solo intenta conectarse a esa. No hace descubrimiento estándar. **[verificado]** Capas de defensa, de más a menos segura:

1. **Allowlist de Bluepad32** (`uni_bt_allowlist_add_addr` + `uni_bt_allowlist_set_enabled(true)`): el robot rechaza cualquier mando cuya dirección no esté en la lista (hasta 4 entradas, persiste tras reset). El caso de uso del manual es exactamente "8 robots, cada uno con su mando". **[verificado]** La dirección a cargar es la del propio mando (Bluepad32 la imprime por consola al conectar).
2. **Master del mando = MAC del robot** (SixaxisPairTool o script HIDAPI que documenta Bluepad32): el mando solo intenta con ese robot. **[verificado]**
3. **Etiqueta física** 1–10 en mando y robot (tu plan B). Sigue siendo buena práctica aunque haya software.
4. **Hipótesis a validar en banco ("MAC virtual por slot")**: programar los 10 mandos UNA vez con 10 MAC "virtuales" (M1…M10) y que el robot, según su número de slot guardado en NVS, adopte la MAC del slot antes de iniciar Bluetooth. Así cualquier mando funciona con cualquier robot sin tocar USB en la cancha: solo cambiás el número de slot del robot. **[a validar en banco]**: no verifiqué que Bluepad32 permita cambiar el BD_ADDR en runtime; un foro menciona que algunas placas ESP32 no respetan el cambio de MAC.

Sobre los cruces que tuvieron en la competencia: no pude determinar la causa con lo que hay publicado. Hipótesis: bibliotecas que aceptan cualquier mando que conecte, o MAC repetidas en el firmware. La allowlist elimina el problema a nivel de robot sin importar la causa.

### 1.4 Sincronizar por cable USB
- **Desde el robot no es posible** (punto 2 del resumen).
- **Opción A (simple):** PC con la herramienta de emparejado, una sola vez por mando (según el esquema del 1.3.4 ni siquiera hace falta repetirlo).
- **Opción B (estación de pairing):** una cajita con un ESP32-S3 (host USB OTG) que escriba el master en el DS3. **[a validar en banco]**: no verifiqué que el stack host del S3 pueda mandar el feature report que usa el DS3; es un prototipo, no una garantía. Además el DS3 usa, creo, mini-USB (verificalo; vos dudabas si era micro).
- **Opción C:** mandos BLE (con C3) o mando propio con ESP-NOW (ESP32-C3 + joysticks): emparejamiento por MAC fija y reconexión trivial, pero hay que fabricar 10 mandos.

### 1.5 Reconexión automática
- Bluepad32 mantiene el ESP en modo conectable; si el mando se apaga y lo prendés de nuevo (botón PS) debería reconectar sin reiniciar el ESP. **[a validar en banco]**: es lo esperado por diseño, pero tu problema anterior se daba con otra biblioteca.
- Failsafe obligatorio: si no llegan datos en >300–500 ms → motores y golpeadores a cero. El manual de Bluepad32 sugiere detectar "fuera de rango" por falta de datos (su ejemplo usa 5 s, para un robot es demasiado). **[verificado el mecanismo; el umbral es mío]**
- Si por algún motivo el estado BT queda colgado, un reinicio por software del servicio BT (o `esp_restart()` solo con motores en cero) como último recurso.

### 1.6 Mando como indicador de jugador
Bluepad32 lista para el DS3: **rumble, LEDs de jugador y giroscopio/acelerómetro**. **[verificado]** El robot puede encender los LEDs del mando con su número (así sabés qué mando es de qué robot sin etiquetas). El patrón (1–4 directos; 5 = LED4+LED1, 6 = LED4+LED2…) es lo que recordás de la consola; si la API de Bluepad32 toma una máscara de 4 bits podés mostrar cualquier combinación. **[a validar en banco]**

Mapeo de controles: en tu mensaje dijiste dos cosas distintas (stick izquierdo = dirección / stick izquierdo = adelante-atrás). Lo dejo configurable; por defecto: stick izquierdo Y = avance/retroceso, stick derecho X = giro (mezcla arcade). L2/R2 son analógicos: sirven para controlar la **fuerza** del golpe.

### 1.7 Batería externa 18650 en el mando
- La batería del DS3 es de 3.7 V (LIP1359; hay versiones de 650 y 1800 mAh), el rango de una 18650 (3.0–4.2 V) entra. **[verificado]**
- Cuidados **[mi estimación]**: usar celda **con protección** (PCM), verificar la **polaridad** del conector (un cable invertido destruye el mando), y recordar que el DS3 intenta **cargar** la batería cuando conectás el USB (justo lo que vas a hacer para emparejar). Si lo hacés, dejalo solo el tiempo necesario y no desatendido.

---

## 2. Alimentación y potencia

### 2.1 Batería 2S
- 8.4 V cargada, 7.4 V nominal (3.7 V por celda). Los 7.2 V que recordás son casi el nominal, **no el mínimo**. Un BMS 2S típico corta entre 2.5 y 3.0 V por celda, o sea 5–6 V en el pack **[mi estimación, revisá el BMS que compres]**.
- Rango de trabajo práctico: ~6.4 V (3.2 V/celda) a 8.4 V. Aviso de batería baja: **7.0–7.2 V en reposo/filtrado**; corte de motores: ~6.6 V. Hay que filtrar mucho porque con carga el voltaje cae (resistencia interna + corriente de arranque de los motores).

### 2.2 Mini 360 — por qué no sirve para los 6 V
- Chip MP2307 (hay revisiones con otro chip), Vin 4.75–23 V, Vout 1–17 V, 1.8 A continuo / 3 A pico según vendedores. **[verificado]**
- Hoja del módulo: "la salida debe estar al menos 2 V por debajo de la entrada". El MP2307 tiene Dmax = 90 %. **[verificado]**
- Para 6 V: Vin ≥ ~6.7 V + caídas (teórico) o ≥ 8 V (regla del módulo). Con 8.4 V cargada y carga, la salida cae por debajo de 6 V casi desde el inicio de la descarga.
- Para 5 V lógicos: necesita ~6–7 V de entrada. Funciona hasta el aviso de batería baja (7 V) — coincide con tu alarma — pero no más allá.
- Dos motores TT trabados a 6 V = ~3 A (1.5 A c/u, medido por Adafruit) > 1.8 A del módulo.

### 2.3 Propuesta: DRV8833 directo de la batería + duty limitado
El DRV8833 acepta VM de 2.7 a 10.8 V (máx. absoluto 11.8 V). **[verificado]** Con la batería entre 6.4 y 8.4 V está dentro de rango, así que:
- `duty_max = 6.0 V / Vbat` (71 % a 8.4 V, 81 % a 7.4 V, 94 % a 6.4 V, 100 % si Vbat ≤ 6 V). Se mide VBAT con el ADC y se recalcula continuamente: **velocidad pareja aunque la batería se descargue**, algo que el buck no te daba.
- Condensadores en VM: ≥10 µF cerámico cerca del driver (mínimo del datasheet) + electrolítico 220–470 µF. **[verificado el mínimo; el electrolítico es mío]**
- Frecuencia PWM: probar 15–20 kHz (inaudible) **[a validar en banco]**.
- El motor TT es de 3–6 V (6 V recomendado). Alimentarlo a 8.4 V a pleno duty lo sobrevoltea; con el límite software queda en 6 V efectivos.

### 2.4 Buck lógico (ESP32 + LEDs)
- Si querés mantener la Mini 360 para la lógica a 5 V: sirve hasta ~7 V de entrada (ver arriba).
- Alternativa **[ejemplo, no probado]**: un buck con modo de 100 % de ciclo (ej. TPS629210: 3–17 V, 1 A, función 100 % duty según nota de aplicación de TI) para que la salida siga a la entrada hasta el final de la descarga. Hay módulos equivalentes; confirmá en la hoja que tenga 100 % duty.
- Separar la lógica del motor: el buck lógico con su propio condensador de entrada (≥100 µF) y brownout detector del ESP32 activado.

### 2.5 DRV8833 y los motores TT
- 1.5 A RMS / 2 A pico por puente (encapsulado PWP o RTY), a VM = 5 V y 25 °C. El módulo barato depende del PCB para disipar. **[verificado]**
- TT 1:48: sin carga ~150–160 mA; **trabado: 1.1 A a 3 V, 1.2 A a 4.5 V, 1.5 A a 6 V**; torque de bloqueo 0.8 kg·cm a 6 V. **[verificado (Adafruit)]** El stall a 6 V iguala el límite del driver: sin encoders no hay detección de atasco → ver protecciones.
- Modos de decaimiento: PWM en una entrada y la otra en 0 = *fast decay*; la otra en 1 = *slow decay* (con duty invertido). **[verificado]** Para motores TT, slow decay da más torque a bajo duty; probar ambos.
- Si diseñás la placa con el **chip** (no el módulo): los pines xISEN con resistencia a GND dan **limitación de corriente por hardware** (referencia fija de 200 mV → `I = 0.2 V / Rsense`). **[verificado]** Los módulos baratos suelen tener ISEN directo a GND (sin limitación).
- Alternativa TB6612: requiere ≥4.5 V y ofrece menos margen; el DRV8833 trabaja bien desde 3 V. **[verificado]**

### 2.6 Lo que sí queda a 5–6 V
Actuadores (servos SG90: 4.8–6 V; solenoides de 5–6 V) se alimentan de la batería con PWM limitado, o de 5 V según el módulo. Ver sección 5.

---

## 3. Pines

### 3.1 ESP32-C3 Super Mini
- Expone **13 GPIO**: 0–10, 20, 21. **[verificado]** GPIO18/19 son el USB nativo y no salen. Para ver `Serial` hay que activar "USB CDC On Boot". **[verificado]**
- **ADC1: GPIO0–4.** ADC2: GPIO5 (no usable con Wi-Fi; con BLE no hay problema de uso normal pero evitá). **[verificado]**
- **Strapping: GPIO2, GPIO8, GPIO9.** GPIO9 = botón BOOT (pull-up interno; en 0 durante el reset entra a modo descarga). GPIO8 = LED azul integrado (activo en bajo). GPIO2 debe estar en 1 al arrancar en ambos modos. **[verificado]**
- GPIO20/21 = UART0 (RX/TX): GPIO21 transmite el log de arranque (ROM) → **no usar para actuadores**; sirve para entradas o para un LED (un glitch al arrancar es inofensivo). **[la parte del log es conocimiento mío, no verificada ahora]**
- **6 canales PWM (LEDC).** **[verificado]**

**Presupuesto (C3):**
| Función | Pines |
|---|---|
| Motores (AIN1, AIN2, BIN1, BIN2) | 4 (y 4 canales LEDC) |
| VBAT (ADC) | 1 |
| Golpeadores (PWM de fuerza) | 2 (y 2 canales LEDC → total 6/6) |
| LED (WS2812) | 1 (RMT, 0 LEDC) |
| nSLEEP (hardware pull-down) | 1 |
| Botón de configuración | 0 extra (usa GPIO9 BOOT) |
| **Total limpio** | **9 + botón** → quedan 3 (GPIO2/8/20) con condiciones |

Sobran solo GPIO20 (entrada), GPIO2 (cuidado de boot) y GPIO8 (LED integrado, y arranca en alto): alcanza para **como mucho 2 encoders de un solo canal** (velocidad, sin sentido); encoders en cuadratura (4 pines) **no entran** en el C3. Con un RGB discreto (3 pines + 3 LEDC) tampoco cierran los números.

**Asignación sugerida (C3, plan B con mando BLE):**
| GPIO | Uso |
|---|---|
| 0 | VBAT (divisor) |
| 1 | AIN1 (PWM) |
| 3 | AIN2 (PWM) |
| 4 | BIN1 (PWM) |
| 5 | BIN2 (PWM) |
| 6 | Golpeador izq. (PWM→MOSFET, pull-down 100 kΩ) |
| 7 | Golpeador der. (PWM→MOSFET, pull-down 100 kΩ) |
| 10 | nSLEEP del DRV8833 (pull-down 100 kΩ) |
| 21 | Datos WS2812 |
| 9 | Botón BOOT (equipo/jugador) |
| 20 | Encoder izq. (opcional, 1 canal) |
| 2 | Encoder der. (opcional, con cuidado de boot) o nFAULT |
| 8 | Libre (LED integrado) |

### 3.2 ESP32 original (NodeMCU-32S) — recomendado con mando PS3
Conocimiento del datasheet del ESP32 original **[no re-verificado con búsqueda ahora]**: GPIO6–11 son de la flash (no usar); strapping: 0, 2, 5, 12, 15 (el 12 en alto al arrancar da error de flash); GPIO34–39 son solo entrada (sin pull-up interno): ideales para ADC/encoders; GPIO14 emite PWM al arrancar; ADC2 comparte con Wi-Fi (no lo usamos, igual poné VBAT en ADC1). Hay ~20 pines útiles, así que el presupuesto deja de ser un problema.

| GPIO | Uso |
|---|---|
| 25, 26 | AIN1, AIN2 |
| 32, 33 | BIN1, BIN2 |
| 27 | nSLEEP (pull-down 100 kΩ) |
| 13 | nFAULT (entrada, pull-up) |
| 34 | VBAT (ADC1, solo entrada) |
| 18 | Datos WS2812 |
| 19 | Golpeador izq. |
| 23 | Golpeador der. |
| 36, 39 | Encoder izq. (A, B) — opcional |
| 35, 17 | Encoder der. (A, B) — opcional |
| 21, 22 | I2C para MPU6050 (opcional; giroscopio para ir derecho/girar con ángulo) |
| 0 | Botón BOOT (equipo/jugador) |

Los pines 2, 4, 5, 12, 14, 15, 16 quedan libres de reserva.

### 3.3 Divisor de batería (calibración explícita)
R1 = 100 kΩ (arriba), R2 = 33 kΩ (abajo): 8.4 V → 2.08 V, 6.0 V → 1.49 V. Consumo permanente ≈ 63 µA. Capacitor de 100 nF en el pin ADC y promedio de 32–64 muestras. Constantes de calibración (`VBAT_SCALE`, `VBAT_OFFSET`) como `#define` editables, ajustadas con un tester. **[mi diseño; el rango de ADC (~2.5 V con 11–12 dB en C3) conviene confirmarlo en banco]**
Medir la batería **con y sin carga** y decidir el aviso con histéresis y promedio de varios segundos, no con una muestra instantánea.

---

## 4. LED: identificación de equipo y de jugador

**Propuesta: una sola tira/anillo WS2812 (1 pin) detrás del difusor translúcido.**
- Color de equipo = color de la pantalla grande translúcida (PLA "cristal" difunde bien).
- Jugador = **número impreso en 3D en relieve** (lo ven árbitros y cámaras) + **N píxeles blancos encendidos** en un segmento aparte (N = número de jugador) → no depende de distinguir colores.
- Mismo número en los **LEDs del mando** (ver 1.6).
- Estados con el mismo LED: sin mando = respiración blanca; conectado = fijo; batería baja = pulso ámbar/rojo sobre el color de equipo; falla = rojo fijo.
- Equipo y número se guardan en NVS y se cambian con el **botón BOOT** (pulsación corta = número, larga = equipo) o desde el mando (combinación de botones), sin pines extra.

**Compatibilidad eléctrica WS2812B:**
- VDD 3.7–5.3 V. El nivel alto de datos es 0.7×VDD en la hoja vieja (3.5 V a 5 V → 3.3 V del ESP queda corto), pero la hoja más nueva (WS2812B-Mini-V3) da VIH mín. 2.7 V. Depende del lote. **[verificado]**
- Solución sin integrado: diodo en serie con VDD del **primer** píxel (cae ~0.7 V → 4.3 V → VIH ≈ 3.0 V), o un buffer/level shifter. **[verificado]** Agregar 330 Ω en serie con DATA.
- Consumo: ~60 mA por píxel a blanco pleno (dato típico) → limitar brillo por software (30–50 %).

**Si insistís con el RGB de 4 patas:**
- Con 3.3 V el **rojo** (Vf ≈ 2 V) y el **verde/azul** (Vf ≈ 3 V) no se comportan igual: 220 Ω da ~6 mA en rojo y <1 mA en azul/verde (poco margen). Hay que usar resistencias distintas por color y/o alimentar el común a 5 V con transistores (no al GPIO directo). **[mi estimación, valores típicos]**
- Tu intuición (un resistor de 220–680 Ω y alcanza) vale para el rojo; para azul/verde probablemente quede débil.

---

## 5. Golpeadores tipo pinball

| Opción | Pros | Contras |
|---|---|---|
| **Solenoide empuje** + MOSFET nivel lógico + diodo flyback | Golpe instantáneo, fuerza variable con PWM o ancho de pulso | Corriente alta en el pulso (verificar la hoja del solenoide: típicamente de 0.5 a unos pocos A), se calienta si se excita continuo |
| **SG90 como "gatillo" de resorte** (el servo tensa un resorte/lámina de PLA y un pestillo lo suelta) | Barato, modular, la fuerza sale del ángulo de tensado → **proporcional a L2/R2** | Ciclo de carga ~0.2–0.5 s; el SG90 directo es lento |
| SG90 golpeando directo | Más simple | 0.1–0.12 s por 60° a 4.8 V y 1.3–1.8 kg·cm: demasiado lento y débil para un golpe |
| Cap-discharge (condensador + boost) | Golpe muy fuerte | Complejo, innecesario al inicio |

- SG90: 4.8–6 V (a 8.4 V se destruye), corriente de bloqueo entre 300 y 700 mA según la fuente, y la calidad varía mucho entre clones. **[verificado]**
- **Recomendación:** empezar con el solenoide o con el SG90 + resorte; ambos con el **mismo conector de 4 pines** (GND, VBAT, 5 V, SEÑAL) para que el casco acepte cualquiera o una placa ciega. El módulo solenoide usa VBAT + MOSFET en el propio módulo; el módulo servo usa los 5 V.
- Ejemplo de MOSFET (confirmar hoja): AO3400A o IRLML6344 (SOT-23, Vgs(th) bien bajo 3.3 V). Pull-down 100 kΩ en la compuerta, Schottky (SS14/1N5819) como flyback.
- Software: ancho de pulso máximo (ej. 50–100 ms), tiempo de recarga mínimo, y solo se permite disparar si hay mando conectado.

---

## 6. Protecciones (hardware + software)

1. **Failsafe de comunicación:** sin datos >300–500 ms → motores y golpeadores a 0.
2. **nSLEEP con pull-down por hardware**: el driver arranca dormido; el firmware lo habilita solo con mando conectado y batería OK.
3. **Corte por batería:** <6.6 V filtrado → motores y golpeadores apagados; aviso en 7.0–7.2 V. El BMS es la última barrera, no la primera.
4. **Limitación de duty por VBAT** (2.3) para no sobrevoltear los TT.
5. **Atasco sin encoders:** (a) limitación de corriente por hardware con los xISEN si usás el chip; (b) mientras tanto, límite de tiempo a duty alto sin cambio de la orden + lectura de nFAULT.
6. **Compuertas de MOSFET con pull-down**, y arranque en estado seguro (los pines de strapping/UART pueden conmutar al reset).
7. **Watchdog** (TWDT) y **brownout detector** del ESP32 activados.
8. **Jumpers de soldadura** (abiertos) para aislar: entrada del buck lógico, VM del driver y VBAT de golpeadores; bring-up por partes siguiendo tu checklist. Componentes opcionales (encoders, MPU6050, diodo del primer WS2812) marcados DNP.

---

## 7. A validar en banco (no verificado)
- Que Bluepad32 + DS3 reconecte sin reiniciar el ESP tras apagar/prender el mando.
- Que un clon de DS3 conecte (probar 1 antes de comprar 10).
- Cambio de MAC (BD_ADDR) en runtime con Bluepad32 en tu placa ("MAC virtual por slot").
- Escritura del master en el DS3 desde un ESP32-S3 host (solo si querés la estación de pairing).
- Rango de ADC y linealidad del divisor de batería.
- PWM de 15–20 kHz en el DRV8833 y slow vs. fast decay con tus motores.
- Caída de tensión de la batería bajo carga (para fijar los umbrales de aviso/corte).
- Que el patrón de LEDs del mando se pueda fijar a cualquier combinación.

## 8. Decisiones que necesito de vos
1. ¿Pasamos a **ESP32 original** (mantiene PS3) o te quedás con el **C3 Super Mini** y cambiamos de mando?
2. ¿Aceptás **eliminar la Mini 360 de los 6 V** y manejar el voltaje por PWM?
3. ¿LED **WS2812** en lugar del RGB de 4 patas?
4. ¿Querés encoders (solo si ESP32 original) o MPU6050?
5. ¿Solenoide o servo-resorte para empezar a probar los golpeadores?

---

## Fuentes
- Bluepad32 FAQ (Classic vs BLE, allowlist, NVS): https://bluepad32.readthedocs.io/en/latest/FAQ/
- Bluepad32 — gamepads soportados: https://bluepad32.readthedocs.io/en/latest/supported_gamepads/
- Bluepad32 — emparejar DS3 por USB: https://bluepad32.readthedocs.io/en/latest/pair_ds3/
- Espressif — USB Host (el C3 no puede ser host): https://docs.espressif.com/projects/arduino-esp32/en/latest/api/usb_host.html
- Espressif — FAQ USB: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/peripherals/usb.html
- ESP32-C3 Super Mini (13 GPIO): https://lastminuteengineers.com/esp32-c3-super-mini-pinout-reference/
- ESP32-C3 Super Mini en ESPHome (ADC1, 6 PWM): https://www.sudo.is/docs/esphome/boards/esp32c3supermini/
- Pines strapping ESP32-C3: https://docs.espressif.com/projects/arduino-esp32/en/latest/boards/ESP32-C3-DevKitM-1.html
- DRV8833 (TI): https://www.ti.com/document-viewer/DRV8833/datasheet
- Motor TT 3–6 V (Adafruit): https://adafruit.com/product/3777
- Mini 360 (hoja del módulo): https://stgaws.robu.in/wp-content/uploads/2020/08/MINI360-RC-Power-Supply-step-down-Module-1-1.pdf
- Mini 360 (Components101): https://components101.com/modules/mini360-dc-dc-buck-converter-module
- MP2307 (Dmax 90 %): https://www.monolithicpower.com/pub/media/document/MP2307_r1.3.pdf
- Buck con 100 % duty (TI, nota SLVAFV2): https://ti.com/document-viewer/lit/html/SLVAFV2/GUID-DFE56B14-27F0-4F22-A6ED-30C4B1031632
- WS2812B nivel lógico: https://applied-ee.github.io/embedded/docs/led-systems/signal-integrity/logic-level-shifting/
- WS2812B-Mini-V3 (VIH 2.7 V): https://dl.espressif.com/dl/schematics/WS2812B-Mini-V3.pdf
- Truco del diodo (Hackaday): https://hackaday.com/2017/01/20/cheating-at-5v-ws2812-control-to-use-a-3-3v-data-line
- SG90 (M5Stack): https://docs.m5stack.com/en/accessory/SG90_Servo
- SG90 corriente de bloqueo (RobotShop): https://www.robotshop.com/products/sg90sr-plastic-gear-servo-180-degree
- DS3 batería (iFixit): https://www.ifixit.com/products/dualshock-3-controller-replacement-battery
- Ps3Controller, MAC maestro del mando: https://www.elektroda.com/qa,esp32-ps3controller-bluetooth-mac-pairing.html
- Mandos PS3 clones y Ps3Controller: https://www.elektroda.com/rtvforum/topic3930310.html
