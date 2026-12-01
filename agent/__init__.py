"""Un agent IA ecrit a la main, sans framework : boucle, outils, memoire, garde-fous, traces."""
from pathlib import Path

from .boucle import Agent, Resultat
from .garde_fous import Limites
from .modele import AppelOutil, OllamaModele, Reponse
from .outils import Outil, Registre, registre_par_defaut
from .traces import Journal

PROMPT_SYSTEME = (Path(__file__).parent / "prompts" / "systeme.md").read_text(encoding="utf-8")
