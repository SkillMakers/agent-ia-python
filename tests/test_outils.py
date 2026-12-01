"""Les outils, testes seuls : ils doivent etre surs meme si le modele (ou un pirate) les appelle mal."""
import unittest
from pathlib import Path

from agent import registre_par_defaut
from agent.outils.calcul import calculer

DONNEES = str(Path(__file__).parent.parent / "donnees")


class TestCalcul(unittest.TestCase):

    def test_moyenne(self):
        """La moyenne de la classe en maths."""
        # WHEN / THEN
        self.assertEqual("13.75", calculer("(14+17+12+9+16+11+18+13)/8"))

    def test_refuse_le_code(self):
        """Pas d'eval : une expression qui appelle du code est refusee."""
        # WHEN / THEN
        with self.assertRaises(ValueError):
            calculer("__import__('os').system('dir')")

    def test_refuse_la_puissance(self):
        """9**9**9 bloquerait la machine : la puissance n'est pas permise."""
        # WHEN / THEN
        with self.assertRaises(ValueError):
            calculer("9**9**9")


class TestFichiers(unittest.TestCase):

    def setUp(self):
        self.registre = registre_par_defaut(DONNEES)

    def appeler(self, outil, **arguments):
        return self.registre.trouver(outil).fonction(**arguments)

    def test_lister(self):
        """Seuls les fichiers du dossier autorise sont visibles."""
        # WHEN / THEN
        self.assertEqual("notes.csv", self.appeler("lister_fichiers"))

    def test_lire(self):
        """Le CSV est rendu tel quel."""
        # WHEN
        contenu = self.appeler("lire_fichier", nom="notes.csv")
        # THEN
        self.assertTrue(contenu.startswith("eleve,maths,physique,informatique"))

    def test_sortir_du_dossier_est_refuse(self):
        """« ../ » ne permet pas de lire le code ni un .env."""
        # WHEN / THEN
        for nom in ("../main.py", "../../.env", "C:/Windows/win.ini"):
            with self.subTest(nom=nom), self.assertRaises(PermissionError):
                self.appeler("lire_fichier", nom=nom)


class TestStatistiques(unittest.TestCase):

    def test_maths(self):
        """Moyenne, maximum et minimum de la colonne maths, avec le nom des eleves."""
        # GIVEN
        statistiques = registre_par_defaut(DONNEES).trouver("statistiques").fonction
        # WHEN
        resultat = statistiques(nom="notes.csv", colonne="maths")
        # THEN
        self.assertEqual("colonne maths, 8 lignes : moyenne 13.75, maximum 18 (Inès), minimum 9 (David)", resultat)

    def test_colonne_absente(self):
        """Une colonne inventee par le modele : l'erreur liste les vraies colonnes."""
        # GIVEN
        statistiques = registre_par_defaut(DONNEES).trouver("statistiques").fonction
        # WHEN / THEN
        with self.assertRaisesRegex(ValueError, "colonnes : eleve, maths, physique, informatique"):
            statistiques(nom="notes.csv", colonne="anglais")

    def test_hors_du_dossier(self):
        """Le meme enfermement que lire_fichier."""
        # GIVEN
        statistiques = registre_par_defaut(DONNEES).trouver("statistiques").fonction
        # WHEN / THEN
        with self.assertRaises(PermissionError):
            statistiques(nom="../main.py", colonne="maths")


class TestSchemas(unittest.TestCase):

    def test_chaque_outil_a_un_schema_complet(self):
        """Le modele ne voit que le schema : nom, description et parametres obligatoires."""
        # GIVEN
        registre = registre_par_defaut(DONNEES)
        # WHEN
        schemas = registre.schemas()
        # THEN
        self.assertEqual(["lister_fichiers", "lire_fichier", "statistiques", "ecrire_rapport", "calculer"],
                         [s["function"]["name"] for s in schemas])
        for s in schemas:
            self.assertTrue(s["function"]["description"])
            self.assertEqual("object", s["function"]["parameters"]["type"])


if __name__ == "__main__":
    unittest.main()
