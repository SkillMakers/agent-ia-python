"""La boucle de l'agent : tout le principe tient ici.

    tant que le modele demande un outil :
        executer l'outil, lui renvoyer le resultat
    quand il repond sans outil : c'est la reponse finale

Le reste (limites, verification des arguments, traces) sert a ce que cette boucle s'arrete,
reste bon marche, et ne fasse rien de dangereux.
"""
import json
import time
from dataclasses import dataclass
from typing import Callable

from .garde_fous import Limites, tronquer, verifier_arguments
from .memoire import Memoire
from .modele import AppelOutil, Modele
from .outils import Registre
from .traces import Journal


@dataclass
class Resultat:
    """Ce que rend une execution : la reponse, et pourquoi la boucle s'est arretee."""
    reponse: str
    arret: str          # "reponse", "vide", "etapes", "budget" ou "repetition"
    etapes: int
    jetons: int


def refuser(nom: str, arguments: dict) -> bool:
    """Confirmation par defaut : aucune action irreversible sans humain."""
    return False


class Agent:
    """Un modele, des outils, un prompt systeme et des limites."""

    def __init__(self, modele: Modele, registre: Registre, systeme: str,
                 limites: Limites | None = None, journal: Journal | None = None,
                 confirmer: Callable[[str, dict], bool] = refuser):
        self.modele = modele
        self.registre = registre
        self.systeme = systeme
        self.limites = limites or Limites()
        self.journal = journal or Journal()
        self.confirmer = confirmer

    def executer(self, question: str) -> Resultat:
        memoire = Memoire(self.systeme)
        memoire.ajouter_utilisateur(question)
        jetons, derniers = 0, []
        for etape in range(1, self.limites.max_etapes + 1):
            debut = time.perf_counter()
            reponse = self.modele.repondre(memoire.pour_le_modele(),
                                           self.registre.schemas())
            jetons += reponse.jetons
            self.journal.noter("modele", etape=etape, jetons=reponse.jetons,
                               duree_ms=round((time.perf_counter() - debut) * 1000),
                               appels=[a.nom for a in reponse.appels],
                               texte=reponse.texte)
            if not reponse.appels:
                # Une reponse coupee ou vide n'est pas une reponse.
                if reponse.coupee or not reponse.texte.strip():
                    return self._fin("Arrêt : le modèle n'a pas donné de "
                                     "réponse complète.", "vide", etape, jetons)
                return self._fin(reponse.texte, "reponse", etape, jetons)
            if jetons > self.limites.max_jetons:
                return self._fin("Arrêt : budget de jetons dépassé.",
                                 "budget", etape, jetons)
            memoire.ajouter_assistant(reponse)
            for appel in reponse.appels:
                memoire.ajouter_resultat(appel.nom, self._appeler(appel))
                derniers.append(json.dumps([appel.nom, appel.arguments],
                                           sort_keys=True))
            if len(derniers) >= self.limites.max_repetitions and \
                    len(set(derniers[-self.limites.max_repetitions:])) == 1:
                return self._fin("Arrêt : le modèle répète le même appel.",
                                 "repetition", etape, jetons)
        return self._fin("Arrêt : nombre maximum d'étapes atteint.", "etapes",
                         self.limites.max_etapes, jetons)

    def _appeler(self, appel: AppelOutil) -> str:
        """Execute un appel. Ne leve jamais : une erreur devient un texte
        que le modele lit, et il peut se corriger."""
        outil = self.registre.trouver(appel.nom)
        if outil is None:
            texte = (f"Erreur : l'outil « {appel.nom} » n'existe pas. "
                     f"Outils disponibles : {', '.join(self.registre.noms())}.")
        elif erreurs := verifier_arguments(outil.parametres, appel.arguments):
            texte = "Erreur : " + " ; ".join(erreurs) + "."
        elif outil.confirmation and not self._accord(appel):
            texte = "Refusé : l'utilisateur n'a pas autorisé cette action."
        else:
            try:
                resultat = outil.fonction(**appel.arguments)
                texte = tronquer(str(resultat), self.limites.max_resultat)
            # l'outil echoue : le modele doit le savoir, le programme ne plante pas
            except Exception as e:
                texte = f"Erreur : {e}"
        self.journal.noter("outil", nom=appel.nom, arguments=appel.arguments,
                           resultat=texte)
        return texte

    def _accord(self, appel: AppelOutil) -> bool:
        """Demande l'accord de l'humain. Une erreur pendant la demande vaut un refus."""
        try:
            return bool(self.confirmer(appel.nom, appel.arguments))
        except Exception:
            return False

    def _fin(self, reponse: str, arret: str, etapes: int, jetons: int) -> Resultat:
        self.journal.noter("fin", arret=arret, etapes=etapes, jetons=jetons)
        return Resultat(reponse, arret, etapes, jetons)
