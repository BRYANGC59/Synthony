import os
import threading
import webbrowser
import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext

from model import Artista, Usuario, MotorIA, Reproductor
from spotify_connector import SpotifyConnector
from ia_connector import IAConnector

class SynthonyGUI:
    def init__(self, root):
        self.root = root
        root.title("🎵 Synthony — Tu Spotify con IA")
        root.geometry("950x650")

        self.artistas_catalog = [
            Artista(nombre_artistico="Bad Bunny", es_modelo_de_voz=True),
            Artista(nombre_artistico="Rosalía", es_modelo_de_voz=True),
            Artista(nombre_artistico="Shakira", es_modelo_de_voz=True),
            Artista(nombre_artistico="The Weeknd", es_modelo_de_voz=True),
        ]
        self.usuario = Usuario(nombre_usuario="DemoUser", email="demo@synthony.local")
        self.motor_ia = MotorIA(modelos_de_voz=self.artistas_catalog)
        self.reproductor = Reproductor()


        self.spotify = SpotifyConnector()  # credenciales ya están dentro del archivo spotify_connector.py
        self.ia_connector = IAConnector(modelos_disponibles=self.artistas_catalog)


        self.tab_control = ttk.Notebook(root)
        self.tab_explorar = ttk.Frame(self.tab_control)
        self.tab_crear = ttk.Frame(self.tab_control)
        self.tab_boveda = ttk.Frame(self.tab_control)
        self.tab_control.add(self.tab_explorar, text="Explorar (Spotify)")
        self.tab_control.add(self.tab_crear, text="Crear Canción (IA)")
        self.tab_control.add(self.tab_boveda, text="Mi Bóveda")
        self.tab_control.pack(expand=1, fill="both")

        self._build_explorar_tab()
        self._build_crear_tab()
        self._build_boveda_tab()


