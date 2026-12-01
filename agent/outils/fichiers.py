"""Les outils de fichiers, enfermes dans un seul dossier.

Le chemin vient du modele : on ne lui fait jamais confiance. `../.env` ou `C:/Windows/...`
doivent etre refuses, meme si la question de l'utilisateur semblait innocente.
"""
from pathlib import Path

from . import Outil

TAILLE_MAX = 20_000


def _dans_le_dossier(dossier: Path, nom: str) -> Path:
    chemin = (dossier / nom).resolve()
    # resolve() suit les « .. » et les liens : on compare le chemin REEL
    # au dossier autorise.
    if not chemin.is_relative_to(dossier.resolve()):
        raise PermissionError(
            f"accès refusé : « {nom} » est hors du dossier autorisé")
    return chemin


def outils(dossier: str) -> list[Outil]:
    """Les trois outils de fichiers, limites a `dossier`."""
    base = Path(dossier)

    def lister_fichiers() -> str:
        return "\n".join(sorted(p.name for p in base.iterdir() if p.is_file()))

    def lire_fichier(nom: str) -> str:
        chemin = _dans_le_dossier(base, nom)
        if not chemin.is_file():
            raise FileNotFoundError(f"le fichier « {nom} » n'existe pas")
        if chemin.stat().st_size > TAILLE_MAX:
            raise ValueError(f"fichier trop gros (plus de {TAILLE_MAX} octets)")
        return chemin.read_text(encoding="utf-8")

    def ecrire_rapport(nom: str, contenu: str) -> str:
        chemin = _dans_le_dossier(base, nom)
        chemin.write_text(contenu, encoding="utf-8")
        return f"rapport écrit : {nom} ({len(contenu)} caractères)"

    return [
        Outil("lister_fichiers", "Liste les fichiers disponibles.",
              {"type": "object", "properties": {}, "required": []}, lister_fichiers),
        Outil("lire_fichier", "Lit un fichier texte ou CSV et renvoie son contenu.",
              {"type": "object",
               "properties": {"nom": {"type": "string", "description": "nom du fichier, par exemple notes.csv"}},
               "required": ["nom"]}, lire_fichier),
        Outil("ecrire_rapport",
              "Écrit un rapport dans un fichier. Demande l'accord de l'utilisateur.",
              {"type": "object",
               "properties": {"nom": {"type": "string"}, "contenu": {"type": "string"}},
               "required": ["nom", "contenu"]}, ecrire_rapport, confirmation=True),
    ]
