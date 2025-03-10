import numpy as np
import matplotlib.pyplot as plt
from scipy.io import wavfile
from scipy import signal
from scipy.fft import fft, fftfreq
import tkinter as tk
from tkinter import ttk, messagebox
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import sounddevice as sd
import seaborn as sns

class SoundAnalyzer:
    def __init__(self, master):
        self.master = master
        self.master.title("Analyseur de Son Avancé")
        sns.set_theme(style="whitegrid")  # Application du style seaborn
        
        # Configuration des paramètres
        self.duration = 10
        self.sample_rate = 44100
        self.noise_types = []
        
        # Interface graphique
        self.create_widgets()
        
    def create_widgets(self):
        # Frame de contrôle
        control_frame = ttk.Frame(self.master)
        control_frame.pack(pady=10)
        
        # Sélection des bruits
        self.noise_vars = {
            'Blanc': tk.BooleanVar(),
            'Rose': tk.BooleanVar(),
            'Sinus 440Hz': tk.BooleanVar(),
            'Carré 880Hz': tk.BooleanVar(),
            'Triangle 1320Hz': tk.BooleanVar(),
            'Dent de scie 1760Hz': tk.BooleanVar()
        }
        
        for i, (name, var) in enumerate(self.noise_vars.items()):
            cb = ttk.Checkbutton(control_frame, text=name, variable=var)
            cb.grid(row=i//3, column=i%3, padx=5, pady=2, sticky='w')
        
        # Boutons
        ttk.Button(control_frame, text="Générer Son", command=self.generate_sound).grid(row=2, column=0, pady=10)
        ttk.Button(control_frame, text="Analyser", command=self.analyze_sound).grid(row=2, column=1, pady=10)
        ttk.Button(control_frame, text="Lire Audio", command=self.play_audio).grid(row=2, column=2, pady=10)
        
        # Résultats
        result_frame = ttk.Frame(self.master)
        result_frame.pack(fill=tk.BOTH, expand=True)
        
        # Liste des composants
        self.result_list = ttk.Treeview(result_frame, columns=('Type', 'Fréquence'), show='headings')
        self.result_list.heading('Type', text='Type de Bruit')
        self.result_list.heading('Fréquence', text='Fréquence (Hz)')
        self.result_list.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # Graphiques
        fig = plt.Figure(figsize=(8, 4), dpi=100)
        self.wave_plot = fig.add_subplot(121)
        self.spectrum_plot = fig.add_subplot(122)
        self.canvas = FigureCanvasTkAgg(fig, master=result_frame)
        self.canvas.get_tk_widget().pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        

    def generate_sound(self):
        t = np.linspace(0, self.duration, int(self.sample_rate * self.duration))
        mixed = np.zeros_like(t)
        
        # Génération des bruits sélectionnés
        if self.noise_vars['Blanc'].get():
            mixed += 0.1 * np.random.normal(0, 1, len(t))
        
        if self.noise_vars['Rose'].get():
            mixed += 0.1 * self.generate_pink_noise(len(t))
        
        if self.noise_vars['Sinus 440Hz'].get():
            mixed += 0.3 * np.sin(2 * np.pi * 440 * t)
        
        if self.noise_vars['Carré 880Hz'].get():
            mixed += 0.2 * signal.square(2 * np.pi * 880 * t)
        
        if self.noise_vars['Triangle 1320Hz'].get():
            mixed += 0.2 * signal.sawtooth(2 * np.pi * 1320 * t, width=0.5)
        
        if self.noise_vars['Dent de scie 1760Hz'].get():
            mixed += 0.2 * signal.sawtooth(2 * np.pi * 1760 * t)
        
        # Normalisation
        mixed /= np.max(np.abs(mixed))
        
        # Conversion en 16 bits
        mixed_int16 = (mixed * 32767).astype(np.int16)
        
        # Sauvegarde du fichier WAV en 16 bits
        wavfile.write("mixed_sound.wav", self.sample_rate, mixed_int16)
      
    def generate_pink_noise(self, N):
        # Génération de bruit rose avec l'algorithme de Voss-McCartney
        num_stages = 12
        vals = np.random.randn(num_stages, N)
        vals[0] = 0
        for i in range(1, num_stages):
            vals[i] += vals[i-1]
        return np.sum(vals, axis=0) / np.sqrt(num_stages)
    
    def analyze_sound(self):
        # Réinitialisation de l'affichage
        for item in self.result_list.get_children():
            self.result_list.delete(item)
        
        # Analyse du fichier
        sr, data = wavfile.read("mixed_sound.wav")
        N = len(data)
        
        # FFT analysis
        yf = fft(data)
        xf = fftfreq(N, 1 / sr)
        magnitudes = np.abs(yf[:N//2])
        frequencies = xf[:N//2]
        
        # Détection des composants
        self.detect_components(frequencies, magnitudes)
        
        # Mise à jour des graphiques
        self.update_plots(data, sr, frequencies, magnitudes)
    
    def detect_components(self, frequencies, magnitudes):
        # Détection des pics
        peaks = signal.find_peaks(magnitudes, height=0.01, distance=10)[0]
        significant_peaks = frequencies[peaks[magnitudes[peaks] > 20]]
        
        # Classification des composants
        detected = []
        for freq in significant_peaks:
            if 435 <= freq <= 445:
                detected.append(('Onde Sinusoïdale', 440))
            elif 875 <= freq <= 885:
                detected.append(('Onde Carrée', 880))
            elif 1315 <= freq <= 1325:
                detected.append(('Onde Triangulaire', 1320))
            elif 1755 <= freq <= 1765:
                detected.append(('Onde Dent de Scie', 1760))
        
        # Détection du bruit
        flatness = np.exp(np.mean(np.log(magnitudes + 1e-10))) / np.mean(magnitudes)
        if flatness > 0.1:
            detected.append(('Bruit Blanc', ''))
        
        # Ajout à la liste
        for comp in detected:
            self.result_list.insert('', 'end', values=comp)
    
    def update_plots(self, data, sr, frequencies, magnitudes):
        # Application du style seaborn
        sns.set_palette("husl")
        
        # Waveform
        self.wave_plot.clear()
        time = np.linspace(0, len(data)/sr, len(data))
        sns.lineplot(x=time, y=data, ax=self.wave_plot, linewidth=0.5)
        self.wave_plot.set_title('Forme d\'onde', fontsize=10)
        self.wave_plot.set_xlabel('Temps (s)', fontsize=8)
        self.wave_plot.tick_params(labelsize=6)
        
        # Spectrum
        self.spectrum_plot.clear()
        sns.lineplot(x=frequencies, y=magnitudes, ax=self.spectrum_plot, linewidth=0.5)
        self.spectrum_plot.set_title('Spectre Fréquentiel', fontsize=10)
        self.spectrum_plot.set_xlabel('Fréquence (Hz)', fontsize=8)
        self.spectrum_plot.set_xlim(0, 2000)
        self.spectrum_plot.tick_params(labelsize=6)
        
        self.canvas.draw()

    def play_audio(self):
        try:
            sr, data = wavfile.read("mixed_sound.wav")
            sd.play(data, sr)
            sd.wait()
        except Exception as e:
            messagebox.showerror("Erreur", f"Impossible de lire l'audio: {str(e)}")

if __name__ == "__main__":
    root = tk.Tk()
    app = SoundAnalyzer(root)
    root.mainloop()