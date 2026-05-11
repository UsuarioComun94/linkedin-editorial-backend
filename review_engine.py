from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Tuple

from models import Score, ReviewFlags, ReviewResponse, PostStatus, VisibilityDiagnostics


NOISE_PHRASES = [
    "en el mundo digital actual",
    "hoy en día es fundamental",
    "la ia llegó para quedarse",
    "el marketing está cambiando",
    "si querés escalar tu negocio",
    "si quieres escalar tu negocio",
    "la clave del éxito es",
    "en un mercado cada vez más competitivo",
    "llevá tu marca al siguiente nivel",
    "lleva tu marca al siguiente nivel",
    "el secreto para vender más",
    "la fórmula definitiva",
    "no te quedes atrás",
]

FORBIDDEN_CLAIMS = [
    "garantizo resultados",
    "duplico tus ventas",
    "triplico tus ventas",
    "escalá sin riesgo",
    "escala sin riesgo",
    "funciona siempre",
    "método infalible",
    "metodo infalible",
    "formula infalible",
    "fórmula infalible",
    "resultados garantizados",
]

KEYWORD_GROUPS = {
    "media buying": ["media buying", "paid media", "pauta", "campañas", "campaña", "anuncio", "anuncios", "meta ads", "google ads"],
    "calidad de leads": ["lead", "leads", "calidad de lead", "calidad de leads", "lead calificado", "consultas", "formulario"],
    "performance marketing": ["performance", "roas", "cpa", "cpl", "ctr", "cvr", "cac", "ltv", "tasa de cierre", "conversión", "conversion"],
    "funnel de conversión": ["funnel", "embudo", "landing", "formulario", "conversión", "conversion", "ventas", "seguimiento", "tasa de cierre"],
    "IA aplicada a marketing": ["ia", "inteligencia artificial", "automatización", "automatizacion", "prompts", "auditar", "investigar", "hipótesis", "hipotesis"],
    "análisis de mercado": ["mercado", "rubro", "competidores", "objeciones", "cliente ideal", "intención de compra", "intencion de compra", "comportamiento"],
}

HASHTAG_MAP = {
    "media buying": "#MediaBuying",
    "performance marketing": "#PerformanceMarketing",
    "calidad de leads": "#GeneracionDeLeads",
    "funnel de conversión": "#Funnel",
    "IA aplicada a marketing": "#IA",
    "análisis de mercado": "#MarketingDigital",
}

STRATEGIC_DENSITY_GROUPS = {
    "metricas": ["ctr", "cpl", "cpa", "roas", "cac", "ltv", "cvr", "tasa de cierre", "conversión", "conversion"],
    "diagnostico": ["diagnóstico", "diagnostico", "revisaría", "revisaria", "miraría", "miraria", "compararía", "compararia", "qué revisar", "que revisar", "auditar", "antes de subir"],
    "funnel": ["funnel", "embudo", "landing", "formulario", "ventas", "seguimiento", "consultas", "promesa"],
    "negocio": ["negocio", "inversión", "inversion", "presupuesto", "oportunidad", "intención", "intencion", "cliente ideal", "compradores", "curiosos"],
    "decision": ["antes de", "no subiría", "no subiria", "decisión", "decision", "haría", "haria", "priorizaría", "priorizaria", "corregiría", "corregiria"],
    "riesgo": ["mala inversión", "mala inversion", "pérdida", "perdida", "gastar", "quema presupuesto", "escondiendo", "oculta", "riesgo"],
}


def _lower(text: str) -> str:
    return text.lower().strip()


def _sentences(text: str) -> List[str]:
    return [s.strip() for s in re.split(r"[.!?\n]+", text) if s.strip()]


def _words(text: str) -> List[str]:
    return re.findall(r"[a-záéíóúñü0-9]+", text.lower())


def _count_noise(text: str) -> int:
    low = _lower(text)
    return sum(1 for p in NOISE_PHRASES if p in low)


def _has_forbidden_claims(text: str) -> bool:
    low = _lower(text)
    return any(p in low for p in FORBIDDEN_CLAIMS)


def _has_cta(text: str) -> bool:
    low = _lower(text)
    question_mark = "?" in text or "¿" in text
    cta_terms = [
        "qué opinás", "qué opinas", "qué revisarías", "que revisarias", "te pasó", "te paso",
        "cuál mirarías", "cual mirarias", "comentá", "comenta", "qué métrica", "que metrica",
        "qué harías", "que harias", "cuál es tu", "cual es tu",
    ]
    return question_mark or any(t in low for t in cta_terms)


