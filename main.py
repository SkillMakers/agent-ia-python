"""Point d'entree : pose une question a l'agent.

    python main.py "Quel élève a la meilleure moyenne en maths ?"

Configuration : fichier .env (copie de .env.example) ou variables du terminal : AGENT_MODELE, OLLAMA_URL.
"""
import os
import sys
from pathlib import Path

from agent import PROMPT_SYSTEME, Agent, Journal, OllamaModele, registre_par_defaut
from agent.config import charger_env

ICI = Path(__file__).parent


def demander(nom: str, arguments: dict) -> bool:
    """Un humain valide chaque action irreversible."""
    return input(f"L'agent veut exécuter {nom}({arguments}). Autoriser ? [o/N] ").strip().lower() == "o"


def main() -> None:
    charger_env(ICI / ".env")
    question = " ".join(sys.argv[1:]) or "Quel élève a la meilleure moyenne en maths, et de combien dépasse-t-il la moyenne de la classe ?"
    modele = OllamaModele(os.environ.get("AGENT_MODELE", "qwen3:4b-instruct"),
                          os.environ.get("OLLAMA_URL", "http://localhost:11434"))
    agent = Agent(modele, registre_par_defaut(str(ICI / "donnees")), PROMPT_SYSTEME,
                  journal=Journal(str(ICI / "traces.jsonl"), ecran=True), confirmer=demander)
    resultat = agent.executer(question)
    print(f"\n{resultat.reponse}\n({resultat.etapes} étapes, {resultat.jetons} jetons, arrêt : {resultat.arret})")


if __name__ == "__main__":
    main()
