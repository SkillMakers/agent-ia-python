"""Les cas limites trouves en revue de code : arguments mal formes, accord qui echoue, ex aequo, fichier .env."""
import os
import tempfile
import unittest
from pathlib import Path

from agent import Agent, registre_par_defaut
from agent.config import charger_env
from agent.modele import lire_reponse
from tests.faux_modele import FauxModele, outil, texte

DONNEES = str(Path(__file__).parent.parent / "donnees")


class TestCasLimites(unittest.TestCase):

    def test_arguments_json_mal_formes(self):
        """Des arguments en texte JSON casse ne font pas planter : ils sont refuses, et le modele le lit."""
        # GIVEN
        donnees = {"message": {"content": "", "tool_calls": [
            {"function": {"name": "lire_fichier", "arguments": '{"nom": "notes.csv"'}}]}}
        # WHEN
        reponse = lire_reponse(donnees)
        modele = FauxModele([reponse, texte("ok")])
        Agent(modele, registre_par_defaut(DONNEES), "s").executer("?")
        # THEN
        self.assertEqual("Erreur : les arguments doivent être un objet JSON.", modele.recus[1][-1]["content"])

    def test_accord_qui_echoue_vaut_refus(self):
        """Si la demande d'accord leve une exception (pas de clavier), l'action est refusee, sans plantage."""
        def sans_clavier(nom, arguments):
            raise EOFError

        with tempfile.TemporaryDirectory() as dossier:
            # GIVEN
            modele = FauxModele([outil("ecrire_rapport", nom="r.txt", contenu="x"), texte("ok")])
            # WHEN
            Agent(modele, registre_par_defaut(dossier), "s", confirmer=sans_clavier).executer("?")
            # THEN
            self.assertIn("Refusé", modele.recus[1][-1]["content"])
            self.assertFalse((Path(dossier) / "r.txt").exists())

    def test_statistiques_ex_aequo(self):
        """Deux eleves a 18 : les deux sont cites."""
        with tempfile.TemporaryDirectory() as dossier:
            # GIVEN
            (Path(dossier) / "n.csv").write_text("eleve,maths\nBilal,18\nInès,18\nJules,9\n", encoding="utf-8")
            statistiques = registre_par_defaut(dossier).trouver("statistiques").fonction
            # WHEN
            resultat = statistiques(nom="n.csv", colonne="maths")
            # THEN
            self.assertEqual("colonne maths, 3 lignes : moyenne 15.0, maximum 18 (Bilal, Inès), minimum 9 (Jules)",
                             resultat)

    def test_fichier_env(self):
        """Le fichier .env est lu, mais une variable du terminal garde la priorite."""
        with tempfile.TemporaryDirectory() as dossier:
            # GIVEN
            env = Path(dossier) / ".env"
            env.write_text("# commentaire\nAGENT_TEST_A=fichier\nAGENT_TEST_B=fichier\n", encoding="utf-8")
            os.environ["AGENT_TEST_B"] = "terminal"
            try:
                # WHEN
                charger_env(env)
                # THEN
                self.assertEqual(("fichier", "terminal"), (os.environ["AGENT_TEST_A"], os.environ["AGENT_TEST_B"]))
            finally:
                os.environ.pop("AGENT_TEST_A", None)
                os.environ.pop("AGENT_TEST_B", None)


if __name__ == "__main__":
    unittest.main()
