"""Les garde-fous : ce qui empeche un agent de tourner en rond, de couter cher ou de deraper.

Un modele ne s'arrete pas tout seul de facon garantie. C'est le code qui fixe les limites,
pas le prompt.
"""
from dataclasses import dataclass


@dataclass
class Limites:
    """Les bornes d'une execution."""
    max_etapes: int = 8          # appels au modele
    max_jetons: int = 30_000     # budget total, entree + sortie
    max_repetitions: int = 3     # le meme appel d'outil, d'affilee
    max_resultat: int = 4_000    # caracteres d'un resultat d'outil


_TYPES = {"string": str, "integer": int, "number": (int, float), "boolean": bool,
          "object": dict, "array": list}


def verifier_arguments(parametres: dict, arguments: dict) -> list[str]:
    """Compare les arguments proposes par le modele au schema de l'outil. Renvoie les erreurs."""
    if not isinstance(arguments, dict):
        return ["les arguments doivent être un objet JSON"]
    proprietes = parametres.get("properties", {})
    erreurs = [f"argument manquant : {nom}" for nom in parametres.get("required", [])
               if nom not in arguments]
    for nom, valeur in arguments.items():
        if nom not in proprietes:
            erreurs.append(f"argument inconnu : {nom}")
            continue
        attendu = proprietes[nom].get("type")
        # bool est un int en Python : True passerait pour un nombre sans ce test.
        if attendu in _TYPES and (not isinstance(valeur, _TYPES[attendu])
                                  or (isinstance(valeur, bool) and attendu != "boolean")):
            erreurs.append(f"{nom} doit être de type {attendu}")
    return erreurs


def tronquer(texte: str, maxi: int) -> str:
    """Coupe un resultat trop long : il remplirait la memoire du modele
    (et la facture)."""
    if len(texte) <= maxi:
        return texte
    reste = len(texte) - maxi
    return texte[:maxi] + f"\n[… tronqué : {reste} caractères de plus]"
