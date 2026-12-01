"""Les garde-fous et la memoire, testes seuls."""
import unittest

from agent import AppelOutil, Reponse
from agent.garde_fous import tronquer, verifier_arguments
from agent.memoire import Memoire

SCHEMA = {"type": "object", "properties": {"nom": {"type": "string"}, "n": {"type": "integer"}},
          "required": ["nom"]}


class TestArguments(unittest.TestCase):

    def test_arguments_valides(self):
        """Des arguments conformes au schema ne donnent aucune erreur."""
        # WHEN / THEN
        self.assertEqual([], verifier_arguments(SCHEMA, {"nom": "notes.csv", "n": 2}))

    def test_type_faux(self):
        """Un booleen n'est pas un entier, meme si Python le croit."""
        # WHEN / THEN
        self.assertEqual(["n doit être de type integer"],
                         verifier_arguments(SCHEMA, {"nom": "a", "n": True}))

    def test_manquant_et_inconnu(self):
        """Argument obligatoire absent, argument invente."""
        # WHEN / THEN
        self.assertEqual(["argument manquant : nom", "argument inconnu : chemin"],
                         verifier_arguments(SCHEMA, {"chemin": "a"}))


class TestTronquer(unittest.TestCase):

    def test_court_inchange(self):
        """Un texte court passe tel quel."""
        # WHEN / THEN
        self.assertEqual("abc", tronquer("abc", 10))


class TestMemoire(unittest.TestCase):

    def test_ne_coupe_pas_entre_appel_et_resultat(self):
        """La memoire coupee commence toujours par une question, jamais par un resultat orphelin."""
        # GIVEN : trois tours question / appel / resultat / reponse
        memoire = Memoire("système", max_messages=6)
        for i in range(3):
            memoire.ajouter_utilisateur(f"question {i}")
            memoire.ajouter_assistant(Reponse("", [AppelOutil("calculer", {"expression": "1+1"})]))
            memoire.ajouter_resultat("calculer", "2")
            memoire.ajouter_assistant(Reponse("2"))
        # WHEN
        envoye = memoire.pour_le_modele()
        # THEN
        self.assertEqual(["system", "user", "assistant", "tool", "assistant"], [m["role"] for m in envoye])
        self.assertEqual("question 2", envoye[1]["content"])


if __name__ == "__main__":
    unittest.main()
