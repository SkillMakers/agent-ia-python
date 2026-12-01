"""La memoire de l'agent : l'historique des messages envoye au modele a chaque etape.

Le modele n'a aucune memoire propre : a chaque appel, on lui renvoie TOUTE la conversation.
Elle grossit a chaque etape, donc on la coupe, mais jamais entre un appel d'outil et son
resultat : le modele recevrait un resultat sans savoir d'ou il vient.
"""
from .modele import Reponse


class Memoire:
    """Le prompt systeme, puis les messages, au format de l'API (role, content)."""

    def __init__(self, systeme: str, max_messages: int = 30):
        self.systeme = systeme
        self.max_messages = max_messages
        self.messages: list[dict] = []

    def ajouter_utilisateur(self, texte: str) -> None:
        self.messages.append({"role": "user", "content": texte})

    def ajouter_assistant(self, reponse: Reponse) -> None:
        message = {"role": "assistant", "content": reponse.texte}
        if reponse.appels:
            message["tool_calls"] = [{"function": {"name": a.nom, "arguments": a.arguments}}
                                     for a in reponse.appels]
        self.messages.append(message)

    def ajouter_resultat(self, nom_outil: str, texte: str) -> None:
        self.messages.append({"role": "tool", "tool_name": nom_outil, "content": texte})

    def pour_le_modele(self) -> list[dict]:
        """Le systeme, puis les derniers messages, en commencant toujours
        par un message utilisateur."""
        garde = self.messages[-self.max_messages:]
        while garde and garde[0]["role"] != "user":
            garde = garde[1:]
        if not garde:
            # Un seul tour trop long : la question d'origine et la fin du tour.
            garde = [self.messages[0]] + self._fin_sans_resultat_orphelin()
        return [{"role": "system", "content": self.systeme}] + garde

    def _fin_sans_resultat_orphelin(self) -> list[dict]:
        fin = self.messages[-(self.max_messages - 1):]
        while fin and fin[0]["role"] == "tool":
            fin = fin[1:]
        return fin
