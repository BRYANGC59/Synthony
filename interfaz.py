# interfaz.py
import os
import threading
import requests
import yt_dlp
import vlc
import io
import math
import time
from PIL import Image, ImageTk

import customtkinter as ctk
from tkinter import messagebox, filedialog

# Importa tus modelos y conectores existentes
from model import Artista, Usuario, MotorIA, Reproductor
from spotify_connector import SpotifyConnector
from ia_connector import IAConnector

# ---- Config visual / colores ----
BG_COLOR = "#0B0B0C"
MUTED_TEXT = "#EDE6FF"
ACCENT1 = "#8A2BE2"  # morado vibrante
ACCENT2 = "#5A1ACB"  # morado oscuro


class SynthonyGUI:
    def __init__(self, root):
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("dark-blue")
        self.root = root
        self.root.title("Synthony — AI Music Experience")
        self.root.geometry("1100x720")
        self.root.configure(bg=BG_COLOR)

        # Inicializar reproductor (VLC)
        self.vlc_instance = vlc.Instance()
        self.player = self.vlc_instance.media_player_new()
        self.current_media = None
        self.is_playing = False
        self.current_duration_ms = 0

        # Datos y conectores
        self.artistas_catalog = [
            Artista(nombre_artistico="Bad Bunny", es_modelo_de_voz=True),
            Artista(nombre_artistico="Rosalía", es_modelo_de_voz=True),
            Artista(nombre_artistico="Shakira", es_modelo_de_voz=True),
            Artista(nombre_artistico="The Weeknd", es_modelo_de_voz=True),
        ]
        self.usuario = Usuario(nombre_usuario="DemoUser", email="demo@synthony.local")
        self.motor_ia = MotorIA(modelos_de_voz=self.artistas_catalog)
        self.spotify = SpotifyConnector()  # tu conector con credenciales embebidas
        self.ia_connector = IAConnector(modelos_disponibles=self.artistas_catalog)

        # Layout: main frame + tabview + bottom player
        self.main_frame = ctk.CTkFrame(self.root, fg_color=BG_COLOR)
        self.main_frame.pack(fill="both", expand=True)

        # Tabview (Explorar / Crear IA / Mi Bóveda)
        self.tabview = ctk.CTkTabview(self.main_frame, width=980)
        self.tabview.add("Explorar")
        self.tabview.add("Crear Canción IA")
        self.tabview.add("Mi Bóveda")
        self.tabview.pack(padx=20, pady=(20, 110), fill="both", expand=True)  # leave space bottom for player

        self._build_explorar_tab()
        self._build_crear_tab()
        self._build_boveda_tab()

        # Bottom player bar (fixed)
        self._build_player_bar()

        # Poller para actualizar progreso
        self._poll_player()

    # -----------------------
    # Tab: Explorar
    # -----------------------
    def _build_explorar_tab(self):
        frame = self.tabview.tab("Explorar")
        # Search area
        top = ctk.CTkFrame(frame, fg_color="#0f0f11")
        top.pack(fill="x", padx=12, pady=12)
        self.search_var = ctk.StringVar()
        ctk.CTkEntry(top, placeholder_text="Buscar canción o artista...", textvariable=self.search_var, width=520).pack(side="left", padx=8, pady=12)
        ctk.CTkButton(top, text="Buscar", fg_color=ACCENT1, command=self.on_search, width=110).pack(side="left", padx=6)

        # Results list + details
        content = ctk.CTkFrame(frame, fg_color="#0a0a0a")
        content.pack(fill="both", expand=True, padx=12, pady=6)

        self.results_listbox = ctk.CTkScrollableFrame(content, corner_radius=6)
        self.results_listbox.pack(side="left", fill="both", expand=True, padx=(6, 12), pady=8)

        # Right side actions
        right = ctk.CTkFrame(content, width=320, fg_color="#0f0f11")
        right.pack(side="left", fill="y", pady=8)
        ctk.CTkLabel(right, text="Acciones", text_color=MUTED_TEXT, font=("Segoe UI", 12, "bold")).pack(pady=(12, 8))
        ctk.CTkButton(right, text="Reproducir selección", fg_color=ACCENT2, command=self.on_play_selected, width=220).pack(pady=8)
        ctk.CTkButton(right, text="Agregar a playlist (local)", command=self.on_add_to_playlist, width=220).pack(pady=8)
        ctk.CTkButton(right, text="Obtener detalles", command=self.on_show_details, width=220).pack(pady=8)

        self.search_results = []  # list of dicts returned by spotify_connector.search_tracks

    def on_search(self):
        query = self.search_var.get().strip()
        if not query:
            messagebox.showinfo("Buscar", "Escribe algo para buscar.")
            return
        # clear results area
        for widget in self.results_listbox.winfo_children():
            widget.destroy()
        loading = ctk.CTkLabel(self.results_listbox, text="Buscando...", text_color=MUTED_TEXT)
        loading.pack(pady=12)

        def worker():
            try:
                tracks = self.spotify.search_tracks(query, limit=20)
            except Exception as e:
                tracks = []
                print("Error buscando en Spotify:", e)
            # update UI in main thread
            def update_ui():
                for w in self.results_listbox.winfo_children():
                    w.destroy()
                if not tracks:
                    ctk.CTkLabel(self.results_listbox, text="Sin resultados", text_color=MUTED_TEXT).pack(pady=12)
                    self.search_results = []
                    return
                self.search_results = tracks
                for i, t in enumerate(tracks):
                    title = t.get("name", "Sin título")
                    artist = (", ".join(t.get("artists")) ) if t.get("artists") else "Desconocido"
                    frame = ctk.CTkFrame(self.results_listbox, fg_color="#121212")
                    frame.pack(fill="x", padx=8, pady=6)
                    lbl = ctk.CTkLabel(frame, text=f"{title}\n{artist}", anchor="w", text_color=MUTED_TEXT)
                    lbl.pack(side="left", padx=(8,12), pady=8)
                    btn = ctk.CTkButton(frame, text="▶", width=44,
                                        fg_color=ACCENT1, command=lambda idx=i: self._play_from_results(idx))
                    btn.pack(side="right", padx=8, pady=8)
            self.root.after(0, update_ui)

        threading.Thread(target=worker, daemon=True).start()

    def _play_from_results(self, idx):
        # Called when user clicks play on search result
        if idx < 0 or idx >= len(self.search_results):
            return
        track = self.search_results[idx]
        title = track.get("name", "Sin título")
        artist = (", ".join(track.get("artists"))) if track.get("artists") else "Desconocido"
        # Start playback via unified play function (source-agnostic)
        self.play_track(track, title=title, artist=artist)

    def on_play_selected(self):
        # play currently selected item (first in list for simplicity)
        # select top result if no selection
        if not self.search_results:
            messagebox.showinfo("Reproducir", "No hay canciones en la lista.")
            return
        self._play_from_results(0)

    def on_add_to_playlist(self):
        # simple local playlist: ask for name, add first result as example
        if not self.search_results:
            messagebox.showinfo("Playlist", "No hay canciones para agregar.")
            return
        song = self.search_results[0]
        artista = Artista(nombre_artistico=", ".join(song.get("artists", ["Desconocido"])))
        # create a temp song object to add to user's playlist
        tmp = type("TmpSong", (), {})()
        tmp.titulo = song.get("name")
        tmp.artista = artista
        tmp.duracion_segundos = 30
        pl = self.usuario.crear_playlist("Mis Favoritas (local)")
        pl.agregar_cancion(tmp)
        messagebox.showinfo("Playlist", f"'{tmp.titulo}' añadida a playlist '{pl.nombre}'")

    def on_show_details(self):
        if not self.search_results:
            messagebox.showinfo("Detalles", "No hay resultados.")
            return
        t = self.search_results[0]
        details = f"Título: {t.get('name')}\nArtistas: {', '.join(t.get('artists', []))}\nPreview: {t.get('preview_url')}"
        messagebox.showinfo("Detalles", details)

    # -----------------------
    # Tab: Crear Canción IA
    # -----------------------
    def _build_crear_tab(self):
        frame = self.tabview.tab("Crear Canción IA")
        # Text area for prompt/lyrics
        ctk.CTkLabel(frame, text="Escribe la letra o descripción:", text_color=MUTED_TEXT).pack(anchor="w", padx=12, pady=(12,6))
        self.letra_box = ctk.CTkTextbox(frame, height=160, width=900)
        self.letra_box.pack(padx=12, pady=(0,8))
        # Artist selector
        ctk.CTkLabel(frame, text="Elige modelo de voz:", text_color=MUTED_TEXT).pack(anchor="w", padx=12, pady=(6,2))
        self.artist_select = ctk.CTkComboBox(frame, values=[a.nombre_artistico for a in self.artistas_catalog], width=300)
        self.artist_select.set(self.artistas_catalog[0].nombre_artistico)
        self.artist_select.pack(padx=12, pady=(0,8))
        ctk.CTkButton(frame, text="Generar canción IA", fg_color=ACCENT2, command=self.on_generate_song).pack(padx=12, pady=10)
        self.ia_status = ctk.CTkLabel(frame, text="", text_color=MUTED_TEXT)
        self.ia_status.pack(pady=(4,0))

    def on_generate_song(self):
        prompt = self.letra_box.get("1.0", "end").strip()
        if not prompt:
            messagebox.showinfo("Generar IA", "Escribe una letra o prompt primero.")
            return
        artist_name = self.artist_select.get()
        artist_obj = next((a for a in self.artistas_catalog if a.nombre_artistico == artist_name), None)
        self.ia_status.configure(text="Generando canción... esto puede tardar.")
        def worker():
            try:
                cancion = self.ia_connector.generate_song(prompt, artist_obj)
                if cancion:
                    self.usuario.boveda_personal.almacenar_creacion(cancion)
                    self._refresh_boveda()
                    self.root.after(0, lambda: messagebox.showinfo("Generación IA", f"Canción creada: {cancion.titulo}"))
            except Exception as e:
                print("Error IA:", e)
                self.root.after(0, lambda: messagebox.showerror("Error IA", str(e)))
            finally:
                self.root.after(0, lambda: self.ia_status.configure(text=""))
        threading.Thread(target=worker, daemon=True).start()

    # -----------------------
    # Tab: Mi Bóveda
    # -----------------------
    def _build_boveda_tab(self):
        frame = self.tabview.tab("Mi Bóveda")
        ctk.CTkLabel(frame, text="Mis creaciones guardadas:", text_color=MUTED_TEXT).pack(anchor="w", padx=12, pady=(12,6))
        self.boveda_list = ctk.CTkScrollableFrame(frame)
        self.boveda_list.pack(fill="both", expand=True, padx=12, pady=8)
        self._refresh_boveda()

    def _refresh_boveda(self):
        for w in self.boveda_list.winfo_children():
            w.destroy()
        for i, c in enumerate(self.usuario.boveda_personal.creaciones):
            f = ctk.CTkFrame(self.boveda_list, fg_color="#121212")
            f.pack(fill="x", padx=8, pady=6)
            ctk.CTkLabel(f, text=f"{c.titulo} — {c.modelo_voz_utilizado.nombre_artistico}", text_color=MUTED_TEXT).pack(side="left", padx=8, pady=8)
            ctk.CTkButton(f, text="▶", width=44, fg_color=ACCENT1, command=lambda idx=i: self._play_boveda(idx)).pack(side="right", padx=8, pady=8)

    def _play_boveda(self, idx):
        creacion = self.usuario.boveda_personal.creaciones[idx]
        # If creation has archivo_audio_url (url or file), try to play via VLC stream
        track = {"name": creacion.titulo, "artists": [creacion.modelo_voz_utilizado.nombre_artistico], "preview_url": creacion.archivo_audio_url}
        self.play_track(track, title=creacion.titulo, artist=creacion.modelo_voz_utilizado.nombre_artistico)

    # -----------------------
    # Player bar (bottom)
    # -----------------------
    def _build_player_bar(self):
        bar = ctk.CTkFrame(self.root, height=110, fg_color=("#0a0a0a"))
        bar.pack(side="bottom", fill="x")
        # gradient background: simulate using a canvas under the CTkFrame
        bg_canvas = ctk.CTkCanvas(bar, width=1100, height=110, highlightthickness=0, bg=BG_COLOR)
        bg_canvas.place(x=0, y=0)
        # left: cover + circular progress canvas
        self.cover_canvas = ctk.CTkCanvas(bar, width=100, height=100, highlightthickness=0, bg=BG_COLOR)
        self.cover_canvas.place(x=16, y=6)
        # placeholder image
        self.cover_img = None
        self.cover_photo = None
        self.cover_id = None
        self._draw_placeholder_cover()

        # center: title + artist
        self.track_title = ctk.CTkLabel(bar, text="Nada reproduciéndose", text_color=MUTED_TEXT, font=("Segoe UI", 14, "bold"))
        self.track_title.place(x=130, y=18)
        self.track_artist = ctk.CTkLabel(bar, text="", text_color="#CFC7FF")
        self.track_artist.place(x=130, y=48)

        # controls (play/pause)
        self.play_button = ctk.CTkButton(bar, text="▶", width=54, height=40, fg_color=ACCENT1, command=self.toggle_play)
        self.play_button.place(x=900, y=30)
        # progress slider (linear)
        self.progress_var = ctk.DoubleVar()
        self.progress_slider = ctk.CTkProgressBar(bar, orientation="horizontal", width=700, variable=self.progress_var)
        self.progress_slider.place(x=260, y=78)

        # for circular progress
        self.circular_arc = None
        self.pulse_scale = 1.0
        self.pulse_direction = 1

    def _draw_placeholder_cover(self):
        # simple colored rectangle as placeholder
        c = self.cover_canvas
        c.delete("all")
        # rounded rectangle simulated by oval/rect combination
        c.create_rectangle(4, 4, 96, 96, fill="#1a1a1a", outline=ACCENT2, width=2)
        c.create_text(50, 50, text="S\nY", fill=MUTED_TEXT, font=("Segoe UI", 18, "bold"))

    def _set_cover_from_url(self, url):
        try:
            r = requests.get(url, timeout=8)
            r.raise_for_status()
            image = Image.open(io.BytesIO(r.content)).convert("RGBA")
            image = image.resize((80, 80), Image.LANCZOS)
            self.cover_photo = ImageTk.PhotoImage(image)
            self.cover_canvas.delete("all")
            self.cover_canvas.create_image(50, 50, image=self.cover_photo)
        except Exception as e:
            print("No se pudo cargar portada:", e)
            self._draw_placeholder_cover()

    # -----------------------
    # Unified play function (source-agnostic)
    # -----------------------
    def play_track(self, track_dict, title=None, artist=None, thumb_url=None):
        """
        track_dict: dictionary that should include at least:
          - preview_url (may be None)
          - name
          - artists (list)
        This function tries:
          1) Play preview_url with VLC (if present)
          2) Else, query yt_dlp for audio stream url and play via VLC
        """
        self.stop_current()
        title = title or track_dict.get("name", "Sin título")
        artist = artist or (", ".join(track_dict.get("artists", [])) if track_dict.get("artists") else "Desconocido")
        self.track_title.configure(text=title)
        self.track_artist.configure(text=artist)
        # set cover if available
        thumb = track_dict.get("thumbnail") or track_dict.get("cover") or thumb_url
        if thumb:
            threading.Thread(target=lambda: self._set_cover_from_url(thumb), daemon=True).start()
        else:
            self._draw_placeholder_cover()

        # decide source
        preview = track_dict.get("preview_url")
        def worker_play():
            try:
                if preview:
                    # play the preview URL directly with VLC media (no download)
                    media = self.vlc_instance.media_new(preview)
                    self.player.set_media(media)
                    self.player.play()
                else:
                    # use yt_dlp to search and get stream URL (no download)
                    ydl_opts = {
                        "format": "bestaudio/best",
                        "quiet": True,
                        "no_warnings": True,
                        "default_search": "ytsearch1:",
                    }
                    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                        q = f"{track_dict.get('name', '')} {','.join(track_dict.get('artists', []))}"
                        info = ydl.extract_info(q, download=False)
                        if "entries" in info:
                            info = info["entries"][0]
                        # info['url'] is direct streamable url for VLC
                        stream_url = info.get("url")
                        # try thumbnail if available in info
                        if not thumb and info.get("thumbnail"):
                            threading.Thread(target=lambda: self._set_cover_from_url(info.get("thumbnail")), daemon=True).start()
                        media = self.vlc_instance.media_new(stream_url)
                        self.player.set_media(media)
                        self.player.play()
                # small delay for VLC to populate duration
                time.sleep(0.6)
                self.current_duration_ms = max(1, self.player.get_length())
                self.is_playing = True
                # update UI indicators
                self._start_pulse()
            except Exception as e:
                print("Error reproduciendo pista:", e)
                self.root.after(0, lambda: messagebox.showerror("Reproducir", f"No se pudo reproducir la canción: {e}"))

        threading.Thread(target=worker_play, daemon=True).start()

    def stop_current(self):
        try:
            if self.player and self.player.is_playing():
                self.player.stop()
        except Exception:
            pass
        self.is_playing = False
        self.current_duration_ms = 0
        self.progress_var.set(0)
        self._stop_pulse()

    def toggle_play(self):
        if self.player is None:
            return
        if self.player.is_playing():
            self.player.pause()
            self.is_playing = False
            self.play_button.configure(text="▶")
            self._stop_pulse()
        else:
            # if paused, resume; else if media exists start
            state = self.player.get_state()
            try:
                if state == vlc.State.Paused:
                    self.player.play()
                    self.is_playing = True
                    self.play_button.configure(text="⏸")
                    self._start_pulse()
                else:
                    # no media? just resume attempt
                    self.player.play()
                    self.is_playing = True
                    self.play_button.configure(text="⏸")
                    self._start_pulse()
            except Exception:
                pass

    # Pulse animation (subtle scale of a glow ring)
    def _start_pulse(self):
        self.play_button.configure(text="⏸")
        self.pulse_scale = 1.0
        self.pulse_direction = 1
        self._pulse_step()

    def _pulse_step(self):
        if not self.is_playing:
            return
        # draw ring with varying width
        c = self.cover_canvas
        c.delete("pulse")
        w = 48 + (math.sin(time.time() * 3) + 1) * 6  # oscillate
        # draw translucent ring
        x0, y0, x1, y1 = 10, 10, 90, 90
        c.create_oval(x0 - w/20, y0 - w/20, x1 + w/20, y1 + w/20, outline=ACCENT1, width=2, tags="pulse")
        # circular progress arc
        self._draw_circular_progress()
        self.root.after(120, self._pulse_step)

    def _stop_pulse(self):
        self.play_button.configure(text="▶")
        self.cover_canvas.delete("pulse")
        self._draw_placeholder_cover()

    def _draw_circular_progress(self):
        # draws circular arc proportional to player position
        c = self.cover_canvas
        c.delete("arc")
        try:
            pos = self.player.get_time()  # ms
            dur = max(1, self.current_duration_ms)
            frac = min(1.0, max(0.0, pos / dur))
            extent = int(frac * 360)
            if extent > 0:
                c.create_arc(6, 6, 94, 94, start=90, extent=-extent, style="arc", outline=ACCENT2, width=4, tags="arc")
        except Exception:
            pass

    # Poll player to update progress bar
    def _poll_player(self):
        try:
            if self.player and self.player.is_playing():
                pos = self.player.get_time()  # ms
                dur = max(1, self.current_duration_ms)
                frac = 0.0
                try:
                    frac = pos / dur
                except Exception:
                    frac = 0.0
                self.progress_var.set(frac)
                # update circular progress too
                self._draw_circular_progress()
            else:
                # if not playing, leave progress as is or zero
                pass
        except Exception:
            pass
        # schedule again
        self.root.after(400, self._poll_player)


def main():
    app = ctk.CTk()
    SynthonyGUI(app)
    app.mainloop()


if __name__ == "__main__":
    main()
