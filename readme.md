# 🦾 Kimera - Next-Gen Agentic Cyberpunk Assistant (Flet & MCP)

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python](https://img.shields.io/badge/Python-3.11+-3776AB.svg?logo=python&logoColor=white)](https://python.org)
[![UI: Flet](https://img.shields.io/badge/GUI-Flet_%28Flutter%29-02569B.svg?logo=flutter&logoColor=white)](https://flet.dev)
[![MCP Supported](https://img.shields.io/badge/MCP-Model_Context_Protocol-8A2BE2.svg)](https://modelcontextprotocol.io)
[![Multi-Provider](https://img.shields.io/badge/LLM-Gemini_%7C_Ollama_%7C_OpenRouter_%7C_LM_Studio-black.svg)](https://ollama.com)

**Kimera** es un asistente virtual multimodal y multiagente de siguiente generación diseñado con interfaz **Cyberpunk HUD** reactiva construida en **Flet (Flutter para Python)**. Integra soporte para el protocolo de contexto abierto (**MCP**), memoria vectorial con ChromaDB, herramientas de desarrollo y ejecución de modelos locales y en la nube.

![HUD Interface](assets/main_interface.png)

## ✨ Características Principales

*   **Multi-Motor de Lenguaje (LLM):** Soporta ejecución local mediante Ollama y LM Studio (usando la CLI oficial `lms`), o a través de la nube usando la API de Gemini y OpenRouter.
*   **Visión Computacional (Ojos):** Capacidad de leer la pantalla actual o ventanas específicas para entender el contexto visual e interactuar contigo sobre lo que estás viendo.
*   **Voz Modular (Oído & Boca):** 
    *   *STT (Transcripción):* Compatible con Whisper.cpp (Local offline) o Gemini (Nube ultrarrápida).
    *   *TTS (Síntesis):* Compatible con Piper (Local offline) o Gemini (Nube).
*   **Auto-Inicio Inteligente:** Si seleccionas un proveedor local como Ollama o LM Studio, el asistente encenderá el servidor en segundo plano automáticamente y cargará el modelo seleccionado por ti al iniciar la aplicación.
*   **Interfaz Cyberpunk Reactiva:** Un diseño tipo HUD semitransparente construido en PyQt6 con animaciones e indicadores de estado interactivos.
*   **Gestión Integrada:** Accesos directos nativos a tus carpetas de modelos, cambio rápido de configuración sin reiniciar y panel centralizado.

---

## ⚙️ Configuración de los Motores

El panel de configuración centralizado (ajustes de motor y voz) te permite activar e inicializar cada uno de los proveedores:

| 🔑 Gemini (GEM) | 🌐 OpenRouter (OR) |
|---|---|
| ![Gemini Config](assets/gemini_config.png) | ![OpenRouter Config](assets/openrouter_config.png) |
| Conexión con la API oficial de Google Gemini para transcripción y texto. | Acceso a modelos en la nube de OpenRouter, incluyendo selección de modelos gratuitos. |

| 🦙 Ollama (OLL) | 💻 LM Studio (LM) |
|---|---|
| ![Ollama Config](assets/ollama_config.png) | ![LM Studio Config](assets/lmstudio_config.png) |
| Gestión de modelos locales de Ollama con soporte de descargas (Pull), carga y parada de servicio. | Gestión mediante la CLI oficial de LM Studio (`lms`) con soporte de auto-inicio del servidor y carga dinámica. |

### 🔊 Ajustes de Motor y Voz (Hardware, Whisper, Piper)

Esta sección unifica la configuración de audio, transcripción local y síntesis de voz offline, además de controles de volumen y seguridad:

| 🔊 Ajustes de Motor y Voz |
|---|
| ![Configuración de Voz](assets/voice_config.png) |
| Permite seleccionar los dispositivos de audio (micrófono y altavoces), ajustar el volumen del sistema, configurar una contraseña de seguridad para acciones críticas y seleccionar los motores de entrada (STT Whisper) y salida (TTS Piper) con auto-guardado en tiempo real. |

---

## 🛠 Instalación y Lanzamiento

### 🪟 Windows (Click & Play / Terminal)
1. **Clona o descarga este repositorio e ingresa a la carpeta:**
   ```bash
   git clone https://github.com/NezerkC/kimera.git
   cd kimera
   ```
2. **Opciones de Instalación y Lanzamiento:**
   Al descargar o clonar el repositorio, notarás archivos ejecutables (`.exe`). Dependiendo de lo que busques, debes seleccionar el archivo correcto:
   
   - **Opción A (Recomendada) - Instalador Gráfico:** 
     Haz doble clic en el archivo **`J.A.R.V.I.S_Setup.exe`**. Esto abrirá una ventana que te permitirá elegir en qué ruta deseas instalar el asistente. El instalador copiará los archivos, configurará el entorno virtual de Python por ti y creará accesos directos en tu Escritorio para mayor comodidad.
   
   - **Opción B - Ejecución Directa (Portable):**
     Si prefieres correr el asistente directamente desde la carpeta donde lo descargaste (sin moverlo), haz doble clic en **`Run_JARVIS.exe`**. La primera vez que lo abras se encargará de crear y configurar el entorno virtual automáticamente, y luego abrirá la aplicación.
   
   - **Limpieza / Desinstalación:**
     Si en algún momento deseas limpiar el sistema o desinstalar completamente el asistente, ejecuta **`Uninstall_JARVIS.exe`**. Esto eliminará de forma segura los entornos virtuales, caché y perfiles del navegador.

---

### 🐧 Linux Ubuntu / Debian (Línea de Comandos)

> [!IMPORTANT]
> **Nota de Entorno:** El soporte para Linux nativo está enfocado a entornos de **pruebas y desarrollo**. Para despliegues generales o entornos estables, se recomienda utilizar **WSL (Windows Subsystem for Linux)** en Windows, o desplegar mediante **Docker** (utilizando el `Dockerfile` y `docker-compose.yml` provistos en el repositorio).

1. **Instala las dependencias necesarias del sistema:**
   Para soportar audio local (Whisper, Piper), interfaz gráfica (PyQt6) y controladores multimedia, ejecuta:
   ```bash
   sudo apt update && sudo apt install -y xdg-utils pulseaudio-utils network-manager wmctrl libportaudio2 build-essential
   ```
2. **Clona el repositorio e ingresa a la carpeta:**
   ```bash
   git clone https://github.com/NezerkC/kimera.git
   cd kimera
   ```
3. **Asigna permisos de ejecución y lanza el launcher Bash:**
   ```bash
   chmod +x Run_JARVIS.sh
   ./Run_JARVIS.sh
   ```
   *(El launcher configurará el entorno virtual `.venv`, compilará Whisper.cpp nativamente para optimizar el rendimiento y descargará los binarios de Piper y modelos locales para español).*

## 🏗️ Arquitectura del Sistema

MARK-40 utiliza un patrón modular que permite elegir dinámicamente entre procesamiento 100% local o en la nube para las funciones de Inteligencia Artificial (LLM) y Voz (STT/TTS).

```mermaid
graph TD
    User([Usuario]) --> GUI[Interfaz HUD PyQt6]
    
    subgraph "Motor Central (MARK XL Core)"
        GUI --> Factory[LLM Factory]
        GUI --> Audio[Controlador STT/TTS]
        Factory <--> RAG[Memoria RAG ChromaDB]
    end

    subgraph "Proveedores de IA (LLMs)"
        Factory -.->|Nube Segura| CloudLLM[Gemini / OpenRouter]
        Factory -.->|Red Local| LocalLLM[Ollama / LM Studio]
    end

    subgraph "Módulo de Voz (Audio)"
        Audio -.->|Local Offline| LocalVoice[Whisper STT / Piper TTS]
        Audio -.->|Nube Rápida| CloudVoice[Gemini Audio API]
    end
```

## 🚀 Uso Avanzado

Al iniciar por primera vez, verás el panel de configuración (engranaje inferior derecho). Desde allí podrás:
- Conectar tu API Key de Gemini u OpenRouter.
- Configurar tus motores locales y enlazar tu servidor (Ollama/LM Studio).
- Especificar la ruta a los ejecutables locales de Whisper y Piper si deseas tener control total por Voz Offline.

## 📦 Motores Locales Soportados

Para utilizar a JARVIS sin conexión a internet (100% privado), te recomendamos descargar e integrar los siguientes motores:

- [Ollama](https://ollama.com/) (Ejecución de modelos de lenguaje).
- [LM Studio](https://lmstudio.ai/) (Servidor OpenAI-compatible y gestor CLI `lms`).
- [Whisper.cpp](https://github.com/ggerganov/whisper.cpp) (Transcripción de voz).
- [Piper](https://github.com/rhasspy/piper) (Síntesis de voz).

## 📝 Changelog

* **[v1.2.1] - LM Studio CLI & Optimización General:**
  * Integración completa con el gestor de CLI oficial `lms` para LM Studio (v0.3+), automatizando la carga/descarga de RAM y el control del servidor daemon en Windows de forma asíncrona.
  * Auto-inicio y auto-carga inteligente de modelos locales al arrancar la app.
  * Se corrigieron errores de endpoints (404 / chat completions) y de namespaces en las peticiones locales.
  * Se eliminaron botones redundantes y se implementó auto-guardado en la UI al cambiar la selección en los comboboxes y modificar URLs.
  * Se optimizó el polling de estado de los servidores en segundo plano (pasa de 3 s a 30 s si el motor está inactivo) para evitar saturación de logs.
  * Se corrigió la creación del entorno virtual y dependencias faltantes (`playwright`, `psutil`, `requests`) para máquinas nuevas.

## 📄 Licencia

Este proyecto se distribuye bajo la Licencia MIT. Eres libre de usarlo, modificarlo y distribuirlo de forma gratuita o comercial.

---
*Si este proyecto te parece útil o interesante, no dudes en dejar una estrella ⭐ en el repositorio.*