def _has_clear_hook(text: str) -> bool:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not lines:
        return False
    first = lines[0]
    if len(first) < 25 or len(first) > 190:
        return False
    bad_openings = ["en el mundo", "hoy en día", "hoy en dia", "la clave", "si querés", "si quieres"]
    return not any(first.lower().startswith(b) for b in bad_openings)


def _detect_depth_layer(text: str) -> Optional[str]:
    low = _lower(text)
    layers = [
        ("mecanismo", ["porque", "ocurre", "pasa cuando", "mecanismo", "atrae", "optimiza para", "genera curiosidad"]),
        ("diagnóstico", ["revisaría", "revisaria", "diagnóstico", "diagnostico", "qué revisar", "que revisar", "miraría", "miraria", "compararía"]),
        ("decisión", ["decisión", "decision", "haría", "haria", "no subiría", "no subiria", "priorizaría", "corregiría", "antes de subir"]),
        ("riesgo", ["riesgo", "perder", "pérdida", "perdida", "gastar", "quema presupuesto", "mala inversión", "mala inversion"]),
        ("contraste", ["no significa", "pero", "aunque", "parece", "oculta", "esconde", "no siempre"]),
        ("IA aplicada", ["ia", "inteligencia artificial", "automatizar", "prompts", "analizar reseñas", "auditar"]),
        ("rubro/mercado", ["rubro", "mercado", "inmobiliario", "ecommerce", "servicios", "b2b"]),
    ]
    for name, terms in layers:
        if any(term in low for term in terms):
            return name
    return None


def _detect_keyword_groups(text: str) -> List[Tuple[str, int]]:
    low = _lower(text)
    hits: List[Tuple[str, int]] = []
    for group, terms in KEYWORD_GROUPS.items():
        count = sum(1 for term in terms if term in low)
        if count > 0:
            hits.append((group, count))
    hits.sort(key=lambda x: x[1], reverse=True)
    return hits


def _detect_main_keyword(text: str) -> tuple[Optional[str], List[str]]:
    hits = _detect_keyword_groups(text)
    if not hits:
        return None, []
    return hits[0][0], [h[0] for h in hits[1:4]]


def _strategic_density(text: str) -> tuple[int, List[str]]:
    low = _lower(text)
    detected: List[str] = []
    for group, terms in STRATEGIC_DENSITY_GROUPS.items():
        if any(term in low for term in terms):
            detected.append(group)
    count = len(detected)
    if count <= 1:
        score = 5
    elif count == 2:
        score = 7
    elif count == 3:
        score = 8
    elif count == 4:
        score = 9
    else:
        score = 10
    return score, detected


def _suggest_hashtags(main_keyword: Optional[str], secondary: List[str]) -> List[str]:
    tags: List[str] = []
    for kw in [main_keyword or "", *secondary]:
        tag = HASHTAG_MAP.get(kw)
        if tag and tag not in tags:
            tags.append(tag)
    if "#MarketingDigital" not in tags:
        tags.append("#MarketingDigital")
    return tags[:5]


def _suggest_first_comment(main_keyword: Optional[str]) -> str:
    if main_keyword == "calidad de leads":
        return "El CTR ayuda a leer el anuncio. La calidad del lead ayuda a leer el negocio."
    if main_keyword == "funnel de conversión":
        return "Antes de escalar inversión, conviene revisar dónde se rompe el funnel."
    if main_keyword == "IA aplicada a marketing":
        return "La IA aporta más valor cuando ayuda a investigar y diagnosticar, no solo a redactar."
    if main_keyword == "performance marketing":
        return "Una métrica aislada rara vez alcanza para tomar una buena decisión de performance."
    return "Una métrica aislada rara vez alcanza para tomar una buena decisión comercial."


def _missing_suggested_keywords(detected_groups: List[Tuple[str, int]]) -> List[str]:
    detected = {group for group, _ in detected_groups}
    suggestions: List[str] = []
    if "performance marketing" not in detected:
        suggestions.extend(["CTR", "CPL", "CPA"])
    if "funnel de conversión" not in detected:
        suggestions.extend(["funnel", "landing", "tasa de cierre"])
    if "calidad de leads" not in detected:
        suggestions.extend(["calidad de leads", "lead calificado"])
    if "media buying" not in detected:
        suggestions.extend(["media buying", "Meta Ads"])
    return suggestions[:5]


