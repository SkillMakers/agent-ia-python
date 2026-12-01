"""Une calculatrice sure pour l'agent.

Un petit modele se trompe en calcul mental : on lui donne un outil. Et surtout pas `eval()` :
le texte vient du modele, donc potentiellement d'un document pirate (injection de prompt), et
`eval("__import__('os').system(...)")` executerait n'importe quoi. On analyse l'expression avec
`ast` et on n'accepte que des nombres et les quatre operations.
"""
import ast
import operator

from . import Outil

_OPERATIONS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
               ast.Div: operator.truediv, ast.USub: operator.neg, ast.UAdd: operator.pos}


def _evaluer(noeud: ast.AST) -> float:
    if isinstance(noeud, ast.Constant) and type(noeud.value) in (int, float):
        return noeud.value
    if isinstance(noeud, ast.BinOp) and type(noeud.op) in _OPERATIONS:
        operation = _OPERATIONS[type(noeud.op)]
        return operation(_evaluer(noeud.left), _evaluer(noeud.right))
    if isinstance(noeud, ast.UnaryOp) and type(noeud.op) in _OPERATIONS:
        return _OPERATIONS[type(noeud.op)](_evaluer(noeud.operand))
    raise ValueError("expression refusée : seuls les nombres, + - * / "
                     "et les parenthèses sont permis")


def calculer(expression: str) -> str:
    """Calcule une expression arithmetique, par exemple « (14 + 17) / 2 »."""
    if len(expression) > 200:
        raise ValueError("expression trop longue")
    resultat = _evaluer(ast.parse(expression, mode="eval").body)
    return str(round(resultat, 4))


OUTIL = Outil(
    nom="calculer",
    description="Calcule une expression arithmétique (nombres, + - * / et parenthèses). "
                "À utiliser pour TOUT calcul, même simple.",
    parametres={"type": "object",
                "properties": {"expression": {"type": "string",
                                              "description": "par exemple (14 + 17) / 2"}},
                "required": ["expression"]},
    fonction=calculer,
)
