# Coder un agent IA en Python, sans framework

Code de la vidéo [Coder un agent IA en Python : architecture et projet complet](https://youtu.be/BBNs8PRl59g)
de la chaîne [IT Skills Maker](https://www.youtube.com/@ItSkillsMaker) (playlist
[Intelligence Artificielle pour Développeurs](https://www.youtube.com/playlist?list=PLe6-9MbhEih4OU2F2wcMWIF42vb2Pi4tg)).

Un agent écrit à la main, en bibliothèque standard : la boucle, les outils, la mémoire, les garde-fous, les traces,
et des tests qui n'appellent jamais le vrai modèle. Le modèle tourne en local avec [Ollama](https://ollama.com).

## Lancer

```
ollama pull qwen3:4b-instruct          # modèle Qwen3 4B Instruct, licence Apache 2.0
python main.py "Quel élève a la meilleure moyenne en maths, et de combien dépasse-t-il la moyenne de la classe ?"
python -m unittest -v
python demo.py
```

Python 3.11 ou plus, rien à installer avec pip. Testé avec Python 3.15.1 et 3.11.

## Structure

```
main.py                  point d'entrée : pose la question, affiche la réponse
demo.py                  toutes les sorties de la vidéo (vrai modèle, puis pannes simulées)
.env.example             configuration (modèle, adresse) ; jamais de clé dans le dépôt
agent/
  boucle.py              la boucle : modèle → outil → résultat → modèle… jusqu'à la réponse
  modele.py              le seul fichier qui parle au modèle (interface Modele + OllamaModele)
  memoire.py             l'historique renvoyé au modèle à chaque étape, coupé sans séparer appel et résultat
  garde_fous.py          étapes maximum, budget de jetons, répétitions, arguments vérifiés, résultats tronqués
  traces.py              une ligne JSON par événement (traces.jsonl)
  config.py              lecture du fichier .env, sans bibliothèque
  prompts/systeme.md     le prompt système, hors du code
  outils/
    __init__.py          Outil (nom, description, schéma, fonction) et le registre
    fichiers.py          lister, lire, écrire un rapport (avec accord humain), enfermés dans donnees/
    tableaux.py          statistiques d'une colonne CSV (moyenne, maximum, minimum, ex aequo compris)
    calcul.py            une calculatrice sûre, sans eval
donnees/notes.csv        les données de l'exemple
tests/
  faux_modele.py         un modèle qui rejoue un scénario : tests sans réseau ni coût
  test_boucle.py         la boucle, les erreurs renvoyées au modèle, les limites, l'accord humain
  test_outils.py         la calculatrice, le dossier autorisé, les schémas
  test_garde_fous.py     la vérification des arguments, la mémoire
  test_corrections.py    arguments JSON cassés, accord qui échoue, ex aequo, fichier .env
preuves/                 les sorties réelles montrées dans la vidéo
```

## Les bonnes pratiques de la vidéo

1. Pas d'agent quand les étapes sont connues d'avance : un enchaînement écrit dans le code est moins cher et prévisible.
2. Le modèle propose, le code décide : les limites sont dans le code, pas dans le prompt.
3. Un outil, c'est une description que le modèle lit : elle doit dire quand l'utiliser.
4. Les entrées du modèle sont suspectes : pas d'`eval`, chemins vérifiés, arguments comparés au schéma.
5. Une erreur d'outil ne fait pas planter l'agent : elle est renvoyée au modèle, qui peut se corriger.
6. Toute action qui modifie quelque chose demande l'accord d'un humain.
7. Des traces pour chaque étape, et des tests avec un faux modèle.

Licence MIT.
