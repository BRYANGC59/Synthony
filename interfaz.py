import os
import threading
import requests
import pygame
import yt_dlp
import ttkbootstrap as ttk
from ttkbootstrap.constants import *
import tkinter as tk
from tkinter import scrolledtext, messagebox

from model import Artista, Usuario, MotorIA, Reproductor
from spotify_connector import SpotifyConnector
from ia_connector import IAConnector
from pydub import AudioSegment

class SynthonyGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("🎵 Synthony — AI Music Experience")
        self.root.geometry("1000x680")
        self.root.configure(bg="#0a0a0a")

        pygame.mixer.init()

        self.artistas_catalog = [
            Artista(nombre_artistico="Bad Bunny", es_modelo_de_voz=True),
            Artista(nombre_artistico="Rosalía", es_modelo_de_voz=True),
            Artista(nombre_artistico="Shakira", es_modelo_de_voz=True),
            Artista(nombre_artistico="The Weeknd", es_modelo_de_voz=True),
        ]
        self.usuario = Usuario(nombre_usuario="DemoUser", email="demo@synthony.local")
        self.motor_ia = MotorIA(modelos_de_voz=self.artistas_catalog)
        self.reproductor = Reproductor()
        self.spotify = SpotifyConnector()
        self.ia_connector = IAConnector(modelos_disponibles=self.artistas_catalog)

        # --- Tema general ---
        self.style = ttk.Style()
        self.style.configure("TFrame", background="#0a0a0a")
        self.style.configure("TLabel", background="#0a0a0a", foreground="#d9b3ff", font=("Segoe UI", 11))
        self.style.configure("TButton", font=("Segoe UI", 10, "bold"), padding=6)
        self.style.configure("TNotebook", background="#0a0a0a")
        self.style.configure("TNotebook.Tab", background="#1a1a1a", foreground="#d9b3ff", padding=10)
        self.style.map("TNotebook.Tab", background=[("selected", "#5e17eb")])

        # --- Pestañas ---
        self.tab_control = ttk.Notebook(root)
        self.tab_explorar = ttk.Frame(self.tab_control)
        self.tab_crear = ttk.Frame(self.tab_control)
        self.tab_boveda = ttk.Frame(self.tab_control)
        self.tab_control.add(self.tab_explorar, text="🎧 Explorar")
        self.tab_control.add(self.tab_crear, text="🎶 Crear Canción IA")
        self.tab_control.add(self.tab_boveda, text="💾 Mi Bóveda")
        self.tab_control.pack(expand=1, fill="both", padx=10, pady=10)

        # Construcción de pestañas
        self._build_explorar_tab()
        self._build_crear_tab()
        self._build_boveda_tab()

    # --- TAB EXPLORAR ---
    def _build_explorar_tab(self):
        frame = self.tab_explorar
        ttk.Label(frame, text="🔎 Buscar canciones en Spotify").pack(pady=10)
        self.query_var = tk.StringVar()
        ttk.Entry(frame, textvariable=self.query_var, width=50).pack(pady=5)
        ttk.Button(frame, text="Buscar", bootstyle="primary", command=self.on_search).pack(pady=5)
        self.results_listbox = tk.Listbox(
            frame, height=15, bg="#1a1a1a", fg="#d9b3ff", font=("Consolas", 10)
        )
        self.results_listbox.pack(fill="both", expand=True, padx=15, pady=10)
        ttk.Button(frame, text="▶ Reproducir", bootstyle="success", command=self.on_play_preview).pack(pady=5)
        self.progress_label = ttk.Label(frame, text="")
        self.progress_label.pack()

    def on_search(self):
        query = self.query_var.get().strip()
        if not query:
            messagebox.showinfo("Buscar", "Escribe algo para buscar.")
            return
        self.results_listbox.delete(0, tk.END)
        self.results_listbox.insert(tk.END, "Buscando...")

        def run_search():
            try:
                tracks = self.spotify.search_tracks(query)
                self.results = tracks
                self.results_listbox.delete(0, tk.END)
                if not tracks:
                    self.results_listbox.insert(tk.END, "Sin resultados.")
                    return
                for t in tracks:
                    artist = ", ".join(t["artists"])
                    label = f"{t['name']} - {artist}"
                    if t.get("preview_url"):
                        label += " 🎧"
                    else:
                        label += " 🎬 (YouTube)"
                    self.results_listbox.insert(tk.END, label)
            except Exception as e:
                self.results_listbox.delete(0, tk.END)
                self.results_listbox.insert(tk.END, f"Error: {e}")

        threading.Thread(target=run_search, daemon=True).start()

    def on_play_preview(self):
        import yt_dlp
        from pydub import AudioSegment

        sel = self.results_listbox.curselection()
        if not sel:
            messagebox.showinfo("Reproducir", "Selecciona una canción.")
            return

        track = self.results[sel[0]]
        preview = track.get("preview_url")

        self.progress_label.config(text="🎵 Cargando canción...")

        def play_audio():
            try:
                # --- Si tiene preview de Spotify ---
                if preview:
                    r = requests.get(preview)
                    with open("preview.mp3", "wb") as f:
                        f.write(r.content)
                    pygame.mixer.music.load("preview.mp3")
                    pygame.mixer.music.play()
                    self.progress_label.config(text="🎧 Reproduciendo desde Spotify.")
                    return

                # --- Si no tiene preview, buscar en YouTube ---
                song_name = f"{track['name']} {track['artists'][0]}"
                self.progress_label.config(text="🎬 Buscando en YouTube...")

                ydl_opts = {
                    "format": "bestaudio/best",
                    "quiet": True,
                    "no_warnings": True,
                    "noplaylist": True,
                    "default_search": "ytsearch1:",
                    "outtmpl": "youtube_audio.%(ext)s",
                }

                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    info = ydl.extract_info(song_name, download=True)
                    filename = ydl.prepare_filename(info)

                # --- Convertir a MP3 para que pygame pueda reproducirlo ---
                self.progress_label.config(text="🎧 Convirtiendo audio...")
                mp3_file = "youtube_audio.mp3"
                AudioSegment.from_file(filename).export(mp3_file, format="mp3")

                pygame.mixer.music.load(mp3_file)
                pygame.mixer.music.play()
                self.progress_label.config(text="🎬 Reproduciendo desde YouTube.")

            except Exception as e:
                messagebox.showerror("Error", f"No se pudo reproducir: {e}")
                self.progress_label.config(text="❌ Error al reproducir.")
            finally:
                threading.Timer(5.0, lambda: self.progress_label.config(text="")).start()

        threading.Thread(target=play_audio, daemon=True).start()

    # --- TAB CREAR CANCIÓN IA ---
    def _build_crear_tab(self):
        frame = self.tab_crear
        ttk.Label(frame, text="🧠 Escribe la letra o descripción:").pack(anchor="w", padx=10, pady=(10, 0))
        self.letra_text = scrolledtext.ScrolledText(frame, height=10, bg="#1a1a1a", fg="#d9b3ff", insertbackground="white")
        self.letra_text.pack(fill="x", padx=10, pady=4)

        ttk.Label(frame, text="🎤 Selecciona la voz o artista modelo:").pack(anchor="w", padx=10)
        self.artista_var = tk.StringVar()
        artista_names = [a.nombre_artistico for a in self.artistas_catalog]
        self.artista_combo = ttk.Combobox(
            frame, values=artista_names, state="readonly", textvariable=self.artista_var, bootstyle="dark"
        )
        self.artista_combo.current(0)
        self.artista_combo.pack(anchor="w", padx=10, pady=4)

        ttk.Button(frame, text="✨ Generar canción IA", bootstyle="info-outline", command=self.on_generate_song).pack(pady=10)
        self.progress_label_ia = ttk.Label(frame, text="")
        self.progress_label_ia.pack()

    def on_generate_song(self):
        letra = self.letra_text.get("1.0", tk.END).strip()
        if not letra:
            messagebox.showinfo("Generar", "Escribe una letra primero.")
            return
        artista_nombre = self.artista_var.get()
        artista_obj = next(a for a in self.artistas_catalog if a.nombre_artistico == artista_nombre)

        def worker():
            self.progress_label_ia.config(text="⏳ Generando canción con IA...")
            try:
                cancion = self.ia_connector.generate_song(letra, artista_obj)
                if cancion:
                    self.usuario.boveda_personal.almacenar_creacion(cancion)
                    self._refresh_boveda()
                    messagebox.showinfo("Éxito", f"Canción generada: {cancion.titulo}")
            except Exception as e:
                messagebox.showerror("Error", f"Ocurrió un error: {e}")
            finally:
                self.progress_label_ia.config(text="")

        threading.Thread(target=worker, daemon=True).start()

    # --- TAB BÓVEDA ---
    def _build_boveda_tab(self):
        frame = self.tab_boveda
        ttk.Label(frame, text="💾 Mis creaciones guardadas:").pack(anchor="w", padx=10, pady=6)
        self.boveda_list = tk.Listbox(frame, height=15, bg="#1a1a1a", fg="#d9b3ff", font=("Consolas", 10))
        self.boveda_list.pack(fill="both", expand=True, padx=10)
        ttk.Button(frame, text="▶ Reproducir", bootstyle="success", command=self.on_play_boveda).pack(pady=4)
        self._refresh_boveda()

    def _refresh_boveda(self):
        self.boveda_list.delete(0, tk.END)
        for c in self.usuario.boveda_personal.creaciones:
            label = f"{c.titulo} — {c.modelo_voz_utilizado.nombre_artistico}"
            self.boveda_list.insert(tk.END, label)

    def on_play_boveda(self):
        sel = self.boveda_list.curselection()
        if not sel:
            return
        idx = sel[0]
        creacion = self.usuario.boveda_personal.creaciones[idx]
        if creacion.archivo_audio_url and os.path.exists(creacion.archivo_audio_url):
            try:
                pygame.mixer.music.load(creacion.archivo_audio_url)
                pygame.mixer.music.play()
            except Exception as e:
                messagebox.showerror("Error", f"No se pudo reproducir: {e}")
        else:
            messagebox.showinfo("Reproducir", "No hay archivo disponible.")


def main():
    root = ttk.Window(themename="darkly")
    app = SynthonyGUI(root)
    root.mainloop()

if __name__ == "__main__":
    main()
