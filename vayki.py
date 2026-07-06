"""
Jarvis - Asistente personal de voz
------------------------------------
Requiere:
    pip install SpeechRecognition ollama pygame edge-tts pyttsx3 requests pyaudio

Requiere que Ollama esté corriendo localmente (ollama serve) con 'llama3.2' descargado.
"""

import os
import io
import re
import json
import socket
import asyncio
from datetime import datetime, timedelta

import speech_recognition as sr
import ollama
import pygame
import edge_tts
import pyttsx3
import requests
import subprocess

# ---------- Configuración ----------
CARPETA = os.path.dirname(os.path.abspath(__file__))
STATE_FILE = os.path.join(CARPETA, "jarvis_state.json")
VOZ_ONLINE = "es-MX-JorgeNeural"
NOMBRE_USUARIO = "Felipe"
LAT, LON = -33.45, -70.66  # Santiago, Chile

# --- API keys ---
# Pega aquí la clave CORTA que acabamos de generar (empieza con AIza...)
GOOGLE_API_KEY = "-----BEGIN PRIVATE KEY-----\nMIIEvQIBADANBgkqhkiG9w0BAQEFAASCBKcwggSjAgEAAoIBAQDyul220sZ8aadX\nan0cS9+001PvZzwKTSjBnxri1f7gGDEEmzizJ3MvNOCOeEfN43+pHca0ve8pBwTo\nQxKqYu8mbwb7stK1dGKEiojH49FLlXydpxSLxa2hZ4YblpZ35PkHD97ZzwLi+k+O\nRwcmuYWX6xlyq01OVDf8SG/4hxiah6GjJXBCrYl2O3tcEXgjvuKOHLLG9DEn7CGh\nrMA3VL2KesN6EgZ+wixX4H80FSTEHKyDrp7amW/GlyROMd7nkZ0qzvb53sQ4Z9q4\nyb8E3uCLhshA0NywUAQBgQOuTkzwLxO5klGzqcpdFMc8q4ebUMqdnrjpzNtQq376\nXus+3II/AgMBAAECggEAdhvENQ1L4scAU/NvrGCpGpKIMaJgnzybW9fBG+Z4Lm/n\nDjA/f0FvdWV77SdO/Tq5aD+ibFlNcf/F3gShJQKeDuwQkFIb4Iqg05CbbPSIZ4h2\nSjo+L6MBUVwP8AWu8ukaWdrZm890vqCBLKCYNLoqbNlLmTYMmFQ3p81RmrOV/76U\nChLGhZZUf+UimY0HHG8Z4yXhuQNsbzfx9fQ7VlHLgpnCx7SN5uStdCaXJY1fYF1t\nVgWsPVgDDnqlv4uvvHxjAJUsjBD/MeHuAR/sHeQB82bBeVm0xiw9/5Trb165IqOT\n4i/lvL616MWQ1U5+KkabBete20X8rbcUZt5R5IzMPQKBgQD6tGnba1btISbgXdm3\n8/MzKGHWOg5RA1LQF9CE7FzdWDmZeVGzuEgxddFoX/efOwHIHK5hyOir2B93JQRb\n+mWTwfgp/RNmE7nT4zbS7V6qfydmOE7+XsTBOqtH7TK48ngAAahuHfsUTxAdOKJC\nToYAxvdIqOcBPhCQ91oPjYLBlQKBgQD32tJLiojHesLzluhznE8EHa3RSMkbz9bU\nWNZjnJXFNkMguBoKUEFwIBGXaE2JNuDxRnPU5KtEZSrxDcJ2qahsIGxwvz3TLB/f\navAyyhev/Xm6FqSF6grePSsNSRmdglC5MRLiFyRVAwU7tj63KbqZHz/lDTqLcIT5\nFRqI8a7ngwKBgQDwMFEKyvfpD83zP3cLakkiRhoV6GE29HwuqeI4t0rxNUlZ5IWG\nLZPc7wfFe8v9XccDNZdMT/O6T8E1oN1gUbFnsnpToAcp0NREUHeB9bCwoEnbAS+N\nPLY8ej0HGBV0Y7jcKLp5ZXfbqTPDCzNJW3m+3OClWEyZQCEXAiPiqq0PUQKBgBeH\n8Ns3JdE6eHPD6gG/30iWwL/T1zQKwWybmo8OeLGmey0KDX7ZK71HbiQfxOy4Bxch\nBzI5G4F80VzdX48AgHrzgRgbL/VyhPwjHPbVdPZCbGIccDY+iBWdXQ7/16y6iIts\ne0x3wf1IMiD/JmkhTxPmgZxvaxV980HqnQBPYbmdAoGAfX08OKp7OJYVQZZnZNkM\nC+Gp3jkyJhX6eYdZt5/X0NytyzWLTLFGYwIVPK62BhUfsmgBhBXqQi3X+DoRIAbe\nW0GhiKUyphaMehQyjManPVEwMKaAMKry4An9D3PQEtZsF7aX37DtK4ri16t2x8CB\nyrSuptcZPgXYZjTEcrZw97Y=\n-----END PRIVATE KEY-----\n"
# Pega aquí tu clave de Finnhub
FINNHUB_API_KEY = "d96111pr01qifmv38tagd96111pr01qifmv38tb0"

