"""Toutes les sorties montrees dans la video, executees pour de vrai : python demo.py > preuves/demo.txt

Partie 1 : le vrai modele (Ollama, qwen3:4b-instruct, temperature 0). Parties 2 a 4 : un faux modele,
pour montrer des pannes de facon reproductible (c'est dit a l'ecran).
"""
import os
import platform
import sys
from pathlib import Path

from agent import PROMPT_SYSTEME, Agent, AppelOutil, Journal, Limites, OllamaModele, registre_par_defaut
from agent.config import charger_env
from tests.faux_modele import FauxModele, outil, texte

ICI = Path(__file__).parent
DONNEES = str(ICI / "donnees")
QUESTION = "Quel élève a la meilleure moyenne en maths, et de combien dépasse-t-il la moyenne de la classe ?"


def titre(t: str) -> None:
    print(f"\n--- {t}")


def vrai_modele(statistiques: bool) -> None:
    nom = os.environ.get("AGENT_MODELE", "qwen3:4b-instruct")
    version = "avec l'outil statistiques" if statistiques else "sans l'outil statistiques (calculer seulement)"
    titre(f"1{'b' if statistiques else 'a'}. Le vrai modèle ({nom}, Ollama en local, température 0), {version}")
    print(f"question : {QUESTION}")
    fichier = "traces.jsonl" if statistiques else "traces-sans-statistiques.jsonl"
    journal = Journal(str(ICI / "preuves" / fichier), ecran=True)
    modele = OllamaModele(nom, os.environ.get("OLLAMA_URL", "http://localhost:11434"))
    agent = Agent(modele, registre_par_defaut(DONNEES, statistiques), PROMPT_SYSTEME, journal=journal)
    r = agent.executer(QUESTION)
    print(f"réponse : {r.reponse}")
    print(f"arrêt : {r.arret}, {r.etapes} étapes, {r.jetons} jetons")
    jetons = [e["jetons"] for e in journal.evenements if e["type"] == "modele"]
    print("jetons par étape :", " · ".join(map(str, jetons)))


def sans_garde_fou() -> None:
    titre("2. Un modèle qui répète le même appel (modèle simulé)")
    faux = lambda: FauxModele([outil("lire_fichier", nom="notes.csv")], repeter_la_derniere=True)
    sans = Agent(faux(), registre_par_defaut(DONNEES), PROMPT_SYSTEME,
                 limites=Limites(max_etapes=50, max_jetons=10**9, max_repetitions=10**9))
    r = sans.executer(QUESTION)
    print(f"sans garde-fou (limite de secours à 50) : {r.etapes} appels au modèle, aucune réponse")
    avec = Agent(faux(), registre_par_defaut(DONNEES), PROMPT_SYSTEME)
    r = avec.executer(QUESTION)
    print(f"avec garde-fous : arrêt « {r.arret} » après {r.etapes} étapes")
    print(f"message : {r.reponse}")


def erreurs_renvoyees() -> None:
    titre("3. Les erreurs sont renvoyées au modèle (modèle simulé)")
    agent = Agent(FauxModele([]), registre_par_defaut(DONNEES), PROMPT_SYSTEME)
    for appel in (AppelOutil("moyenne", {"colonne": "maths"}),
                  AppelOutil("lire_fichier", {"fichier": "notes.csv"}),
                  AppelOutil("lire_fichier", {"nom": "../main.py"}),
                  AppelOutil("calculer", {"expression": "__import__('os').system('dir')"}),
                  AppelOutil("ecrire_rapport", {"nom": "bilan.txt", "contenu": "..."})):
        print(f"{appel.nom}({appel.arguments})")
        print(f"   -> {agent._appeler(appel)}")


def memoire() -> None:
    titre("4. Ce que le modèle reçoit à chaque étape (modèle simulé)")
    faux = FauxModele([outil("lister_fichiers"), outil("lire_fichier", nom="notes.csv"),
                       outil("calculer", expression="(14+17+12+9+16+11+18+13)/8"), texte("fini")])
    Agent(faux, registre_par_defaut(DONNEES), PROMPT_SYSTEME).executer(QUESTION)
    for i, messages in enumerate(faux.recus, 1):
        taille = sum(len(str(m.get("content", ""))) for m in messages)
        print(f"étape {i} : {len(messages)} messages, {taille} caractères ({', '.join(m['role'] for m in messages)})")


if __name__ == "__main__":
    charger_env(ICI / ".env")
    print(f"Python {platform.python_version()}")
    if "--sans-modele" not in sys.argv:
        vrai_modele(statistiques=False)
        vrai_modele(statistiques=True)
    sans_garde_fou()
    erreurs_renvoyees()
    memoire()
