import wave
import numpy as np

# Paramètres audio
frequence_echantillonnage = 44100  # en Hz
duree = 5                         # durée en secondes
frequence1 = 440                  # première fréquence (ex: onde sinusoïdale)
frequence2 = 880                  # deuxième fréquence

# Création de l'axe temporel
temps = np.linspace(0, duree, int(frequence_echantillonnage * duree), endpoint=False)

# Génération de deux signaux sinusoïdaux
signal1 = np.sin(2 * np.pi * frequence1 * temps)
signal2 = np.sin(2 * np.pi * frequence2 * temps)

# Superposition des deux signaux
# Vous pouvez aussi choisir de les faire se succéder (concaténation) si c'est souhaité.
signal_combine = signal1 + signal2

# Normalisation pour éviter la saturation (amplitude > 1)
signal_combine /= np.max(np.abs(signal_combine))

# Conversion en entiers 16 bits
echantillons = (signal_combine * 32767).astype(np.int16)

# Sauvegarde dans un fichier WAV
with wave.open("input.wav") as fichier_wav:
    fichier_wav.setnchannels(1)        # Mono
    fichier_wav.setsampwidth(2)          # 16 bits (2 octets)
    fichier_wav.setframerate(frequence_echantillonnage)
    fichier_wav.writeframes(echantillons.tobytes())

print("Fichier input.wav creer !")
