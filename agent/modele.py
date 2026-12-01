"""Le seul module qui parle au modele de langage.

Le reste de l'agent ne connait que l'interface `Modele` : changer de fournisseur (Ollama, une API
payante, un faux modele pour les tests) ne touche ni a la boucle, ni aux outils.
"""
import json
import urllib.request
from dataclasses import dataclass, field
from typing import Protocol


@dataclass
class AppelOutil:
    """Le modele demande d'executer l'outil `nom` avec ces arguments."""
    nom: str
    arguments: dict


@dataclass
class Reponse:
    """Une reponse du modele : du texte, des appels d'outils, ou les deux."""
    texte: str
    appels: list[AppelOutil] = field(default_factory=list)
    jetons: int = 0
    coupee: bool = False    # coupee par la limite de longueur avant la fin


class Modele(Protocol):
    """Tout ce que la boucle attend d'un modele : une methode."""

    def repondre(self, messages: list[dict], outils: list[dict]) -> Reponse: ...


class OllamaModele:
    """Un modele servi par Ollama en local (API /api/chat, sans bibliotheque a installer)."""

    def __init__(self, nom: str = "qwen3:4b-instruct", url: str = "http://localhost:11434",
                 temperature: float = 0.0, delai: int = 900, reflexion: bool | None = None,
                 max_sortie: int = 1500):
        self.nom = nom
        # Modeles « a reflexion » (qwen3…) : True / False active ou coupe la reflexion, None laisse le defaut.
        self.reflexion = reflexion
        # Plafond de jetons ecrits par reponse : sans lui, un modele qui divague ecrit jusqu'a epuiser le delai.
        self.max_sortie = max_sortie
        self.url = url.rstrip("/")
        self.temperature = temperature
        self.delai = delai

    def repondre(self, messages: list[dict], outils: list[dict]) -> Reponse:
        corps = {
            "model": self.nom,
            "messages": messages,
            "tools": outils,
            "stream": False,
            # Temperature 0 et graine fixe : la meme question donne
            # (presque toujours) le meme chemin.
            "options": {"temperature": self.temperature, "seed": 42,
                        "num_predict": self.max_sortie},
        }
        if self.reflexion is not None:
            corps["think"] = self.reflexion
        requete = urllib.request.Request(
            self.url + "/api/chat", data=json.dumps(corps).encode("utf-8"),
            headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(requete, timeout=self.delai) as r:
            return lire_reponse(json.load(r))


def lire_reponse(donnees: dict) -> Reponse:
    """Traduit la reponse JSON d'Ollama en Reponse. Ne leve pas sur des arguments mal formes."""
    message = donnees["message"]
    appels = []
    for appel in message.get("tool_calls") or []:
        arguments = appel["function"].get("arguments") or {}
        # Certains modeles renvoient les arguments en texte JSON plutot qu'en objet.
        if isinstance(arguments, str):
            try:
                arguments = json.loads(arguments)
            except json.JSONDecodeError:
                # On garde le texte brut : verifier_arguments le refusera, et le modele lira pourquoi.
                pass
        appels.append(AppelOutil(appel["function"]["name"], arguments))
    jetons = donnees.get("prompt_eval_count", 0) + donnees.get("eval_count", 0)
    return Reponse(message.get("content") or "", appels, jetons,
                   coupee=donnees.get("done_reason") == "length")
