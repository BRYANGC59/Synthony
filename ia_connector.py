import os
import tempfile
import uuid
import requests
from datetime import datetime
from model import CancionGenerada

# 🔑 Clave de tu API de Suno

SUNO_API_KEY = "a54494b7af749a63f38deff08b85a970"

class IAConnector:
    def __init__(self, modelos_disponibles):
        self.modelos_disponibles = modelos_disponibles
        self.api_key = SUNO_API_KEY
        # Endpoint oficial (puedes cambiarlo si tu key usa otro dominio)
        self.endpoint = "https://api.suno.ai/v1/music/generate"

    def generate_song(self, letra, artista):
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        data = {
            "prompt": letra,
            "style": artista.nombre_artistico,
            "duration": 60
        }

        try:
            response = requests.post(self.endpoint, json=data, headers=headers, timeout=30)

            # Si la API falla, pasamos al modo simulado
            if response.status_code != 200:
                print(f"⚠️ Error {response.status_code} en la API de Suno. Usando simulación local.")
                return self._simular_generacion(letra, artista)

            result = response.json()
            audio_url = result.get("audio_url")
            titulo = result.get("title", f"Creación IA - {artista.nombre_artistico}")

            return CancionGenerada(
                titulo=titulo,
                duracion_segundos=60,
                letra_proporcionada=letra,
                modelo_voz_utilizado=artista,
                archivo_audio_url=audio_url,
                fecha_creacion=datetime.now()
            )

        except Exception as e:
            print(f"❌ Error de conexión a Suno: {e}")
            return self._simular_generacion(letra, artista)

    def _simular_generacion(self, letra, artista):
        """
        Genera una canción falsa local (archivo vacío) para pruebas.
        """
        tmp_dir = tempfile.gettempdir()
        filename = f"synthony_sim_{uuid.uuid4().hex[:8]}.mp3"
        filepath = os.path.join(tmp_dir, filename)

        # Crear archivo de audio vacío simulado
        with open(filepath, "wb") as f:
            f.write(b"")

        print(f"🎵 Canción simulada creada en {filepath}")
        return CancionGenerada(
            titulo=f"Canción IA (Simulada) - {artista.nombre_artistico}",
            duracion_segundos=120,
            letra_proporcionada=letra,
            modelo_voz_utilizado=artista,
            archivo_audio_url=filepath,
            fecha_creacion=datetime.now()
        )
