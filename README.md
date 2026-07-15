# Raw2Reel

![Python Version](https://img.shields.io/badge/python-3.10%2B-blue)
![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20Linux%20%7C%20macOS-lightgrey)

Herramienta CLI en Python que convierte un video crudo hablado a cámara en contenido listo para publicarse en TikTok, Reels o Shorts.

Diseñada para automatizar las tareas más tediosas de la edición: corta silencios automáticamente, elimina tomas falsas usando IA de reconocimiento de voz, inserta recursos visuales (B-rolls) e inyecta transiciones cinéticas para máxima retención.

## ⚙️ El Pipeline de Edición

El programa ejecuta los siguientes pasos de forma secuencial:

1. **Recorte de Silencios (`SilenceRemover`)**: Analiza la onda de audio y corta cualquier micro-silencio, dejando solo el audio donde hay voz.
2. **Filtro de Tomas Falsas (`TakeFilter`)**: Transcribe todos los clips usando `faster-whisper`. Identifica clips descartados o repetidos midiendo la coincidencia de palabras entre tomas sucesivas y elimina los intentos fallidos y muletillas cortas.
3. **B-Rolls Automáticos (`BRollEngine`)**: Compara las palabras clave dichas en el video con el nombre de los archivos de recursos visuales y los inserta contextualmente sobre tu video (b-roll).
4. **Cortes Dinámicos (`DynamicEditor`)**: Aplica zoom in progresivo en tomas alternas, y ejecuta transiciones premium (Whip Pan, Smash Cut, Glitch) en los cortes más bruscos.
5. **Color Grading Sutil (`ColorGrader`)**: Aplica un LUT matemático básico para mejorar el contraste y la saturación del video final.

## 🛠️ Requisitos del sistema

- **Python 3.10** o superior.
- **FFmpeg** instalado y disponible en tu variable de entorno `PATH`.
- (Opcional) Una GPU compatible con CUDA para acelerar la IA de transcripción, aunque funciona perfectamente (y rápido) en CPU mediante la versión `int8` de Whisper.

## 🚀 Instalación

1. Clona este repositorio:

```bash
git clone https://github.com/Edixon0602/raw2reel.git
cd raw2reel
```

2. Crea y activa un entorno virtual:

```bash
# En Windows:
python -m venv venv
.\venv\Scripts\Activate.ps1

# En Linux/Mac:
python3 -m venv venv
source venv/bin/activate
```

3. Instala las dependencias:

```bash
pip install -r requirements.txt
```

_Nota: La primera vez que ejecutes el programa, se descargará automáticamente el modelo de lenguaje Whisper (aprox. 400 MB)._

## 🎬 Uso de B-Rolls

Puedes colocar tus recursos visuales en cualquier carpeta (ej. `./mis_brolls`).
El motor funciona haciendo coincidir las palabras que dices en el video con el nombre del archivo.

**Ejemplo:**
Si dices _"Si tienes un buen CRM instalado..."_, el sistema buscará en la carpeta de B-Rolls un archivo llamado `crm.mp4` o `crm.jpg`. Si lo encuentra, lo colocará encima del video exactamente en ese clip.

_Los espacios y los guiones en los nombres de archivo se separan internamente, así que `crm-software.mp4` también coincidirá._

## 💻 Comandos CLI

El uso más básico (utilizando los valores predeterminados) requiere solo la ruta al archivo:

```bash
python src/main.py edit mi_video.MOV
```

Con una carpeta específica de b-rolls:

```bash
python src/main.py edit mi_video.MOV --brolls ./mis_brolls
```

### Configuración Avanzada

Puedes tunear cada paso del pipeline modificando los parámetros:

```bash
python src/main.py edit video.MOV \
  --silence-thresh -35 \
  --silence-pad 0.1 \
  --min-silence 250 \
  --model base \
  --similarity 0.7 \
  --zoom 1.2 \
  --max-transitions 5
```

| Parámetro           | Default | Descripción                                                                                                  |
| ------------------- | ------- | ------------------------------------------------------------------------------------------------------------ |
| `--silence-thresh`  | `-40`   | Umbral de silencio en dBFS. (Ej. -35 es más estricto, -50 cortará menos).                                    |
| `--silence-pad`     | `0.15`  | Segundos de _padding_ añadidos al inicio/fin de cada segmento de voz para que los cortes no suenen ahogados. |
| `--min-silence`     | `300`   | Duración mínima en milisegundos para considerar un espacio como silencio.                                    |
| `--model`           | `small` | Tamaño del modelo Whisper para detectar tomas repetidas (`tiny`, `base`, `small`, `medium`).                 |
| `--similarity`      | `0.6`   | Umbral (0.0-1.0) para descartar una toma. Si coincide en un 60% con la siguiente, se descarta.               |
| `--zoom`            | `1.15`  | Factor de escala para los cortes de cámara alternos (ej. `1.15` = 115%).                                     |
| `--max-transitions` | `3`     | Número máximo de transiciones cinéticas (Glitch, Smash Cut, Whip Pan) a insertar aleatoriamente.             |

## 🤝 Contribuir

¡Las contribuciones son bienvenidas! Si deseas mejorar la precisión de los filtros, añadir transiciones adicionales usando las matemáticas de Numpy, o paralelizar el renderizado, siéntete libre de hacer un _fork_ y enviar un PR.

Por favor, asegúrate de que cualquier cambio nuevo sea compatible con el uso en CPU.

## 📜 Notas

Este proyecto es libre y _open source_.
