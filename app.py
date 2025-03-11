from flask import Flask, render_template, request, send_file, jsonify
import os
import numpy as np
from wav_file import FichierWAV
from audio_effects import EffetsAudio

app = Flask(__name__)
UPLOAD_FOLDER = "uploads"
PROCESSED_FOLDER = "processed"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(PROCESSED_FOLDER, exist_ok=True)

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/upload", methods=["POST"])
def upload_file():
    if "file" not in request.files:
        return "Aucun fichier fourni", 400

    file = request.files["file"]
    if file.filename == "":
        return "Aucun fichier sélectionné", 400

    # Sauvegarde du fichier original temporairement
    file_path = os.path.join(UPLOAD_FOLDER, file.filename)
    file.save(file_path)

    # Traitement d'amplification (si nécessaire)
    wav = FichierWAV(file_path)
    wav.charger()
    factor = float(request.form.get("factor", 1.0))
    audio_fx = EffetsAudio(wav.echantillons)
    wav.echantillons = audio_fx.amplifier(factor)
    
    output_path = os.path.join(PROCESSED_FOLDER, "amplified_" + file.filename)
    wav.sauvegarder(output_path)

    # Renvoi du fichier traité (pour lecture) et du nom de fichier dans l'en-tête (par exemple)
    response = send_file(output_path, as_attachment=True, mimetype="audio/wav")
    response.headers["X-Filename"] = file.filename  # On renvoie aussi le nom du fichier uploadé
    return response

@app.route("/analyze", methods=["POST"])
def analyze_audio():
    """Analyse le fichier audio et retourne les catégories de bruit détectées."""
    if "file" not in request.files:
        return jsonify({"error": "Aucun fichier uploadé"}), 400
    
    file = request.files["file"]
    if file.filename == "":
        return jsonify({"error": "Nom de fichier vide"}), 400

    # Sauvegarde temporaire
    upload_path = os.path.join(UPLOAD_FOLDER, file.filename)
    file.save(upload_path)

    # Analyse des fréquences
    wav = FichierWAV(upload_path)
    try:
        wav.charger()
        resultats = wav.analyser_frequences()
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    
    # Conversion des numpy.float64 en float standard pour JSON
    resultats_serialisables = {}
    for categorie, freqs in resultats.items():
        resultats_serialisables[categorie] = [float(f) for f in freqs]
    
    os.remove(upload_path)  # Nettoyage
    return jsonify(resultats_serialisables)

@app.route("/filter", methods=["POST"])
def filter_audio():
    """Applique un filtre pour ne garder qu'une catégorie de fréquences."""
    if "file" not in request.files:
        return jsonify({"error": "Aucun fichier uploadé"}), 400
    
    categorie = request.form.get("categorie")
    if not categorie:
        return jsonify({"error": "Catégorie non spécifiée"}), 400

    file = request.files["file"]
    if file.filename == "":
        return jsonify({"error": "Nom de fichier vide"}), 400

    # Sauvegarde temporaire
    upload_path = os.path.join(UPLOAD_FOLDER, file.filename)
    file.save(upload_path)

    # Application du filtre
    wav = FichierWAV(upload_path)
    try:
        wav.charger()
        wav.garder_categorie(categorie)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

    # Sauvegarde du résultat
    output_filename = f"filtre_{categorie}_{file.filename}"
    output_path = os.path.join(PROCESSED_FOLDER, output_filename)
    wav.sauvegarder(output_path)

    os.remove(upload_path)  # Nettoyage
    return send_file(output_path, as_attachment=True, mimetype="audio/wav")


if __name__ == "__main__":
    app.run(debug=True)
