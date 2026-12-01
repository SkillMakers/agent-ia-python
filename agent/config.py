"""Lecture du fichier .env, sans bibliotheque a installer.

Une ligne CLE=valeur par variable ; les lignes vides et celles qui commencent par # sont ignorees.
Une variable deja definie dans le terminal garde la priorite sur le fichier.
"""
import os
from pathlib import Path


def charger_env(chemin: str | Path) -> None:
    """Copie les variables du fichier dans os.environ, sans ecraser celles du terminal."""
    fichier = Path(chemin)
    if not fichier.is_file():
        return
    for ligne in fichier.read_text(encoding="utf-8").splitlines():
        ligne = ligne.strip()
        if not ligne or ligne.startswith("#") or "=" not in ligne:
            continue
        cle, valeur = ligne.split("=", 1)
        os.environ.setdefault(cle.strip(), valeur.strip().strip('"').strip("'"))