def _build_visibility_diagnostics(
    word_count: int,
    main_keyword: Optional[str],
    has_cta: bool,
    depth_layer: Optional[str],
    keyword_group_count: int,
    strategic_density_score: int,
    missing_keywords: List[str],
    visibility_passed: bool,
) -> VisibilityDiagnostics:
    if visibility_passed:
        reason = "El post tiene keyword principal, CTA, capa de profundidad y densidad temática suficiente."
        recommendation = "Puede pasar a revisión manual. Revisar tono final antes de aprobar."
    elif not main_keyword:
        reason = "No se detecta una keyword principal clara."
        recommendation = "Agregar naturalmente una keyword central como calidad de leads, media buying, funnel, ROAS, CPA o IA aplicada."
    elif not has_cta:
        reason = "El post no cierra con una pregunta o llamada a conversación."
        recommendation = "Agregar un CTA específico que invite a debatir una decisión de campaña, funnel o métrica."
    elif not depth_layer:
        reason = "El post explica el tema, pero no muestra suficiente mecanismo, diagnóstico o decisión."
        recommendation = "Agregar una capa explícita: qué revisar, por qué ocurre, qué riesgo genera o qué decisión tomar."
    elif strategic_density_score < 8:
        reason = "El post tiene buena dirección, pero poca densidad estratégica."
        recommendation = "Agregar señales de negocio: métrica, funnel, diagnóstico, riesgo, decisión o tasa de cierre."
    elif keyword_group_count < 2:
        reason = "El post tiene keyword principal, pero falta contexto semántico para LinkedIn."
        recommendation = "Agregar keywords secundarias naturales como CPL, Meta Ads, funnel, calidad de leads o conversión."
    else:
        reason = "El post no alcanza el umbral de visibilidad por una combinación de señales débiles."
        recommendation = "Reforzar claridad temática, CTA, keywords secundarias y densidad estratégica."

    return VisibilityDiagnostics(
        word_count=word_count,
        minimum_recommended_words=80,
        main_keyword_detected=main_keyword is not None,
        cta_detected=has_cta,
        depth_layer_detected=depth_layer is not None,
        keyword_groups_detected=keyword_group_count,
        strategic_density_score=strategic_density_score,
        missing_suggested_keywords=missing_keywords,
        reason=reason,
        recommendation=recommendation,
    )


