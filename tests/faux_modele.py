"""Un faux modele pour tester l'agent sans reseau, sans cout, et toujours de la meme facon.

Un vrai modele ne repond jamais deux fois exactement pareil : impossible d'ecrire un test
stable dessus. On teste donc la boucle avec un scenario ecrit d'avance, et on garde le vrai
modele pour quelques essais de bout en bout.
"""
from agent import AppelOutil, Reponse


class FauxModele:
    """Rejoue une liste de reponses, et garde les messages recus
    pour les verifier ensuite."""

    def __init__(self, reponses: list[Reponse],
                 repeter_la_derniere: bool = False):
        self.reponses = list(reponses)
        self.repeter = repeter_la_derniere
        self.recus: list[list[dict]] = []

    def repondre(self, messages: list[dict], outils: list[dict]) -> Reponse:
        self.recus.append(messages)
        if len(self.reponses) == 1 and self.repeter:
            return self.reponses[0]
        return self.reponses.pop(0)


def outil(nom_outil: str, jetons: int = 100, **arguments) -> Reponse:
    """Raccourci : une reponse qui demande un seul outil."""
    return Reponse("", [AppelOutil(nom_outil, arguments)], jetons)


def texte(contenu: str, jetons: int = 100) -> Reponse:
    """Raccourci : une reponse finale, sans outil."""
    return Reponse(contenu, [], jetons)
