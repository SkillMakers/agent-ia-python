"""Un outil de haut niveau : les statistiques d'une colonne d'un fichier CSV.

Un petit modele qui lit huit notes et calcule la moyenne de tete se trompe, meme quand le
prompt lui demande d'utiliser la calculatrice. Plutot que d'esperer qu'il obeisse, on lui donne
un outil qui fait le calcul en Python : le modele choisit, le code calcule.
"""
import csv
import io
from pathlib import Path

from . import Outil
from .fichiers import _dans_le_dossier


def outil(dossier: str) -> Outil:
    """L'outil statistiques, limite aux fichiers de `dossier`."""
    base = Path(dossier)

    def statistiques(nom: str, colonne: str) -> str:
        texte = _dans_le_dossier(base, nom).read_text(encoding="utf-8")
        lignes = list(csv.DictReader(io.StringIO(texte)))
        if not lignes or colonne not in lignes[0]:
            noms = ", ".join(lignes[0]) if lignes else "aucune"
            raise ValueError(f"colonne « {colonne} » absente ; colonnes : {noms}")
        premiere = next(iter(lignes[0]))  # la colonne des noms (ici : eleve)
        valeurs = [(float(l[colonne]), l[premiere]) for l in lignes]
        moyenne = sum(v for v, _ in valeurs) / len(valeurs)
        haut, bas = max(v for v, _ in valeurs), min(v for v, _ in valeurs)

        def qui(note: float) -> str:
            # Tous les ex aequo : sinon l'agent annonce un seul gagnant.
            return ", ".join(n for v, n in valeurs if v == note)

        return (f"colonne {colonne}, {len(valeurs)} lignes : "
                f"moyenne {round(moyenne, 4)}, "
                f"maximum {haut:g} ({qui(haut)}), minimum {bas:g} ({qui(bas)})")

    return Outil("statistiques",
                 "Calcule la moyenne, le maximum et le minimum d'une colonne de nombres d'un fichier CSV, "
                 "avec le nom de la ligne du maximum et du minimum.",
                 {"type": "object",
                  "properties": {"nom": {"type": "string", "description": "nom du fichier, par exemple notes.csv"},
                                 "colonne": {"type": "string", "description": "nom de la colonne, par exemple maths"}},
                  "required": ["nom", "colonne"]},
                 statistiques)
