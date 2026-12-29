"""Vocabulary of the relationship layer: every extra dimension, what it is for and how fast it moves.

The seven dimensions of ``vocab.RELATION`` stay where they are. The eight below exist because each
one has a causal role that none of the seven can play; candidates that failed that test became
derived readings (see ``bonds.reading``) and are listed in docs/v03/03_relationship_engine.md.
"""
from __future__ import annotations

BOND = ("attachment", "commitment", "novelty", "desire", "hope", "jealousy", "scar", "disclosure")
ATTACHMENT, COMMITMENT, NOVELTY, DESIRE, HOPE, JEALOUSY, SCAR, DISCLOSURE = range(8)
BOND_IX = {n: i for i, n in enumerate(BOND)}

# How fast each dimension moves on its own. Four time scales, never mixed in one number.
SPEED = {"desire": "rápida", "jealousy": "rápida", "novelty": "média", "hope": "média", "commitment": "média", "attachment": "lenta", "disclosure": "lenta", "scar": "histórica"}

# Readings computed from stored dimensions, bonds, money and history. Never saved, never edited directly.
READINGS = ("love", "satisfaction", "fear_of_loss", "emotional_dependency", "financial_dependency", "power_gap", "vulnerability", "shared_identity", "wish_to_reconcile", "forgiveness")

PT = {"attachment": "Apego", "commitment": "Compromisso", "novelty": "Novidade", "desire": "Desejo", "hope": "Esperança no vínculo", "jealousy": "Ciúme", "scar": "Cicatriz",
      "disclosure": "Intimidade revelada", "love": "Amor", "satisfaction": "Satisfação", "fear_of_loss": "Medo de perder", "emotional_dependency": "Dependência emocional",
      "financial_dependency": "Dependência financeira", "power_gap": "Diferença de poder", "vulnerability": "Vulnerabilidade", "shared_identity": "História em comum",
      "wish_to_reconcile": "Vontade de reatar", "forgiveness": "Perdão"}

# -- where two people stand ------------------------------------------------------------------------
# Climates of a couple. Names are descriptions of a phase, never verdicts about the people.
STABLE, WORN, SUSPICIOUS, DISTANT, CONFLICT, APART, THAWING, RECONCILED, UNEASY, ENDED = (
    "parceria", "desgaste", "suspeita", "distancia", "conflito", "separacao", "reaproximacao", "reconciliacao", "equilibrio_inquieto", "fim")
CLIMATES = (STABLE, WORN, SUSPICIOUS, DISTANT, CONFLICT, APART, THAWING, RECONCILED, UNEASY, ENDED)
CLIMATE_PT = {STABLE: "Parceria estável", WORN: "Desgaste", SUSPICIOUS: "Suspeita", DISTANT: "Distância", CONFLICT: "Conflito", APART: "Separação temporária",
              THAWING: "Reaproximação", RECONCILED: "Reconciliação", UNEASY: "Equilíbrio inquieto", ENDED: "Fim"}
TOGETHER = frozenset((STABLE, WORN, SUSPICIOUS, DISTANT, CONFLICT, THAWING, RECONCILED, UNEASY))

# What kind of tie it is. Independent from the climate and from what other people know about it.
MARRIAGE, DATING, AFFAIR, COURTSHIP, PAST, NONE = "casamento", "namoro", "caso", "aproximacao", "passado", ""
TIE_PT = {MARRIAGE: "Casamento", DATING: "Namoro", AFFAIR: "Caso", COURTSHIP: "Aproximação", PAST: "História passada", NONE: "Sem vínculo amoroso"}
COUPLE = frozenset((MARRIAGE, DATING, AFFAIR))
NAMELESS = "Sem nome"   # how a courtship past the first kiss is called when nobody says what it is

# Steps of intimacy. An action that needs step k is not even imagined before k has been reached.
RUNGS = ("conhecidos", "um reparou no outro", "conversa pessoal", "flerte", "encontro a dois", "beijo", "intimidade", "relação assumida")
KNOWN, NOTICED, PERSONAL, FLIRT, DATE, KISS, INTIMATE, OPEN = range(8)


def bound(t: dict) -> bool:
    """Two people whose days already affect each other, with or without a name for it."""
    return t["kind"] in COUPLE or t["kind"] == COURTSHIP and t["rung"] >= KISS


def phase(t: dict) -> str:
    """Readable name of where two people stand."""
    if t["kind"] == PAST:
        return TIE_PT[PAST]
    if t["kind"] == COURTSHIP and t["climate"] == STABLE:
        return NAMELESS if t["rung"] >= KISS else TIE_PT[COURTSHIP]
    return CLIMATE_PT[t["climate"]]


# -- knowing and believing ----------------------------------------------------------------------------
UNAWARE, SUSPECTS, BELIEVES, KNOWS = "desconhece", "suspeita", "acredita", "sabe"
WAYS = ("viveu", "testemunhou", "prova", "confissao", "contaram", "boato", "indicio", "deduziu")

# -- memories ---------------------------------------------------------------------------------------------
CATEGORIES = {
    "primeiro_amor": "Primeiro amor", "rejeicao": "Rejeição", "traicao": "Traição", "abandono": "Abandono", "humilhacao": "Humilhação", "apoio": "Apoio emocional",
    "reconciliacao": "Reconciliação", "generosidade": "Generosidade financeira", "exploracao": "Exploração financeira", "promessa_quebrada": "Promessa quebrada",
    "reconhecimento": "Reconhecimento público", "segredo_a_dois": "Relação secreta", "casamento": "Casamento", "separacao": "Separação", "decepcao_familiar": "Decepção familiar",
    "perda": "Perda", "descoberta": "Descoberta de um segredo", "aspiracao": "Aspiração não realizada", "sacrificio": "Sacrifício", "perdao": "Perdão",
}

# -- mechanisms with their own clocks ------------------------------------------------------------------------
COURT, CARE, LONGING, CHECK, CONFESS, DECIDE = "corte", "vinculo", "saudade", "ciume", "segredo", "decisao"
CLOCKS = (COURT, CARE, LONGING, CHECK, CONFESS, DECIDE)
CLOCK_PT = {COURT: "Procurar quem atrai", CARE: "Cuidar de quem já está", LONGING: "Voltar a quem ficou para trás", CHECK: "Tirar uma dúvida", CONFESS: "Contar o que esconde",
            DECIDE: "Resolver o que são"}

STATUS = ("original", "approved", "provisional", "rejected", "unresolved")
STATUS_PT = {"original": "Cânone original", "approved": "Expansão aprovada", "provisional": "Hipótese em teste", "rejected": "Rejeitado", "unresolved": "Em aberto"}


def pair(a: str, b: str) -> str:
    """Key of something shared by two people, in a fixed order."""
    return f"{a}|{b}" if a < b else f"{b}|{a}"


def way(a: str, b: str) -> str:
    """Key of what a feels about b. The other direction is another key."""
    return f"{a}>{b}"
