# interfaz.py
import os
import threading
import time
import io
import math
from datetime import datetime
import requests
import yt_dlp
import vlc
from PIL import Image, ImageTk
from typing import Optional
import customtkinter as ctk
from tkinter import messagebox, simpledialog

# Tus modelos y conectores
from model import Artista, Usuario, MotorIA, Reproductor, CancionGenerada  # <<-- Artista importado
# 'ia' debe estar instanciado en ia_connector.py como: ia = IAConnector(api_key=...)
from ia_connector import ia  # instancia ya creada con tu API key
from spotify_connector import SpotifyConnector

# ---------------- Visual config ----------------
BG = "#070708"
NEON1 = "#8A2BE2"  # morado vibrante
NEON2 = "#5A1ACB"  # morado oscuro
TEXT = "#F5E9FF"
MUTED = "#CFC7FF"

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("dark-blue")


class SynthonyGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Synthony — Futurist Edition")
        self.root.geometry("1150x740")
        self.root.configure(bg=BG)
        self.root.withdraw()  # Esconder hasta que el splash se cierre

        # Player backend (VLC)
        try:
            self.vlc_instance = vlc.Instance()
            self.vlc_player = self.vlc_instance.media_player_new()
        except Exception as e:
            messagebox.showwarning("VLC", f"VLC no disponible: {e}")
            self.vlc_instance = None
            self.vlc_player = None

        # Data & connectors
        self.artistas_catalog = [
            Artista(nombre_artistico="AuraVocal", es_modelo_de_voz=True),
            Artista(nombre_artistico="TitanBeats", es_modelo_de_voz=True),
            Artista(nombre_artistico="CypherSynth", es_modelo_de_voz=True),
            Artista(nombre_artistico="EchoLyric", es_modelo_de_voz=True),
        ]

        # Estado y variables de UI
        self.usuario_actual: Optional[Usuario] = None
        self.motor_ia = MotorIA(modelos_de_voz=self.artistas_catalog)
        self.reproductor = Reproductor()
        self.spotify = SpotifyConnector()
        self.ia_connector = ia
        self.current_duration_ms = 0
        self.is_playing = False
        self.play_btn = None
        self.track_title = None
        self.track_artist = None

        # --- Inicia el flujo con Login ---
        self.root.after(0, lambda: self._show_login_window(self.root))

    def _show_login_window(self, master):
        """Maneja la ventana de login (usando la estructura anterior)."""

        class LoginWindow(ctk.CTkToplevel):
            def __init__(self, master, on_success_callback):
                super().__init__(master)
                self.title("Inicio de Sesión - Synthony")
                self.geometry("400x350")
                self.transient(master)
                self.grab_set()
                self.resizable(False, False)
                self.on_success_callback = on_success_callback

                # Centrar la ventana
                self.update_idletasks()
                w = self.winfo_width()
                h = self.winfo_height()
                x = (self.winfo_screenwidth() // 2) - (w // 2)
                y = (self.winfo_screenheight() // 2) - (h // 2)
                self.geometry(f"+{x}+{y}")

                self._build_login_ui()

            def _build_login_ui(self):
                frame = ctk.CTkFrame(self, fg_color=BG)
                frame.pack(fill="both", expand=True, padx=20, pady=20)

                ctk.CTkLabel(frame, text="BIENVENIDO", font=("Montserrat ExtraBold", 24), text_color=NEON1).pack(
                    pady=(10, 5))
                ctk.CTkLabel(frame, text="Accede a tu cuenta Futurista", font=("Montserrat Medium", 12),
                             text_color=MUTED).pack(pady=(0, 20))

                self.username_var = ctk.StringVar(value="usuario")  # Autocompletar para demo
                self.password_var = ctk.StringVar(value="1234")  # Autocompletar para demo

                ctk.CTkLabel(frame, text="Usuario:", text_color=TEXT, anchor="w").pack(fill="x", pady=(10, 0))
                ctk.CTkEntry(frame, textvariable=self.username_var, placeholder_text="Nombre de usuario").pack(fill="x",
                                                                                                               pady=5)

                ctk.CTkLabel(frame, text="Contraseña:", text_color=TEXT, anchor="w").pack(fill="x", pady=(10, 0))
                ctk.CTkEntry(frame, textvariable=self.password_var, placeholder_text="Contraseña", show="*").pack(
                    fill="x", pady=5)

                ctk.CTkButton(frame, text="Iniciar Sesión", command=self._handle_login, fg_color=NEON1,
                              hover_color=NEON2).pack(fill="x", pady=20)

                self.bind('<Return>', lambda event: self._handle_login())

            def _handle_login(self):
                username = self.username_var.get().strip()
                password = self.password_var.get().strip()

                if username == "usuario" and password == "1234":
                    usuario_logueado = Usuario(nombre_usuario=username, email=f"{username}@synthony.com")
                    self.on_success_callback(usuario_logueado)
                    self.destroy()
                else:
                    messagebox.showerror("Error de Autenticación", "Usuario o contraseña incorrectos.")

        LoginWindow(master, self._on_login_successful)

    def _on_login_successful(self, usuario: Usuario):
        """Callback ejecutado después del login."""
        self.usuario_actual = usuario
        self._show_splash_then_build()

    # ---------- SPLASH / BOOT ----------
    def _show_splash_then_build(self):
        """Maneja la animación de inicio y llama a _build_main_ui al finalizar."""
        splash = ctk.CTkToplevel()
        splash.title("Synthony — Futurist Edition")
        splash.geometry("600x320")
        splash.configure(fg_color="#0b0b0f")
        splash.overrideredirect(True)
        splash.attributes("-topmost", True)
        splash.lift()
        splash.attributes("-alpha", 0.0)

        frame = ctk.CTkFrame(splash, fg_color="#121217", corner_radius=20)
        frame.pack(expand=True, fill="both", padx=20, pady=20)

        lbl = ctk.CTkLabel(frame, text="Synthony", font=("Montserrat ExtraBold", 38), text_color=NEON1)
        lbl.pack(pady=(80, 10))

        subt = ctk.CTkLabel(frame, text="Iniciando motor IA...", font=("Montserrat Medium", 16), text_color=MUTED)
        subt.pack(pady=(0, 30))

        progress = ctk.CTkProgressBar(frame, width=420, height=12, corner_radius=10)
        progress.set(0)
        progress.pack(pady=15)

        # Centrar la ventana
        splash.update_idletasks()
        w = splash.winfo_width()
        h = splash.winfo_height()
        x = (self.root.winfo_screenwidth() // 2) - (w // 2)
        y = (self.root.winfo_screenheight() // 2) - (h // 2)
        splash.geometry(f"+{x}+{y}")
        splash.attributes("-alpha", 1.0)

        # Función de animación del hilo
        def boot_anim():
            # Progreso
            for i in range(110):
                self.root.after(0, lambda p=i / 100: progress.set(p))
                time.sleep(0.05)

            # Fade out
            for opacity in range(100, -1, -8):
                self.root.after(0, lambda o=opacity / 100: splash.attributes("-alpha", o))
                time.sleep(0.03)

            self.root.after(0, splash.destroy)
            self.root.after(0, self.root.deiconify)
            self.root.after(0, self._build_main_ui)

        threading.Thread(target=boot_anim, daemon=True).start()

    # ---------- MAIN UI ----------
    def _build_main_ui(self):
        self.root.title(f"Synthony — Sesión de {self.usuario_actual.nombre_usuario}")

        # main frame
        self.main = ctk.CTkFrame(self.root, fg_color=BG)
        self.main.pack(fill="both", expand=True)

        # Tabview
        self.tabview = ctk.CTkTabview(self.main, width=1080)
        self.tabview.add("Explorar")
        self.tabview.add("Crear Canción IA")
        self.tabview.add("Mi Bóveda")
        self.tabview.pack(padx=20, pady=(20, 140), fill="both", expand=True)

        # build tabs
        self._build_explorar_tab()
        self._build_crear_tab()
        self._build_boveda_tab()

        # bottom player bar (always visible)
        self._build_player_bar()

        # poll for player progress
        self._poll_vlc()

    # ---------- TAB EXPLORAR ----------
    def _build_explorar_tab(self):
        frame = self.tabview.tab("Explorar")
        top = ctk.CTkFrame(frame, fg_color="#0b0b0b")
        top.pack(fill="x", padx=14, pady=14)
        self.search_var = ctk.StringVar()
        ctk.CTkEntry(top, placeholder_text="Buscar canción o artista...", textvariable=self.search_var, width=560).pack(
            side="left", padx=(8, 6))
        ctk.CTkButton(top, text="Buscar", fg_color=NEON1, command=self.on_search).pack(side="left")

        # results container (scrollable)
        self.results_frame = ctk.CTkScrollableFrame(frame, fg_color="#0a0a0a")
        self.results_frame.pack(fill="both", expand=True, padx=14, pady=(0, 12))

        self.search_results = []

    def on_search(self):
        q = self.search_var.get().strip()
        if not q:
            messagebox.showinfo("Buscar", "Escribe algo para buscar.")
            return
        # clear
        for w in self.results_frame.winfo_children():
            w.destroy()
        lbl = ctk.CTkLabel(self.results_frame, text="Buscando...", text_color=MUTED)
        lbl.pack(pady=8)

        def worker():
            try:
                tracks = self.spotify.search_tracks(q, limit=25)
            except Exception as e:
                print("Error Spotify:", e)
                tracks = []

            def ui_update():
                for w in self.results_frame.winfo_children():
                    w.destroy()
                if not tracks:
                    ctk.CTkLabel(self.results_frame, text="Sin resultados", text_color=MUTED).pack(pady=12)
                    self.search_results = []
                    return
                self.search_results = tracks
                for idx, t in enumerate(tracks):
                    title = t.get("name", "Sin título")
                    artist = ", ".join(t.get("artists", [])) if t.get("artists") else "Desconocido"
                    row = ctk.CTkFrame(self.results_frame, fg_color="#111111")
                    row.pack(fill="x", padx=8, pady=6)
                    lbl = ctk.CTkLabel(row, text=f"{title}\n{artist}", anchor="w", text_color=TEXT)
                    lbl.pack(side="left", padx=10, pady=8)

                    # Añadimos un pequeño indicador si no hay preview, implica búsqueda en YT
                    indicator = "▶"
                    if not t.get("preview_url"):
                        indicator = "▶"

                    btn = ctk.CTkButton(row, text=indicator, width=60, fg_color=NEON2,
                                        command=lambda i=idx: self._play_from_search(i))
                    btn.pack(side="right", padx=8)

            self.root.after(0, ui_update)

        threading.Thread(target=worker, daemon=True).start()

    def _play_from_search(self, idx):
        if idx < 0 or idx >= len(self.search_results):
            return
        tr = self.search_results[idx]
        title = tr.get("name", "Sin título")
        artist = ", ".join(tr.get("artists", [])) if tr.get("artists") else "Desconocido"
        # Build a track_dict compatible with play_track
        track = {
            "name": title,
            "artists": tr.get("artists", []),
            "preview_url": tr.get("preview_url"),
            # NOTA: Spotify API ya no devuelve thumbnails directamente en la búsqueda
            "thumbnail": tr.get("thumbnail") or tr.get("album_image")
        }
        self.play_track(track, title=title, artist=artist)

    # ---------- TAB CREAR CANCIÓN IA ----------
    def _build_crear_tab(self):
        frame = self.tabview.tab("Crear Canción IA")
        ctk.CTkLabel(frame, text="Escribe la letra o prompt para la IA:", text_color=MUTED).pack(anchor="w", padx=12,
                                                                                                 pady=(12, 4))
        self.letra_box = ctk.CTkTextbox(frame, height=160, width=920)
        self.letra_box.pack(padx=12, pady=(0, 8))
        ctk.CTkLabel(frame, text="Selecciona la voz/modelo:", text_color=MUTED).pack(anchor="w", padx=12)
        self.artist_select = ctk.CTkComboBox(frame, values=[a.nombre_artistico for a in self.artistas_catalog],
                                             width=300)
        self.artist_select.set(self.artistas_catalog[0].nombre_artistico)
        self.artist_select.pack(padx=12, pady=(6, 8))
        self.ia_progress = ctk.CTkProgressBar(frame, width=700)
        self.ia_progress.set(0)
        self.ia_progress.pack(padx=12, pady=(6, 2))
        ctk.CTkButton(frame, text="✨ Generar canción IA", fg_color=NEON2, command=self.on_generate_song).pack(padx=12,
                                                                                                              pady=8)
        self.ia_status = ctk.CTkLabel(frame, text="", text_color=MUTED)
        self.ia_status.pack(pady=(4, 0))

    def on_generate_song(self):
        prompt = self.letra_box.get("1.0", "end").strip()
        if not prompt:
            messagebox.showinfo("Generar IA", "Escribe la letra o prompt.")
            return
        artist_name = self.artist_select.get()
        artist_obj = next((a for a in self.artistas_catalog if a.nombre_artistico == artist_name), None)
        if not artist_obj:
            messagebox.showerror("IA", "Modelo no disponible.")
            return

        # animate progress
        self.ia_status.configure(text=f"🎶 Generando canción con la voz de {artist_name}...")
        self.ia_progress.set(0)

        def worker():
            try:
                # call real IA connector (this may fallback to simulated inside)
                cancion = self.ia_connector.generate_song(prompt, artist_obj)
                if cancion:
                    # ask for title
                    titulo = simpledialog.askstring("Nombre de la canción", "Escribe el nombre de tu nueva creación:")
                    if not titulo:
                        titulo = cancion.titulo or f"Creación IA - {artist_name}"

                    # Asegurar que sea CancionGenerada
                    if not isinstance(cancion, CancionGenerada):
                        cancion = CancionGenerada(
                            titulo=titulo,
                            duracion_segundos=getattr(cancion, "duracion_segundos", 60),
                            letra_proporcionada=getattr(cancion, "letra_proporcionada", prompt),
                            modelo_voz_utilizado=artist_obj,
                            archivo_audio_url=getattr(cancion, "archivo_audio_url", "")
                        )

                    cancion.titulo = titulo

                    # store in bóveda
                    def guardar_cancion():
                        self.usuario_actual.boveda_personal.almacenar_creacion(cancion)
                        messagebox.showinfo("Generación IA", f"Canción '{titulo}' guardada en tu bóveda.")
                        self._refresh_boveda()

                    self.root.after(0, guardar_cancion)

            except Exception as e:
                print("Error generar IA:", e)
                self.root.after(0, lambda err=e: messagebox.showerror("Error IA", str(err)))
            finally:
                self.root.after(0, lambda: self.ia_status.configure(text=""))
                self.root.after(0, lambda: self.ia_progress.set(0))

        # progress animation while worker runs
        def progress_anim():
            for i in range(100):
                self.ia_progress.set(i / 100)
                time.sleep(0.05)
                # stop early if worker done
                if not worker_thread.is_alive():
                    break
            self.ia_progress.set(1.0)

        worker_thread = threading.Thread(target=worker, daemon=True)
        worker_thread.start()
        threading.Thread(target=progress_anim, daemon=True).start()

    # ---------- TAB MI BÓVEDA ----------
    def _build_boveda_tab(self):
        frame = self.tabview.tab("Mi Bóveda")
        self.boveda_container = ctk.CTkScrollableFrame(frame, fg_color="#0a0a0a")
        self.boveda_container.pack(fill="both", expand=True, padx=12, pady=12)
        self._refresh_boveda()

    def _refresh_boveda(self):
        for w in self.boveda_container.winfo_children():
            w.destroy()

        # Usamos self.usuario_actual
        if not self.usuario_actual or not self.usuario_actual.boveda_personal.creaciones:
            ctk.CTkLabel(self.boveda_container, text="Tu bóveda está vacía.", text_color=MUTED).pack(pady=20)
            return

        for idx, c in enumerate(self.usuario_actual.boveda_personal.creaciones):
            row = ctk.CTkFrame(self.boveda_container, fg_color="#121212")
            row.pack(fill="x", padx=8, pady=6)
            txt = f"{c.titulo} — {c.modelo_voz_utilizado.nombre_artistico}"
            ctk.CTkLabel(row, text=txt, text_color=TEXT).pack(side="left", padx=8, pady=8)
            ctk.CTkButton(row, text="▶", fg_color=NEON1, width=48, command=lambda i=idx: self._play_boveda(i)).pack(
                side="right", padx=8)

    def _play_boveda(self, idx):
        c = self.usuario_actual.boveda_personal.creaciones[idx]
        track = {
            "name": c.titulo,
            "artists": [c.modelo_voz_utilizado.nombre_artistico],
            "preview_url": c.archivo_audio_url,
            "thumbnail": None
        }
        self.play_track(track, title=c.titulo, artist=c.modelo_voz_utilizado.nombre_artistico)

    # ---------- PLAYER BAR ----------
    def _build_player_bar(self):
        # container
        self.player_bar = ctk.CTkFrame(self.root, height=120, fg_color="#070708")
        self.player_bar.pack(side="bottom", fill="x")

        # cover canvas (circular progress overlay)
        self.cover_canvas = ctk.CTkCanvas(self.player_bar, width=96, height=96, highlightthickness=0, bg=BG)
        self.cover_canvas.place(x=18, y=12)
        self._draw_cover_placeholder()

        # textual info
        self.track_title = ctk.CTkLabel(self.player_bar, text="Nada reproduciéndose", text_color=TEXT,
                                        font=("Segoe UI", 14, "bold"))
        self.track_title.place(x=130, y=18)
        self.track_artist = ctk.CTkLabel(self.player_bar, text="", text_color=MUTED)
        self.track_artist.place(x=130, y=48)

        # progress
        self.progress_var = ctk.DoubleVar(value=0.0)
        self.progress_bar = ctk.CTkProgressBar(self.player_bar, width=600, variable=self.progress_var)
        self.progress_bar.place(x=260, y=72)

        # play/pause button
        self.play_btn = ctk.CTkButton(self.player_bar, text="▶", width=54, height=44, fg_color=NEON1,
                                      command=self.toggle_play)
        self.play_btn.place(x=900, y=26)

        # store cover image object handle
        self.cover_photo = None
        self.current_duration_ms = 0
        self.is_playing = False

    def _draw_cover_placeholder(self):
        c = self.cover_canvas
        c.delete("all")
        c.create_rectangle(6, 6, 90, 90, fill="#111111", outline=NEON2, width=2)
        c.create_text(48, 48, text="SY", fill=TEXT, font=("Segoe UI", 18, "bold"))

    def _set_cover_from_url(self, url):
        try:
            r = requests.get(url, timeout=6)
            r.raise_for_status()
            img = Image.open(io.BytesIO(r.content)).convert("RGBA").resize((80, 80), Image.LANCZOS)
            self.cover_photo = ImageTk.PhotoImage(img)
            self.cover_canvas.delete("all")
            self.cover_canvas.create_image(48, 48, image=self.cover_photo)
        except Exception as e:
            print("Cover load failed:", e)
            self._draw_cover_placeholder()

    # ---------- PLAY / STREAM logic ----------
    def play_track(self, track_dict, title=None, artist=None):
        """
        Unified play. track_dict keys:
        - preview_url (may be spotify preview or full url or None)
        - name, artists, thumbnail
        """
        # update UI text
        title = title or track_dict.get("name", "Sin título")
        artist = artist or (", ".join(track_dict.get("artists", [])) if track_dict.get("artists") else "Desconocido")
        self.track_title.configure(text=title)
        self.track_artist.configure(text=artist)

        thumb = track_dict.get("thumbnail") or track_dict.get("album_image")
        if thumb:
            threading.Thread(target=lambda: self._set_cover_from_url(thumb), daemon=True).start()
        else:
            self._draw_cover_placeholder()

        # stop previous
        self.stop()

        # play via VLC stream or direct preview url
        def worker():
            stream_url = None
            try:
                preview = track_dict.get("preview_url")

                if preview:
                    audio_source_url = preview
                else:
                    # search yt and get stream url
                    ydl_opts = {"format": "bestaudio/best", "quiet": True, "no_warnings": True,
                                "default_search": "ytsearch1:"}
                    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                        q = f"{track_dict.get('name', '')} {' '.join(track_dict.get('artists', []))}"
                        info = ydl.extract_info(q, download=False)
                        if "entries" in info:
                            info = info["entries"][0]
                        stream_url = info.get("url")

                        if not stream_url:
                            raise ValueError("No se pudo obtener URL de stream de YouTube.")

                        audio_source_url = stream_url

                        # if thumbnail available on info and not set, update
                        if not thumb and info.get("thumbnail"):
                            threading.Thread(target=lambda: self._set_cover_from_url(info.get("thumbnail")),
                                             daemon=True).start()

                # Iniciar la reproducción con la URL obtenida
                media = self.vlc_instance.media_new(audio_source_url)
                self.vlc_player.set_media(media)
                self.vlc_player.play()

                # allow vlc to populate duration
                time.sleep(0.6)
                self.current_duration_ms = max(1, self.vlc_player.get_length())

                # 🎯 CORRECCIÓN DEL ERROR NoneType: 'nombre_artistico'
                artista_reproduciendo = Artista(nombre_artistico=artist, es_modelo_de_voz=False)

                # inform Reproductor model
                cur_content = CancionGenerada(
                    titulo=title,
                    duracion_segundos=int(self.current_duration_ms / 1000),
                    letra_proporcionada=f"Stream desde {'YouTube' if stream_url else 'Spotify'}",
                    # Fuente para el modelo
                    modelo_voz_utilizado=artista_reproduciendo,  # <<-- OBJETO ARTISTA REQUERIDO
                    archivo_audio_url=audio_source_url
                )

                self.reproductor.reproducir(cur_content)
                self.is_playing = True
                self.play_btn.configure(text="⏸")
            except Exception as e:
                print("Playback error:", e)
                self.root.after(0, lambda err=e: messagebox.showerror("Reproducir", f"No se pudo reproducir: {err}"))

        threading.Thread(target=worker, daemon=True).start()

    def stop(self):
        try:
            if self.vlc_player and self.vlc_player.is_playing():
                self.vlc_player.stop()
        except Exception:
            pass
        self.is_playing = False
        self.play_btn.configure(text="▶")
        self.progress_var.set(0)

    def toggle_play(self):
        try:
            if self.vlc_player is None:
                return
            state = self.vlc_player.get_state()
            # States: Playing, Paused, etc.
            if state == vlc.State.Playing:
                self.vlc_player.pause()
                self.is_playing = False
                self.play_btn.configure(text="▶")
            else:
                self.vlc_player.play()
                self.is_playing = True
                self.play_btn.configure(text="⏸")
        except Exception as e:
            print("Toggle play error:", e)

    # ---------- POLL PLAYER ----------
    def _poll_vlc(self):
        try:
            if self.vlc_player and self.vlc_player.is_playing():
                pos = self.vlc_player.get_time()  # ms
                dur = max(1, self.current_duration_ms)
                frac = min(1.0, max(0.0, pos / dur)) if dur > 0 else 0.0
                self.progress_var.set(frac)
        except Exception:
            pass
        self.root.after(400, self._poll_vlc)


def main():
    app = ctk.CTk()
    SynthonyGUI(app)
    app.mainloop()


if __name__ == "__main__":
    main()