# Ya no usamos tu ID personal porque Google lo bloqueó para toda la web.
# Usaremos directo el ID global de la comunidad en la función de búsqueda.
GOOGLE_CSE_ID_GLOBAL = "017576662512468239146:6o_gpt2bues"

pygame.mixer.init()


# ---------- Utilidades ----------
def hay_internet(timeout=1.5):
    try:
        socket.setdefaulttimeout(timeout)
        socket.socket(socket.AF_INET, socket.SOCK_STREAM).connect(("8.8.8.8", 53))
        return True
    except OSError:
        return False


def cargar_estado():
    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}


def guardar_estado(estado):
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(estado, f)


def es_primera_vez_hoy():
    estado = cargar_estado()
    hoy = datetime.now().strftime("%Y-%m-%d")
    if estado.get("ultima_fecha") != hoy:
        estado["ultima_fecha"] = hoy
        guardar_estado(estado)
        return True
    return False


# ---------- Voz (texto -> audio) ----------
async def _generar_audio_edge(texto, voz):
    buffer = io.BytesIO()
    communicate = edge_tts.Communicate(texto, voz)
    async for chunk in communicate.stream():
        if chunk["type"] == "audio":
            buffer.write(chunk["data"])c
    buffer.seek(0)
    return buffer


def hablar(texto):
    print(f"Jarvis: {texto}")

    if hay_internet():
        try:
            buffer = asyncio.run(_generar_audio_edge(texto, VOZ_ONLINE))
            pygame.mixer.music.load(buffer, "mp3")
            pygame.mixer.music.play()
            while pygame.mixer.music.get_busy():
                pygame.time.Clock().tick(10)
            pygame.mixer.music.unload()
            return
        except Exception as e:
            print(f"[Aviso] edge-tts falló ({e}), uso voz local.")

    # Fallback offline
    try:
        motor = pyttsx3.init()
        motor.setProperty("rate", 175)
        motor.say(texto)
        motor.runAndWait()
    except Exception as e:
        print(f"[Error] no se pudo reproducir audio: {e}")


# ---------- Oído (audio -> texto) ----------
def escuchar_comando(reconocedor, microfono):
    with microfono as source:
        print("\n[Escuchando...]")
        audio = reconocedor.listen(source)

    if not hay_internet():
        return "__SIN_INTERNET__"

    try:
        comando = reconocedor.recognize_google(audio, language="es-ES")
        print(f"Tú: {comando}")
        return comando
    except sr.UnknownValueError:
        return None
    except sr.RequestError:
        return "__SIN_INTERNET__"


