import requests
from model import CancionGenerada

SUNO_API_KEY = "a54494b7af749a63f38deff08b85a970"

class IAConnector:
    def __init__(self, modelos_disponibles):
        self.modelos_disponibles = modelos_disponibles
        self.api_key = SUNO_API_KEY
        self.endpoint = "https://api.suno.ai/v1/music/generate"

    def generate_song(self, letra, artista):
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        data = {
            "prompt": letra,
            "style": artista.nombre_artistico,
            "duration": 60  # segundos
        }

        print("🎵 Enviando solicitud a Suno AI...")
        response = requests.post(self.endpoint, json=data, headers=headers)

        if response.status_code != 200:
            raise Exception(f"Error en la generación: {response.text}")

        result = response.json()
        audio_url = result.get("audio_url", None)
        titulo = result.get("title", "Canción IA")

        return CancionGenerada(
            titulo=titulo,
            letra=letra,
            modelo_voz_utilizado=artista,
            archivo_audio_url=audio_url
        )