def review_post(content: str, topic: str | None = None, angle: str | None = None, audience: str | None = None) -> ReviewResponse:
    text = content.strip()
    word_count = len(_words(text))
    sentence_count = len(_sentences(text))
    noise_count = _count_noise(text)

    has_hook = _has_clear_hook(text)
    has_cta = _has_cta(text)
    forbidden = _has_forbidden_claims(text)
    depth_layer = _detect_depth_layer(text)
    keyword_hits = _detect_keyword_groups(text)
    main_kw, secondary = _detect_main_keyword(text)
    hashtags = _suggest_hashtags(main_kw, secondary)
    strategic_density_score, _ = _strategic_density(text)
    keyword_group_count = len(keyword_hits)
    missing_keywords = _missing_suggested_keywords(keyword_hits)

    issues: List[str] = []
    recommendations: List[str] = []

    if not has_hook:
        issues.append("El hook inicial no es suficientemente claro o específico.")
        recommendations.append("Abrir con una observación concreta, no con contexto genérico.")

    if word_count < 80:
        issues.append("El post es demasiado corto para mostrar criterio profesional.")
        recommendations.append("Agregar mecanismo, diagnóstico o decisión práctica.")
    elif word_count < 110 and strategic_density_score < 8:
        issues.append("El post es corto y todavía no compensa con densidad estratégica.")
        recommendations.append("Agregar una cadena de diagnóstico: anuncio, landing, formulario, calidad del lead y cierre.")

    if word_count > 700:
        issues.append("El post puede ser demasiado largo para una lectura rápida en LinkedIn.")
        recommendations.append("Recortar bloques repetidos y dejar una sola idea central.")

    if noise_count > 0:
        issues.append("Contiene frases genéricas o de baja autoridad.")
        recommendations.append("Reemplazar frases genéricas por observaciones específicas sobre negocio, funnel o métricas.")

    if forbidden:
        issues.append("Contiene claims riesgosos o promesas exageradas.")
        recommendations.append("Reformular como hipótesis, criterio o posibilidad, no como garantía.")

    if not depth_layer:
        issues.append("No se detecta capa de profundidad: mecanismo, diagnóstico, decisión, riesgo, contraste, rubro o IA.")
        recommendations.append("Agregar una capa explícita de análisis para evitar contenido obvio.")

    if not has_cta:
        issues.append("No se detecta CTA o pregunta final.")
        recommendations.append("Cerrar con una pregunta concreta que invite conversación.")

    if not main_kw:
        issues.append("No se detecta keyword principal clara.")
        recommendations.append("Incluir naturalmente una keyword como media buying, calidad de leads, funnel, ROAS, CPA o IA aplicada.")

    if strategic_density_score < 8:
        issues.append("La densidad estratégica es baja.")
        recommendations.append("Agregar más señales de negocio: métrica, diagnóstico, funnel, riesgo y decisión.")

    if keyword_group_count < 2:
        issues.append("Falta contexto semántico suficiente para LinkedIn.")
        recommendations.append(
            "Agregar keywords secundarias naturales. Sugerencias: "
            + (", ".join(missing_keywords) if missing_keywords else "CPL, funnel, conversión, Meta Ads.")
        )

    anti_noise_passed = noise_count == 0
    anti_obvious_passed = depth_layer is not None

    visibility_passed = bool(
        main_kw
        and has_cta
        and depth_layer
        and strategic_density_score >= 8
        and keyword_group_count >= 2
        and word_count >= 80
    )

    visibility_diagnostics = _build_visibility_diagnostics(
        word_count=word_count,
        main_keyword=main_kw,
        has_cta=has_cta,
        depth_layer=depth_layer,
        keyword_group_count=keyword_group_count,
        strategic_density_score=strategic_density_score,
        missing_keywords=missing_keywords,
        visibility_passed=visibility_passed,
    )

    clarity = 8 if has_hook and sentence_count >= 4 else 6
    authority = 8 if depth_layer else 6
    utility = 8 if has_cta and depth_layer else 6
    originality = 8 if depth_layer and noise_count == 0 else 6
    strategic_depth = 8 if depth_layer else 5
    visibility = 8 if visibility_passed else 6
    alignment = 8 if main_kw else 6

    if strategic_density_score >= 9:
        authority += 1
        utility += 1
        strategic_depth += 1
        visibility += 1

    if keyword_group_count >= 3:
        visibility += 1

    if word_count >= 150 and depth_layer:
        utility += 1

    if forbidden:
        authority -= 2
        utility -= 1
        alignment -= 2

    if noise_count:
        clarity -= 1
        originality -= 2

    if not depth_layer:
        authority = min(authority, 7)
        strategic_depth = min(strategic_depth, 6)
    if not has_cta:
        utility = min(utility, 7)
    if noise_count > 0:
        originality = min(originality, 6)
    if keyword_group_count < 2:
        visibility = min(visibility, 7)

    def clamp(n: int) -> int:
        return max(0, min(10, n))

    score = Score(
        clarity=clamp(clarity),
        authority=clamp(authority),
        practical_utility=clamp(utility),
        originality=clamp(originality),
        strategic_depth=clamp(strategic_depth),
        strategic_density=clamp(strategic_density_score),
        linkedin_visibility=clamp(visibility),
        personal_brand_alignment=clamp(alignment),
    )

    generic_risk = "alto" if noise_count > 0 or not depth_layer else ("medio" if strategic_density_score < 8 else "bajo")
    promise_risk = "alto" if forbidden else "bajo"
    reputational_risk = "alto" if forbidden else "bajo"

    flags = ReviewFlags(
        anti_noise_passed=anti_noise_passed,
        anti_obvious_passed=anti_obvious_passed,
        visibility_passed=visibility_passed,
        has_clear_hook=has_hook,
        has_cta=has_cta,
        has_depth_layer=depth_layer is not None,
        has_forbidden_claims=forbidden,
        generic_risk=generic_risk,
        exaggerated_promise_risk=promise_risk,
        reputational_risk=reputational_risk,
    )

    blocking = [
        score.clarity < 8,
        score.practical_utility < 8,
        score.strategic_depth < 8,
        score.strategic_density < 8,
        score.linkedin_visibility < 8,
        generic_risk == "alto",
        promise_risk == "alto",
        reputational_risk == "alto",
        not anti_noise_passed,
        not anti_obvious_passed,
        not visibility_passed,
    ]

    status = PostStatus.NEEDS_REVISION if any(blocking) else PostStatus.PENDING_MANUAL_REVIEW

    return ReviewResponse(
        status=status,
        score=score,
        flags=flags,
        visibility_diagnostics=visibility_diagnostics,
        depth_layer_detected=depth_layer,
        main_keyword=main_kw,
        secondary_keywords=secondary,
        suggested_hashtags=hashtags,
        suggested_first_comment=_suggest_first_comment(main_kw),
        issues=issues,
        recommendations=recommendations,
    )


def review_to_json(review: ReviewResponse) -> Dict[str, Any]:
    return review.model_dump()
