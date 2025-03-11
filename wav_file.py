# wav_file.py 

import wave
import numpy as np
import struct
from scipy.fft import fft, fftfreq
from scipy import signal

from bruit_reduction import ReductionBruit

class FichierWAV:
    def __init__(self, fichier):
        self.fichier = fichier
        self.echantillons = []
        self.taux_echantillonnage = 44100  # Valeur par défaut
        self.nb_canaux = 1
        self.profondeur_bits = 16
        
        
    def generer_son(self, frequencies, duree=5, frequence_echantillonnage=44100):
        """
        Génère un signal audio à partir d'une ou plusieurs fréquences et le sauvegarde dans un fichier WAV.
        Si 'frequencies' est un nombre (int/float), il sera transformé en liste.
        Pour créer un son comportant plusieurs bruits de fréquences différentes, il suffit de passer une liste.
        """
        # Convertir en liste si nécessaire
        if isinstance(frequencies, (int, float)):
            frequencies = [frequencies]

        # Création de l'axe temporel
        temps = np.linspace(0, duree, int(frequence_echantillonnage * duree), endpoint=False)
        signal_total = np.zeros_like(temps)
        
        # Superposer les signaux pour chaque fréquence
        for freq in frequencies:
            signal_total += np.sin(2 * np.pi * freq * temps)
        
        # Normalisation du signal pour éviter la saturation
        signal_total /= np.max(np.abs(signal_total))
        
        # Conversion en entiers 16 bits
        echantillons = (signal_total * 32767).astype(np.int16)
        
        # Sauvegarde dans le fichier WAV
        with wave.open(self.fichier, "w") as wav:
            wav.setnchannels(1)            # Mono
            wav.setsampwidth(2)              # 16 bits (2 octets)
            wav.setframerate(frequence_echantillonnage)
            wav.writeframes(echantillons.tobytes())
        
        print(f"Fichier {self.fichier} créé avec succès !")

    def charger(self):
        """Charge les échantillons audio du fichier WAV."""
        with wave.open(self.fichier, 'rb') as wav:
            self.nb_canaux = wav.getnchannels()
            self.taux_echantillonnage = wav.getframerate()
            self.profondeur_bits = wav.getsampwidth() * 8
            frames = wav.readframes(wav.getnframes())

            # Convertir les données binaires en entiers
            fmt = f"{len(frames) // (self.profondeur_bits // 8)}h"
            self.echantillons = list(struct.unpack(fmt, frames))

    def sauvegarder(self, fichier_sortie):
        """Sauvegarde les échantillons audio dans un fichier WAV."""
        with wave.open(fichier_sortie, 'wb') as wav:
            wav.setnchannels(self.nb_canaux)
            wav.setsampwidth(self.profondeur_bits // 8)
            wav.setframerate(self.taux_echantillonnage)

            # Convertir les entiers en données binaires
            frames = struct.pack(f"{len(self.echantillons)}h", *self.echantillons)
            wav.writeframes(frames)
            
            
    def analyser_frequences(self):
        """
        Analyse les fréquences via FFT et regroupe les pics détectés selon des plages définies.
        Plages utilisées :
          - Onde Sinusoïdale : 435 - 445 Hz
          - Onde Carrée    : 875 - 885 Hz
          - Onde Triangulaire : 1315 - 1325 Hz
          - Onde Dent de Scie : 1755 - 1765 Hz
          - Inconnu : pour les autres fréquences
        """
        if len(self.echantillons) == 0:
            raise ValueError("Aucun échantillon chargé. Veuillez d'abord charger un fichier WAV.")

        N = len(self.echantillons)
        yf = fft(self.echantillons)
        xf = fftfreq(N, 1 / self.taux_echantillonnage)

        # On ne garde que la moitié du spectre (le signal est symétrique)
        yf = np.abs(yf[:N // 2])
        xf = xf[:N // 2]

        # Détection des pics
        # peaks, _ = signal.find_peaks(yf, height=np.mean(yf))
        peaks, _ = signal.find_peaks(yf, height=0.2 * np.max(yf))

        # Regroupement par type
        detected = {
            'Onde Sinusoïdale': [],
            'Onde Carrée': [],
            'Onde Triangulaire': [],
            'Onde Dent de Scie': [],
            'Inconnu': []
        }

        for freq in xf[peaks]:
            if 435 <= freq <= 445:
                detected['Onde Sinusoïdale'].append(freq)
            elif 875 <= freq <= 885:
                detected['Onde Carrée'].append(freq)
            elif 1315 <= freq <= 1325:
                detected['Onde Triangulaire'].append(freq)
            elif 1755 <= freq <= 1765:
                detected['Onde Dent de Scie'].append(freq)
            else:
                detected['Inconnu'].append(freq)
        
        # Supprimer les catégories sans détection
        detected = {k: v for k, v in detected.items() if v}
        return detected
    
    def garder_categorie(self, categorie):
        """
        Garde uniquement les fréquences de la catégorie spécifiée et supprime les autres.
        Utilise ReductionBruit pour appliquer un filtre passe-bande.
        """
        detected = self.analyser_frequences()
        if not detected.get(categorie):
            raise ValueError(f"Aucune fréquence détectée pour {categorie}.")

        # Définition des plages de fréquences pour chaque catégorie
        plages = {
            'Onde Sinusoïdale': (435, 450),
            'Onde Carrée': (875, 885),
            'Onde Triangulaire': (1315, 1325),
            'Onde Dent de Scie': (1755, 1765)
        }

        if categorie not in plages:
            raise ValueError("Catégorie non prise en charge.")

        low, high = plages[categorie]

        # Application du filtre passe-bande
        reducteur = ReductionBruit(self.taux_echantillonnage)
        echantillons_filtres = reducteur.appliquer_bandpass(
            self.echantillons, low, high
        )
        self.echantillons = echantillons_filtres.tolist()
    
    


# Génération du signal

fichier = FichierWAV("mixed_sound.wav")
# fichier.generer_son([440, 880, 1320])

# Analyse initiale
fichier.charger()
print("Avant filtrage:", fichier.analyser_frequences())  # Toutes les fréquences

# Filtrage
fichier.garder_categorie('Onde Sinusoïdale')
print("Après filtrage:", fichier.analyser_frequences())  # Seulement ~440 Hz

# Sauvegarde
fichier.sauvegarder("filtre.wav")
