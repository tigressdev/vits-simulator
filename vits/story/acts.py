"""What kind of thing somebody did. One table for every count, so a message is not a declaration.

Reading only. Used by the measures of V0.3.1; the simulation does not import it.
"""
from __future__ import annotations

CLASSES = ("friendly_contact", "romantic_initiative", "romantic_acceptance", "romantic_rejection", "boundary", "repair", "withdrawal", "ending", "financial_exchange", "patronage", "mentorship", "conflict", "disclosure")
PT = {"friendly_contact": "contato amigável", "romantic_initiative": "iniciativa romântica", "romantic_acceptance": "aceitação romântica", "romantic_rejection": "recusa romântica", "boundary": "limite",
      "repair": "reparo", "withdrawal": "afastamento", "ending": "término", "financial_exchange": "troca de dinheiro", "patronage": "patronagem", "mentorship": "mentoria", "conflict": "conflito", "disclosure": "confidência"}
ROMANTIC = frozenset(("flertar", "convidar_jantar", "sair_juntos", "declarar_se", "beijar", "noite_juntos", "combinar_exclusividade", "assumir_em_publico", "falar_do_que_somos"))
#: May open a romance or a friendship. Alone they prove neither, and they are counted as contact.
AMBIGUOUS = frozenset(("mensagem", "convidar_cafe", "puxar_assunto", "elogiar", "relembrar", "oferecer_presente"))
OF = {**{k: "romantic_initiative" for k in ROMANTIC}, **{k: "friendly_contact" for k in AMBIGUOUS},
      "pedir_espaco": "boundary", "terminar": "ending", "separar_se": "ending", "encerrar_uniao": "ending",
      "tentar_reconciliacao": "repair", "perdoar": "repair", "conversa_franca": "repair", "pedir_desculpas": "repair", "cuidar_do_outro": "friendly_contact",
      "dar_dinheiro": "financial_exchange", "pedir_emprestimo": "financial_exchange", "ensinar": "mentorship", "ajudar": "friendly_contact",
      "interrogar": "conflict", "discutir": "conflict", "confrontar": "conflict", "cobrar": "conflict",
      "confidenciar": "disclosure", "contar_a_verdade": "disclosure", "contar_boato": "disclosure", "perguntar_passado": "disclosure", "desabafar": "disclosure"}


def classify(act: str) -> str:
    return OF.get(act, "friendly_contact")


def entry(e: dict) -> list[tuple[str, str, str]]:
    """Classes of one log entry: (class, who did it, towards whom)."""
    k, who = e["kind"], e["who"]
    if k == "contato":
        c = classify(e["act"])
        out = [(c, who[0], who[1])]
        if c == "romantic_initiative":
            out.append(("romantic_acceptance", who[1], who[0]))
        return out
    if k == "recusa":
        c = classify(e["act"])
        if e.get("unanswered"):
            return [(c, who[0], who[1])]
        return [(c, who[0], who[1])] + ([("romantic_rejection", who[1], who[0])] if c == "romantic_initiative" else [("withdrawal", who[1], who[0])])
    if k == "limite":
        return [("boundary", who[0], who[1])]   # the log names first the one who asked, then the one who has to keep it
    if k == "apoio":
        return [("patronage", who[0], who[-1])]
    return []
