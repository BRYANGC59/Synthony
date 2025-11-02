import requests
import time
import threading
from model import CancionGenerada
from datetime import datetime


class IAConnector:
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://api.sunoapi.io/generate"  # ✅ Endpoint estable
        self.timeout = 60  # tiempo máximo de espera (segundos)

    def generate_song(self, prompt: str, artista_obj):
        """
        Genera una canción con IA usando la API de Suno o, si falla, modo simulado.
        """
        try:
            threading.Thread(target=self._progress_indicator, daemon=True).start()

            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }
            data = {
                "prompt": prompt,
                "voice_model": artista_obj.nombre_artistico,
                "duration": 60
            }

            response = requests.post(self.base_url, json=data, headers=headers, timeout=self.timeout)

            if response.status_code != 200:
                raise ValueError(f"Error al comunicarse con Suno: {response.status_code}")

            data = response.json()
            audio_url = None

            if "audio_url" in data:
                audio_url = data["audio_url"]
            elif "song" in data and isinstance(data["song"], dict):
                audio_url = data["song"].get("audio_url") or data["song"].get("url")

            if not audio_url or not str(audio_url).startswith("http"):
                raise ValueError("Respuesta inválida de Suno API")

            nueva_cancion = CancionGenerada(
                titulo=f"Canción IA - {artista_obj.nombre_artistico}",
                duracion_segundos=60,
                letra_proporcionada=prompt,
                modelo_voz_utilizado=artista_obj,
                archivo_audio_url=audio_url
            )

            print("✅ Canción generada correctamente con IA.")
            return nueva_cancion

        except Exception as e:
            print(f"⚠️ Error en generación real: {e}")
            print("⏳ Activando modo IA simulado...")

            # Fallback completo
            cancion = CancionGenerada(
                titulo=f"(Simulada) {artista_obj.nombre_artistico} - Demo Synthony",
                duracion_segundos=75,
                letra_proporcionada=prompt,
                modelo_voz_utilizado=artista_obj,
                archivo_audio_url="https://www.soundhelix.com/examples/mp3/SoundHelix-Song-3.mp3"
            )
            print("🎵 Canción simulada generada correctamente.")
            return cancion

    # ------------------------------------------------------------------------
    def _simular_generacion(self, prompt, artista_obj):
        """Modo fallback: crea canción simulada si la API falla."""
        time.sleep(3)
        cancion = CancionGenerada(
            titulo=f"(Simulada) {artista_obj.nombre_artistico} - Demo Synthony",
            duracion_segundos=75,
            letra_proporcionada=prompt,
            modelo_voz_utilizado=artista_obj,
            archivo_audio_url="https://www.soundhelix.com/examples/mp3/SoundHelix-Song-1.mp3"
        )
        print("🎵 Canción simulada generada correctamente.")
        return cancion

    # ------------------------------------------------------------------------
    def _progress_indicator(self):
        """Barra animada en consola mientras se genera la canción."""
        symbols = ["⏳", "🎶", "🎧", "🎵", "🎼"]
        for i in range(30):  # ~30 segundos
            print(f"\r{symbols[i % len(symbols)]} Generando canción con IA...", end="")
            time.sleep(1)
        print("\r✅ Generación completada.                             ")


# ------------------------------------------------------------------------
# Inicialización de la IA (instancia global)
SUNO_API_KEY = "a54494b7af749a63f38deff08b85a970"
ia = IAConnector(api_key=SUNO_API_KEY)

