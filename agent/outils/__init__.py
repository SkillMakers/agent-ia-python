"""Le registre des outils : ce que l'agent a le droit de faire.

Un outil, c'est une fonction Python, plus une description et un schema JSON de ses parametres.
Le modele ne voit jamais le code : il ne lit que la description et le schema. Une description
floue donne un outil mal utilise.
"""
from dataclasses import dataclass
from typing import Callable


@dataclass
class Outil:
    """Une fonction que le modele peut demander d'executer.

    `confirmation=True` : action irreversible, l'agent demande l'accord
    d'un humain avant.
    """
    nom: str
    description: str
    parametres: dict
    fonction: Callable[..., str]
    confirmation: bool = False

    def schema(self) -> dict:
        """Le format attendu par l'API (le meme chez Ollama et chez la plupart des fournisseurs)."""
        return {"type": "function",
                "function": {"name": self.nom, "description": self.description,
                             "parameters": self.parametres}}


class Registre:
    """Les outils disponibles, ranges par nom."""

    def __init__(self, outils: list[Outil] = ()):
        self._outils: dict[str, Outil] = {}
        for outil in outils:
            self.ajouter(outil)

    def ajouter(self, outil: Outil) -> None:
        self._outils[outil.nom] = outil

    def trouver(self, nom: str) -> Outil | None:
        return self._outils.get(nom)

    def noms(self) -> list[str]:
        return list(self._outils)

    def schemas(self) -> list[dict]:
        return [o.schema() for o in self._outils.values()]


def registre_par_defaut(dossier: str, statistiques: bool = True) -> Registre:
    """Les outils de l'exemple : lister, lire, statistiques, calculer, ecrire un rapport.

    `statistiques=False` : la premiere version de la video, ou le modele doit calculer lui-meme.
    """
    from . import calcul, fichiers, tableaux
    outils = [*fichiers.outils(dossier), calcul.OUTIL]
    if statistiques:
        outils.insert(2, tableaux.outil(dossier))
    return Registre(outils)
