import uuid
import time
from datetime import datetime, date
from typing import List, Dict, Optional, Any
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from constantes import EstadoReproductor

@dataclass
class ContenidoAudio(ABC):
    id: uuid.UUID = field(default_factory=uuid.uuid4)
    titulo: str = ""
    duracion_segundos: int = 0
    archivo_audio_url: str = ""

    @abstractmethod
    def obtener_info_detallada(self) -> str:
        pass

    def obtener_duracion_formateada(self) -> str:
        mins, secs = divmod(self.duracion_segundos, 60)
        return f"{mins:02d}:{secs:02d}"

@dataclass
class Artista:
    id_artista: uuid.UUID = field(default_factory=uuid.uuid4)
    nombre_artistico: str = ""
    es_modelo_de_voz: bool = False

@dataclass
class Album:
    id_album: uuid.UUID = field(default_factory=uuid.uuid4)
    titulo: str = ""
    artista_principal: Artista = None
    fecha_lanzamiento: date = field(default_factory=date.today)
    lista_canciones: List['Cancion'] = field(default_factory=list)

@dataclass
class Cancion(ContenidoAudio):
    artista: Artista = None
    album: Album = None
    numero_reproducciones: int = 0

    def obtener_info_detallada(self) -> str:
        return f"'{self.titulo}' de {self.artista.nombre_artistico} | Álbum: {self.album.titulo}"

@dataclass
class CancionGenerada(ContenidoAudio):
    letra_proporcionada: str = ""
    modelo_voz_utilizado: Artista = None
    fecha_creacion: datetime = field(default_factory=datetime.now)

    def obtener_info_detallada(self) -> str:
        return f"'{self.titulo}' (IA) | Creada el {self.fecha_creacion.strftime('%Y-%m-%d')} con la voz de {self.modelo_voz_utilizado.nombre_artistico}"

@dataclass
class Boveda:
    id_boveda: uuid.UUID = field(default_factory=uuid.uuid4)
    creaciones: List[CancionGenerada] = field(default_factory=list)

    def almacenar_creacion(self, cancion: CancionGenerada) -> bool:
        print(f"-> Guardando '{cancion.titulo}' en la bóveda.")
        self.creaciones.append(cancion)
        return True

    def listar_creaciones(self):
        if not self.creaciones:
            print("Tu bóveda de creaciones está vacía.")
            return
        print("\n--- Mis Creaciones (Bóveda) ---")
        for i, creacion in enumerate(self.creaciones):
            print(f"{i+1}. {creacion.obtener_info_detallada()}")
        print("------------------------------")

@dataclass
class Playlist:
    id_playlist: uuid.UUID = field(default_factory=uuid.uuid4)
    nombre: str = ""
    creador: 'Usuario' = None
    canciones: List[Cancion] = field(default_factory=list)

    def agregar_cancion(self, cancion: Cancion):
        self.canciones.append(cancion)
        print(f"'{cancion.titulo}' añadida a la playlist '{self.nombre}'.")

@dataclass
class Usuario:
    id_usuario: uuid.UUID = field(default_factory=uuid.uuid4)
    nombre_usuario: str = ""
    email: str = ""
    hash_contrasena: str = field(repr=False, default="")
    boveda_personal: Boveda = field(default_factory=Boveda)
    playlists: List[Playlist] = field(default_factory=list)

    def crear_playlist(self, nombre: str) -> Playlist:
        nueva_playlist = Playlist(nombre=nombre, creador=self)
        self.playlists.append(nueva_playlist)
        print(f"Playlist '{nombre}' creada por {self.nombre_usuario}.")
        return nueva_playlist

    def generar_cancion_ia(self, motor_ia: 'MotorIA', letra: str, artista_modelo: Artista) -> Optional[CancionGenerada]:
        print(f"\n{self.nombre_usuario} ha iniciado la creación de una canción...")
        cancion_final = motor_ia.iniciar_generacion(letra=letra, artista_modelo=artista_modelo)
        if cancion_final:
            self.boveda_personal.almacenar_creacion(cancion_final)
        return cancion_final

class MotorIA:
    def __init__(self, modelos_de_voz: List[Artista]):
        self.modelos_de_voz = [artista for artista in modelos_de_voz if artista.es_modelo_de_voz]
        print(f"Motor de IA 'AuraVocal' inicializado con {len(self.modelos_de_voz)} modelos de voz.")

    def iniciar_generacion(self, letra: str, artista_modelo: Artista) -> Optional[CancionGenerada]:
        if artista_modelo not in self.modelos_de_voz:
            print(f"Error: El modelo de voz de {artista_modelo.nombre_artistico} no está disponible.")
            return None
        print(f"Procesando solicitud: Voz de '{artista_modelo.nombre_artistico}' con letra proporcionada.")
        print("Generando melodía y procesando la voz... (esto puede tardar)")
        time.sleep(3)
        nueva_cancion = CancionGenerada(
            titulo=f"Mi Creación con {artista_modelo.nombre_artistico}",
            duracion_segundos=185,
            letra_proporcionada=letra,
            modelo_voz_utilizado=artista_modelo
        )
        print("¡Creación completada!")
        return nueva_cancion

class Reproductor:
    def __init__(self):
        self.pista_actual: Optional[ContenidoAudio] = None
        self.estado: EstadoReproductor = EstadoReproductor.DETENIDO

    def reproducir(self, contenido: ContenidoAudio):
        self.pista_actual = contenido
        self.estado = EstadoReproductor.REPRODUCIENDO
        print(f"\n▶️  Reproduciendo: {self.pista_actual.obtener_info_detallada()}")
        print(f"   Duración: {self.pista_actual.obtener_duracion_formateada()}")

    def pausar(self):
        if self.estado == EstadoReproductor.REPRODUCIENDO:
            self.estado = EstadoReproductor.PAUSADO
            print(f"⏸️  Pausado: {self.pista_actual.titulo}")