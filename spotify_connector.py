import spotipy
from spotipy.oauth2 import SpotifyClientCredentials

# 👇 Aquí colocas directamente tus credenciales
SPOTIFY_CLIENT_ID = "321c17e0404640a79b9fa1034f28b25f"
SPOTIFY_CLIENT_SECRET = "0ec64509ee974e11b8e9e2d164a46082"

class SpotifyConnector:
    def __init__(self):
        try:
            auth = SpotifyClientCredentials(
                client_id=SPOTIFY_CLIENT_ID,
                client_secret=SPOTIFY_CLIENT_SECRET
            )
            self.client = spotipy.Spotify(auth_manager=auth)
            print("✅ Conexión establecida con Spotify API.")
        except Exception as e:
            raise RuntimeError(f"❌ Error al conectar con Spotify: {e}")

    def search_tracks(self, query: str, limit: int = 10):
        results = self.client.search(q=query, type="track", limit=limit)
        tracks = []
        for t in results["tracks"]["items"]:
            tracks.append({
                "id": t["id"],
                "name": t["name"],
                "artists": [a["name"] for a in t["artists"]],
                "preview_url": t.get("preview_url"),
            })
        return tracks
