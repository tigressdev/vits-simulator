"""Shared vocabulary: every named dimension of the model and its Brazilian Portuguese label.

Dimensions are stored as lists in this order (fast), and exported as named objects (readable).
"""
from __future__ import annotations

NEEDS = ("hunger", "energy", "hygiene", "bladder", "social", "fun")
HUNGER, ENERGY, HYGIENE, BLADDER, SOCIAL, FUN = range(6)

# Nine stored traits. Overlapping candidates from the brief became derived facets, see psychology/traits.py
TRAITS = ("openness", "conscientiousness", "extraversion", "agreeableness", "emotionality",
          "honesty", "impulsivity", "risk_tolerance", "assertiveness")
FACETS = ("curiosity", "self_control", "empathy", "novelty_seeking", "adaptability")

DRIVES = ("security", "wealth", "recognition", "power", "autonomy", "affection", "belonging", "romance",
          "knowledge", "competence", "family", "justice", "tradition", "spirituality", "adventure",
          "comfort", "creativity")

EMOTIONS = ("satisfaction", "frustration", "loneliness", "stress", "confidence", "jealousy", "hope",
            "boredom", "rejection", "safety")

RELATION = ("affection", "trust", "attraction", "admiration", "respect", "resentment", "familiarity")
AFFECTION, TRUST, ATTRACTION, ADMIRATION, RESPECT, RESENTMENT, FAMILIARITY = range(7)

IMAGE = ("generosity", "diligence", "courage", "sociability", "honesty", "civic")

BODY = ("noise_sensitivity", "sleep_recovery", "appetite", "satiety", "metabolism", "activity", "stress_sensitivity")

POLITICS = ("property", "distribution", "regime", "culture", "openness", "engagement")
#: What -1 and +1 mean on each axis. The sign is a coordinate, not a value judgement.
AXIS_POLES = {"property": ("privada", "coletiva"), "distribution": ("mercado", "redistribuição"), "regime": ("monarquia", "república"), "culture": ("tradicional", "liberal")}

IMPULSES = ("contact", "novelty", "romance", "unburden", "confront")

FEARS = ("rejeicao", "exposicao", "ruina", "divida", "abandono", "conflito_familiar", "fracasso", "irrelevancia",
         "dependencia", "esquecimento", "perda_de_poder", "traicao", "injustica", "palco", "conflito", "pena")

IX = {name: i for group in (NEEDS, TRAITS, DRIVES, EMOTIONS, RELATION, IMAGE, BODY, POLITICS)
      for i, name in enumerate(group)}  # only used through the group-specific maps below
NEED_IX = {n: i for i, n in enumerate(NEEDS)}
TRAIT_IX = {n: i for i, n in enumerate(TRAITS)}
DRIVE_IX = {n: i for i, n in enumerate(DRIVES)}
EMO_IX = {n: i for i, n in enumerate(EMOTIONS)}
REL_IX = {n: i for i, n in enumerate(RELATION)}
IMAGE_IX = {n: i for i, n in enumerate(IMAGE)}
BODY_IX = {n: i for i, n in enumerate(BODY)}
del IX

MODES = ("lite", "deep")
AUTONOMY = ("directed", "hybrid", "autonomous")

PT = {
    # needs
    "hunger": "Fome", "energy": "Energia", "hygiene": "Higiene", "bladder": "Bexiga", "social": "Social", "fun": "Diversão",
    # traits and facets
    "openness": "Abertura", "conscientiousness": "Conscienciosidade", "extraversion": "Extroversão",
    "agreeableness": "Amabilidade", "emotionality": "Sensibilidade emocional", "honesty": "Honestidade",
    "impulsivity": "Impulsividade", "risk_tolerance": "Tolerância a risco", "assertiveness": "Assertividade",
    "curiosity": "Curiosidade", "self_control": "Autocontrole", "empathy": "Empatia",
    "novelty_seeking": "Busca de novidade", "adaptability": "Adaptabilidade",
    # drives
    "security": "Segurança", "wealth": "Riqueza", "recognition": "Reconhecimento", "power": "Poder",
    "autonomy": "Autonomia", "affection": "Afeto", "belonging": "Pertencimento", "romance": "Romance",
    "knowledge": "Conhecimento", "competence": "Competência", "family": "Família", "justice": "Justiça",
    "tradition": "Tradição", "spirituality": "Espiritualidade", "adventure": "Aventura", "comfort": "Conforto",
    "creativity": "Criatividade",
    # psychological states
    "satisfaction": "Satisfação", "frustration": "Frustração", "loneliness": "Solidão", "stress": "Estresse",
    "confidence": "Confiança em si", "jealousy": "Ciúme", "hope": "Esperança", "boredom": "Tédio",
    "rejection": "Rejeição percebida", "safety": "Segurança percebida",
    # relationship
    "trust": "Confiança", "attraction": "Atração", "admiration": "Admiração", "respect": "Respeito",
    "resentment": "Ressentimento", "familiarity": "Familiaridade",
    # self and public image
    "generosity": "Generosidade", "diligence": "Dedicação", "courage": "Coragem", "sociability": "Sociabilidade",
    "civic": "Vida pública",
    # body
    "noise_sensitivity": "Sono leve", "sleep_recovery": "Recuperação no sono", "appetite": "Apetite",
    "satiety": "Saciedade", "metabolism": "Gasto de energia", "activity": "Atividade de base",
    "stress_sensitivity": "Sensibilidade a estresse",
    # political attitudes
    "property": "Propriedade", "distribution": "Distribuição", "regime": "Regime", "culture": "Costumes",
    "engagement": "Engajamento",
    # impulses
    "contact": "Procurar alguém", "novelty": "Sair da rotina", "unburden": "Desabafar", "confront": "Tirar satisfação",
    # modes
    "lite": "Lite", "deep": "Deep", "directed": "Dirigido", "hybrid": "Híbrido", "autonomous": "Autônomo",
}


def pt(name: str) -> str:
    return PT.get(name, name)


def named(names, values, digits: int = 4) -> dict:
    return {n: round(v, digits) for n, v in zip(names, values)}


def clamp(x: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return lo if x < lo else hi if x > hi else x
