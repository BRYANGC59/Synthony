import time
from model import Artista, Album, Cancion, MotorIA, Reproductor, Usuario

def run_simulation():
    print("🚀 Iniciando la simulación de Synthony...")

    artista_a = Artista(nombre_artistico="Rosalía", es_modelo_de_voz=True)
    artista_b = Artista(nombre_artistico="Bad Bunny", es_modelo_de_voz=True)
    artista_c = Artista(nombre_artistico="Shakira", es_modelo_de_voz=False)

    # 2. Creamos álbumes y canciones
    album_motomami = Album(titulo="MOTOMAMI", artista_principal=artista_a)
    cancion1 = Cancion(titulo="SAOKO", duracion_segundos=137, artista=artista_a, album=album_motomami)
    cancion2 = Cancion(titulo="DESPECHÁ", duracion_segundos=157, artista=artista_a, album=album_motomami)

    album_yhlqmdlg = Album(titulo="YHLQMDLG", artista_principal=artista_b)
    cancion3 = Cancion(titulo="Safaera", duracion_segundos=295, artista=artista_b, album=album_yhlqmdlg)

    motor_auravocal = MotorIA(modelos_de_voz=[artista_a, artista_b, artista_c])
    reproductor_principal = Reproductor()

    print("\n--- Flujo de Usuario ---")
    usuario1 = Usuario(nombre_usuario="MusicFan123", email="fan@synthony.com")
    print(f"Bienvenido, {usuario1.nombre_usuario}!")

    mi_playlist = usuario1.crear_playlist(nombre="Tarde de Perreo")
    mi_playlist.agregar_cancion(cancion1)
    mi_playlist.agregar_cancion(cancion3)

    reproductor_principal.reproducir(mi_playlist.canciones[0])
    time.sleep(2)
    reproductor_principal.pausar()

    letra_ia = "Gemini me ayuda a programar, en la noche sin parar..."
    cancion_creada = usuario1.generar_cancion_ia(
        motor_ia=motor_auravocal,
        letra=letra_ia,
        artista_modelo=artista_b
    )

    usuario1.boveda_personal.listar_creaciones()
    if cancion_creada:
        reproductor_principal.reproducir(cancion_creada)

    print("\n✅ Simulación de Synthony finalizada.")

if __name__ == "__main__":
    run_simulation()