# ---------- Herramientas que Jarvis puede usar ----------
def buscar_en_internet(consulta):
    """Búsqueda general en internet usando la API directa de Google Cloud y un ID global."""
    try:
        url = "https://www.googleapis.com/customsearch/v1"
        params = {
            "key": GOOGLE_API_KEY,
            "cx": GOOGLE_CSE_ID_GLOBAL,
            "q": consulta,
            "num": 5
        }
        
        r = requests.get(url, params=params, timeout=5)
        data = r.json()
        
        items = data.get("items", [])
        if not items:
            return "No encontré resultados para esa búsqueda en internet."
            
        resultados = [f"{it['title']}: {it.get('snippet', '')}" for it in items]
        return "\n".join(resultados)
        
    except Exception as e:
        return f"Error al buscar en internet: {e}"


def buscar_noticias_mercado(ticker):
    """Noticias recientes de una empresa/ticker bursátil vía Finnhub."""
    try:
        hoy = datetime.now().strftime("%Y-%m-%d")
        hace_3_dias = (datetime.now() - timedelta(days=3)).strftime("%Y-%m-%d")
        url = (
            f"https://finnhub.io/api/v1/company-news?symbol={ticker.upper()}"
            f"&from={hace_3_dias}&to={hoy}&token={FINNHUB_API_KEY}"
        )
        r = requests.get(url, timeout=5)
        noticias = r.json()
        if not isinstance(noticias, list) or not noticias:
            return f"No encontré noticias recientes de {ticker}."
        top = noticias[:5]
        resultado = [f"{n['headline']} (fuente: {n['source']})" for n in top]
        return "\n".join(resultado)
    except Exception as e:
        return f"Error al buscar noticias de mercado: {e}"


def ejecutar_comando(comando):
    """Ejecuta un comando en la terminal. SIEMPRE requiere confirmación antes."""
    try:
        resultado = subprocess.run(
            comando, shell=True, capture_output=True, text=True, timeout=30
        )
        salida = (resultado.stdout or resultado.stderr).strip()
        return salida[:1000] if salida else "Comando ejecutado, sin salida."
    except Exception as e:
        return f"Error al ejecutar comando: {e}"


def instalar_paquete(nombre, gestor="pip"):
    """Instala un paquete con pip o npm. SIEMPRE requiere confirmación antes."""
    try:
        comando = f"pip install {nombre}" if gestor == "pip" else f"npm install {nombre}"
        resultado = subprocess.run(
            comando, shell=True, capture_output=True, text=True, timeout=180
        )
        salida = (resultado.stdout + resultado.stderr).strip()
        return salida[-1000:] if salida else f"{nombre} instalado."
    except Exception as e:
        return f"Error al instalar: {e}"


def escribir_archivo(ruta, contenido):
    """Crea o sobreescribe un archivo con el contenido dado. SIEMPRE requiere confirmación antes."""
    try:
        with open(ruta, "w", encoding="utf-8") as f:
            f.write(contenido)
        return f"Archivo {ruta} escrito correctamente ({len(contenido)} caracteres)."
    except Exception as e:
        return f"Error al escribir archivo: {e}"


