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

    def _build_explorar_tab(self):
        frame = self.tab_explorar
        ttk.Label(frame, text="Buscar canciones en Spotify:").pack(pady=8)
        self.query_var = tk.StringVar()
        ttk.Entry(frame, textvariable=self.query_var, width=40).pack()
        ttk.Button(frame, text="Buscar", command=self.on_search).pack(pady=4)
        self.results_listbox = tk.Listbox(frame, height=15)
        self.results_listbox.pack(fill="both", expand=True, padx=10, pady=4)
        ttk.Button(frame, text="Reproducir preview", command=self.on_play_preview).pack()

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
                    self.results_listbox.insert(tk.END, label)
            except Exception as e:
                self.results_listbox.delete(0, tk.END)
                self.results_listbox.insert(tk.END, f"Error: {e}")

        threading.Thread(target=run_search, daemon=True).start()

    def on_play_preview(self):
        sel = self.results_listbox.curselection()
        if not sel:
            messagebox.showinfo("Reproducir", "Selecciona una canción.")
            return
        track = self.results[sel[0]]
        preview = track.get("preview_url")
        if preview:
            webbrowser.open(preview)
        else:
            messagebox.showinfo("Preview", "Esta canción no tiene preview disponible.")

    # --- Tab Crear canción IA ---
    def _build_crear_tab(self):
        frame = self.tab_crear
        ttk.Label(frame, text="Escribe la letra o descripción:").pack(anchor="w", padx=10, pady=(10, 0))
        self.letra_text = scrolledtext.ScrolledText(frame, height=10)
        self.letra_text.pack(fill="x", padx=10, pady=4)

        ttk.Label(frame, text="Selecciona la voz o artista modelo:").pack(anchor="w", padx=10)
        self.artista_var = tk.StringVar()
        artista_names = [a.nombre_artistico for a in self.artistas_catalog]
        self.artista_combo = ttk.Combobox(
            frame, values=artista_names, state="readonly", textvariable=self.artista_var
        )
        self.artista_combo.current(0)
        self.artista_combo.pack(anchor="w", padx=10, pady=4)

        ttk.Button(frame, text="🎶 Generar canción IA", command=self.on_generate_song).pack(pady=10)
        self.progress_label = ttk.Label(frame, text="")
        self.progress_label.pack()

    def on_generate_song(self):
        letra = self.letra_text.get("1.0", tk.END).strip()
        if not letra:
            messagebox.showinfo("Generar", "Escribe una letra primero.")
            return
        artista_nombre = self.artista_var.get()
        artista_obj = next(a for a in self.artistas_catalog if a.nombre_artistico == artista_nombre)

        def worker():
            self.progress_label.config(text="Generando canción con IA...")
            try:
                cancion = self.ia_connector.generate_song(letra, artista_obj)
                if cancion:
                    self.usuario.boveda_personal.almacenar_creacion(cancion)
                    self._refresh_boveda()
                    messagebox.showinfo("Éxito", f"Canción generada: {cancion.titulo}")
            except Exception as e:
                messagebox.showerror("Error", f"Ocurrió un error: {e}")
            finally:
                self.progress_label.config(text="")

        threading.Thread(target=worker, daemon=True).start()

    # --- Tab Bóveda ---
    def _build_boveda_tab(self):
        frame = self.tab_boveda
        ttk.Label(frame, text="Mis creaciones guardadas:").pack(anchor="w", padx=10, pady=6)
        self.boveda_list = tk.Listbox(frame, height=15)
        self.boveda_list.pack(fill="both", expand=True, padx=10)
        ttk.Button(frame, text="▶ Reproducir", command=self.on_play_boveda).pack(pady=4)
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
            webbrowser.open(creacion.archivo_audio_url)
        else:
            messagebox.showinfo("Reproducir", "No hay archivo disponible.")


def main():
    root = tk.Tk()
    app = SynthonyGUI(root)
    root.mainloop()

    if __name__ == "__main__":
        main()

