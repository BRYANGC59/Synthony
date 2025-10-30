import requests
from model import CancionGenerada

SUNO_API_KEY = "a54494b7af749a63f38deff08b85a970"

class IAConnector:
    def __init__(self, modelos_disponibles):
        self.modelos_disponibles = modelos_disponibles
        self.api_key = SUNO_API_KEY
        self.endpoint = "https://api.suno.ai/v1/music/generate"

    def generate_song(self, letra, artista):
        import requests
        from datetime import datetime
        from model import CancionGenerada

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
            if response.status_code != 200:
                # 🔁 Si la API falla, generamos una canción simulada
                print(f"⚠️ Error {response.status_code}: usando simulación local.")
                return self._simular_generacion(letra, artista)
            result = response.json()
            return CancionGenerada(
                titulo=result.get("title", "Canción IA"),
                letra_proporcionada=letra,
                modelo_voz_utilizado=artista,
                archivo_audio_url=result.get("audio_url"),
                fecha_creacion=datetime.now()
            )
        except Exception as e:
            print("❌ Error al contactar con la API:", e)
            return self._simular_generacion(letra, artista)

        )