# --- Definición de herramientas para Ollama ---
HERRAMIENTAS = [
    {
        "type": "function",
        "function": {
            "name": "buscar_en_internet",
            "description": "Busca información actual en internet sobre cualquier tema.",
            "parameters": {
                "type": "object",
                "properties": {
                    "consulta": {"type": "string", "description": "Qué buscar en internet"}
                },
                "required": ["consulta"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "buscar_noticias_mercado",
            "description": "Busca noticias recientes sobre una empresa o ticker bursátil específico.",
            "parameters": {
                "type": "object",
                "properties": {
                    "ticker": {"type": "string", "description": "Símbolo bursátil, ej: NVDA"}
                },
                "required": ["ticker"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "ejecutar_comando",
            "description": "Ejecuta un comando de terminal/consola en el computador del usuario.",
            "parameters": {
                "type": "object",
                "properties": {
                    "comando": {"type": "string", "description": "Comando a ejecutar"}
                },
                "required": ["comando"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "instalar_paquete",
            "description": "Instala un paquete de Python (pip) o Node (npm).",
            "parameters": {
                "type": "object",
                "properties": {
                    "nombre": {"type": "string", "description": "Nombre del paquete"},
                    "gestor": {"type": "string", "description": "'pip' o 'npm'"},
                },
                "required": ["nombre"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "escribir_archivo",
            "description": "Crea o sobreescribe un archivo de código con el contenido dado.",
            "parameters": {
                "type": "object",
                "properties": {
                    "ruta": {"type": "string", "description": "Ruta completa del archivo"},
                    "contenido": {"type": "string", "description": "Contenido a escribir"},
                },
                "required": ["ruta", "contenido"],
            },
        },
    },
]

FUNCIONES_DISPONIBLES = {
    "buscar_en_internet": buscar_en_internet,
    "buscar_noticias_mercado": buscar_noticias_mercado,
    "ejecutar_comando": ejecutar_comando,
    "instalar_paquete": instalar_paquete,
    "escribir_archivo": escribir_archivo,
}

HERRAMIENTAS_SENSIBLES = {"ejecutar_comando", "instalar_paquete", "escribir_archivo"}


def describir_accion(nombre, argumentos):
    if nombre == "ejecutar_comando":
        return f"ejecute este comando: {argumentos.get('comando')}"
    if nombre == "instalar_paquete":
        return f"instale el paquete {argumentos.get('nombre')} con {argumentos.get('gestor', 'pip')}"
    if nombre == "escribir_archivo":
        return f"escriba un archivo en {argumentos.get('ruta')}"
    return f"ejecute la acción {nombre}"


def pedir_confirmacion(descripcion, reconocedor, microfono):
    print(f"[CONFIRMACIÓN REQUERIDA] -> {descripcion}")
    hablar(f"¿Confirmas que quieres que {descripcion}? Di sí o no.")
    try:
        with microfono as source:
            audio = reconocedor.listen(source, timeout=8, phrase_time_limit=5)
        respuesta = reconocedor.recognize_google(audio, language="es-ES").lower()
        print(f"[Confirmación] Escuché: {respuesta}")
    except Exception:
        hablar("No te escuché bien. Por seguridad, cancelo la acción.")
        return False

    if any(p in respuesta for p in ["no", "cancela", "cancelar", "detente"]):
        return False
    if any(p in respuesta for p in ["sí", "si", "dale", "confirmo", "adelante", "hazlo", "procede"]):
        return True
    hablar("No entendí una confirmación clara. Por seguridad, cancelo la acción.")
    return False


# ---------- Model routing ----------
MODELO_RAPIDO = "llama3.2"
MODELO_INTELIGENTE = "qwen2.5:7b"

PALABRAS_CLAVE_COMPLEJAS = [
    "busca", "buscar", "búscame", "investiga",
    "noticia", "noticias", "mercado", "precio", "acción", "ticker",
    "nvidia", "dólar", "forex", "cripto",
    "programa", "programar", "código", "script",
    "instala", "instalar", "ejecuta", "ejecutar", "comando",
    "archivo", "crea un archivo", "descarga",
]


def elegir_modelo(prompt):
    texto = prompt.lower()
    if any(palabra in texto for palabra in PALABRAS_CLAVE_COMPLEJAS):
        print("[Router] Tarea compleja detectada -> modelo inteligente")
        return MODELO_INTELIGENTE
    print("[Router] Tarea simple -> modelo rápido")
    return MODELO_RAPIDO


def pensar_respuesta_stream(prompt, reconocedor, microfono):
    if not hay_internet():
        yield "No tengo internet ahora, así que no puedo buscar información actual."
        return

    modelo = elegir_modelo(prompt)

    mensajes = [
        {
            "role": "system",
            "content": (
                "Eres Jarvis, un asistente personal altamente eficiente. "
                "Responde siempre en español. Sé directo, conciso y conversacional. "
                "No uses emojis ni formato de texto porque tus respuestas se leen en voz alta. "
                "Usa las herramientas disponibles cuando la pregunta requiera datos actuales, "
                "noticias, o modificar el sistema."
            ),
        },
        {"role": "user", "content": prompt},
    ]

    try:
        respuesta = ollama.chat(model=modelo, messages=mensajes, tools=HERRAMIENTAS)
    except Exception as e:
        yield f"No pude conectarme con el modelo local. Revisa que Ollama esté corriendo. Error: {e}"
        return

    mensaje = respuesta["message"]

    if mensaje.get("tool_calls"):
        mensajes.append(mensaje)
        for llamada in mensaje["tool_calls"]:
            nombre = llamada["function"]["name"]
            argumentos = llamada["function"]["arguments"]
            funcion = FUNCIONES_DISPONIBLES.get(nombre)
            print(f"[Herramienta] {nombre}({argumentos})")

            if nombre in HERRAMIENTAS_SENSIBLES:
                descripcion = describir_accion(nombre, argumentos)
                if not pedir_confirmacion(descripcion, reconocedor, microfono):
                    mensajes.append({
                        "role": "tool", "name": nombre,
                        "content": "El usuario NO confirmó esta acción. No se ejecutó nada."
                    })
                    continue

            resultado = funcion(**argumentos) if funcion else "Herramienta no disponible."
            print(f"[Resultado de {nombre}] {resultado[:300]}")
            mensajes.append({"role": "tool", "name": nombre, "content": resultado})

        try:
            stream = ollama.chat(model=modelo, messages=mensajes, stream=True)
        except Exception as e:
            yield f"Encontré la información pero no pude generar la respuesta final. Error: {e}"
            return

        buffer = ""
        for parte in stream:
            buffer += parte["message"]["content"]
            for fin in [". ", "! ", "? ", "\n"]:
                if fin in buffer:
                    idx = buffer.index(fin) + len(fin)
                    fragmento = buffer[:idx].strip()
                    if fragmento:
                        yield fragmento
                    buffer = buffer[idx:]
        if buffer.strip():
            yield buffer.strip()
    else:
        texto = mensaje["content"]
        for oracion in re.split(r"(?<=[.!?])\s+", texto):
            if oracion.strip():
                yield oracion.strip()


# ---------- Datos del día (clima / mercados) ----------
def obtener_clima():
    try:
        url = (
            f"https://api.open-meteo.com/v1/forecast"
            f"?latitude={LAT}&longitude={LON}&current=temperature_2m,weather_code"
            f"&timezone=America%2FSantiago"
        )
        r = requests.get(url, timeout=3)
        data = r.json()
        temp = round(data["current"]["temperature_2m"])
        return f"Ahora hay {temp} grados en Santiago."
    except Exception:
        return None


def obtener_resumen_mercados():
    return None


# ---------- Saludo inicial ----------
def generar_saludo_inicial():
    if not hay_internet():
        return (
            f"Sistemas en línea, sin conexión a internet por ahora. "
            f"En cuanto la recupere puedo darte más detalles. ¿En qué te ayudo, {NOMBRE_USUARIO}?"
        )

    if es_primera_vez_hoy():
        partes = [f"Hola {NOMBRE_USUARIO}, buen día."]
        clima = obtener_clima()
        if clima:
            partes.append(clima)
        mercados = obtener_resumen_mercados()
        if mercados:
            partes.append(mercados)
        partes.append("Dime si necesitas algo.")
        return " ".join(partes)

    return f"Sistemas en línea. ¿En qué te ayudo, {NOMBRE_USUARIO}?"


# ---------- Programa principal ----------
def main():
    reconocedor = sr.Recognizer()
    microfono = sr.Microphone()

    reconocedor.pause_threshold = 1.3
    reconocedor.non_speaking_duration = 0.5

    with microfono as source:
        reconocedor.adjust_for_ambient_noise(source, duration=1)

    hablar(generar_saludo_inicial())
    aviso_sin_internet_dado = False

    while True:
        comando = escuchar_comando(reconocedor, microfono)

        if comando == "__SIN_INTERNET__":
            if not aviso_sin_internet_dado:
                hablar("Ahora no tengo internet. Cuando la recupere te puedo ayudar mejor.")
                aviso_sin_internet_dado = True
            continue

        if comando:
            aviso_sin_internet_dado = False

            if "apágate" in comando.lower() or "desconéctate" in comando.lower():
                hablar("Entendido. Apagando sistemas.")
                break

            print("[Pensando...]")
            for fragmento in pensar_respuesta_stream(comando, reconocedor, microfono):
                hablar(fragmento)


if __name__ == "__main__":
    main()
