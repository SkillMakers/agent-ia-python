"""La boucle de l'agent, testee avec un faux modele (aucun reseau, aucun cout)."""
import tempfile
import unittest
from pathlib import Path

from agent import Agent, Limites, Reponse, registre_par_defaut
from tests.faux_modele import FauxModele, outil, texte

DONNEES = str(Path(__file__).parent.parent / "donnees")


def agent_avec(modele, dossier=DONNEES, **kw):
    return Agent(modele, registre_par_defaut(dossier), "système de test", **kw)


class TestBoucle(unittest.TestCase):

    def test_reponse_directe(self):
        """Sans appel d'outil, la premiere reponse est la reponse finale."""
        # GIVEN
        modele = FauxModele([texte("Bonjour.")])
        # WHEN
        resultat = agent_avec(modele).executer("Salut")
        # THEN
        self.assertEqual(("Bonjour.", "reponse", 1), (resultat.reponse, resultat.arret, resultat.etapes))

    def test_enchaine_les_outils_et_renvoie_les_resultats(self):
        """Lister, lire, calculer : chaque resultat revient au modele."""
        # GIVEN
        modele = FauxModele([
            outil("lister_fichiers"),
            outil("lire_fichier", nom="notes.csv"),
            outil("calculer", expression="(14+17+12+9+16+11+18+13)/8"),
            texte("Inès, 18, soit 4,25 points au-dessus de 13,75."),
        ])
        # WHEN
        resultat = agent_avec(modele).executer("Meilleure en maths ?")
        # THEN
        self.assertEqual(("reponse", 4, 400),
                         (resultat.arret, resultat.etapes, resultat.jetons))
        derniers = modele.recus[-1]
        self.assertEqual("13.75", derniers[-1]["content"])
        self.assertIn("Inès,18,16,17", derniers[-3]["content"])

    def test_le_prompt_systeme_est_toujours_en_tete(self):
        """Le modele n'a pas de memoire : on lui renvoie le systeme a chaque etape."""
        # GIVEN
        modele = FauxModele([outil("lister_fichiers"), texte("fini")])
        # WHEN
        agent_avec(modele).executer("?")
        # THEN
        self.assertTrue(all(m[0] == {"role": "system", "content": "système de test"} for m in modele.recus))

    def test_reponse_coupee_n_est_pas_une_reponse(self):
        """Un modele coupe par la limite de longueur ne rend pas de reponse finale."""
        # GIVEN
        modele = FauxModele([Reponse("La moyenne de la classe est de", [], 1500, coupee=True)])
        # WHEN
        resultat = agent_avec(modele).executer("?")
        # THEN
        self.assertEqual(("vide", "Arrêt : le modèle n'a pas donné de réponse complète."),
                         (resultat.arret, resultat.reponse))

    def test_limite_d_etapes(self):
        """Un modele qui ne conclut jamais est arrete par la limite, pas par le prompt."""
        # GIVEN : des appels tous differents, donc pas une repetition
        modele = FauxModele([outil("calculer", expression=f"{i}+1") for i in range(20)])
        # WHEN
        resultat = agent_avec(modele, limites=Limites(max_etapes=5)).executer("?")
        # THEN
        self.assertEqual(("etapes", 5), (resultat.arret, resultat.etapes))

    def test_repetition_detectee(self):
        """Le meme appel trois fois de suite : l'agent tourne en rond, on arrete."""
        # GIVEN
        modele = FauxModele([outil("lire_fichier", nom="notes.csv")], repeter_la_derniere=True)
        # WHEN
        resultat = agent_avec(modele).executer("?")
        # THEN
        self.assertEqual(("repetition", 3), (resultat.arret, resultat.etapes))

    def test_budget_de_jetons(self):
        """Chaque etape renvoie toute la conversation : le cout grimpe, le budget coupe."""
        # GIVEN
        modele = FauxModele([outil("calculer", jetons=4000, expression=f"{i}*2") for i in range(20)])
        # WHEN
        resultat = agent_avec(modele, limites=Limites(max_jetons=10_000)).executer("?")
        # THEN
        self.assertEqual(("budget", 3, 12_000), (resultat.arret, resultat.etapes, resultat.jetons))

    def test_outil_inconnu_renvoye_au_modele(self):
        """Un outil invente ne fait pas planter : le modele lit l'erreur et se corrige."""
        # GIVEN
        modele = FauxModele([outil("moyenne", colonne="maths"),
                             outil("calculer", expression="110/8"), texte("13,75")])
        # WHEN
        resultat = agent_avec(modele).executer("?")
        # THEN
        erreur = modele.recus[1][-1]["content"]
        self.assertIn("« moyenne » n'existe pas", erreur)
        self.assertIn("calculer", erreur)
        self.assertEqual("reponse", resultat.arret)

    def test_arguments_invalides(self):
        """Arguments manquants ou du mauvais type : refuses avant d'executer l'outil."""
        # GIVEN
        modele = FauxModele([outil("lire_fichier", fichier="notes.csv"), texte("ok")])
        # WHEN
        agent_avec(modele).executer("?")
        # THEN
        self.assertEqual("Erreur : argument manquant : nom ; argument inconnu : fichier.",
                         modele.recus[1][-1]["content"])

    def test_erreur_d_un_outil(self):
        """Une exception dans l'outil devient un message, pas un plantage."""
        # GIVEN
        modele = FauxModele([outil("calculer", expression="1/0"), texte("ok")])
        # WHEN
        agent_avec(modele).executer("?")
        # THEN
        self.assertEqual("Erreur : division by zero", modele.recus[1][-1]["content"])

    def test_action_irreversible_refusee_par_defaut(self):
        """Sans accord humain, ecrire_rapport n'ecrit rien."""
        with tempfile.TemporaryDirectory() as dossier:
            # GIVEN
            modele = FauxModele([outil("ecrire_rapport", nom="r.txt", contenu="x"), texte("ok")])
            # WHEN
            agent_avec(modele, dossier).executer("?")
            # THEN
            self.assertIn("Refusé", modele.recus[1][-1]["content"])
            self.assertFalse((Path(dossier) / "r.txt").exists())

    def test_action_irreversible_acceptee(self):
        """Avec l'accord de l'humain, l'outil s'execute."""
        with tempfile.TemporaryDirectory() as dossier:
            # GIVEN
            modele = FauxModele([outil("ecrire_rapport", nom="r.txt", contenu="bilan"), texte("ok")])
            # WHEN
            agent_avec(modele, dossier, confirmer=lambda nom, args: True).executer("?")
            # THEN
            self.assertEqual("bilan", (Path(dossier) / "r.txt").read_text(encoding="utf-8"))

    def test_resultat_trop_long_tronque(self):
        """Un resultat enorme est coupe avant d'aller dans la memoire du modele."""
        with tempfile.TemporaryDirectory() as dossier:
            # GIVEN
            (Path(dossier) / "gros.txt").write_text("a" * 5000, encoding="utf-8")
            modele = FauxModele([outil("lire_fichier", nom="gros.txt"), texte("ok")])
            # WHEN
            agent_avec(modele, dossier).executer("?")
            # THEN
            contenu = modele.recus[1][-1]["content"]
            self.assertTrue(contenu.endswith("[… tronqué : 1000 caractères de plus]"))


if __name__ == "__main__":
    unittest.main()
