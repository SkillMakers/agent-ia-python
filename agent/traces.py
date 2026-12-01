"""Le journal de l'agent : une ligne JSON par evenement (format JSONL).

Quand un agent donne une mauvaise reponse, la question n'est pas « qu'a-t-il dit ? » mais
« quel chemin a-t-il pris ? ». Sans trace, on ne peut ni deboguer, ni mesurer le cout.
"""
import json
import time


class Journal:
    """Ecrit les evenements dans un fichier .jsonl et, si demande, un resume a l'ecran."""

    def __init__(self, chemin: str | None = None, ecran: bool = False):
        self.chemin = chemin
        self.ecran = ecran
        self.evenements: list[dict] = []
        if chemin:
            open(chemin, "w", encoding="utf-8").close()

    def noter(self, type_: str, **details) -> None:
        evenement = {"t": round(time.time(), 3), "type": type_, **details}
        self.evenements.append(evenement)
        if self.chemin:
            with open(self.chemin, "a", encoding="utf-8") as f:
                f.write(json.dumps(evenement, ensure_ascii=False) + "\n")
        if self.ecran:
            print(_resume(evenement))


def _resume(e: dict) -> str:
    if e["type"] == "modele":
        quoi = ", ".join(e["appels"]) if e["appels"] else "réponse finale"
        return f"[étape {e['etape']}] modèle -> {quoi} ({e['jetons']} jetons, {e['duree_ms']} ms)"
    if e["type"] == "outil":
        return f"           {e['nom']}({e['arguments']}) -> {e['resultat'][:70]!r}"
    return f"[{e['type']}] " + ", ".join(f"{k}={v}" for k, v in e.items() if k not in ("t", "type"))
