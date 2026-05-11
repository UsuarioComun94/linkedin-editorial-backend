from dataclasses import dataclass
from typing import List
import re


@dataclass
class KnowledgeItem:
    id: str
    title: str
    category: str
    content: str
    keywords: List[str]


KNOWLEDGE_ITEMS: List[KnowledgeItem] = [
    KnowledgeItem(
        id="positioning_001",
        title="Posicionamiento del perfil",
        category="strategy",
        keywords=["posicionamiento", "media buyer", "analista", "performance", "marca personal"],
        content=(
            "El usuario debe posicionarse como analista de marketing y media buyer. "
            "Debe sonar como alguien que diagnostica campañas, entiende datos, funnels, comportamiento del consumidor "
            "y oportunidades comerciales. No debe sonar como gurú, agencia genérica, motivador ni creador automático."
        ),
    ),
    KnowledgeItem(
        id="style_001",
        title="Voz y tono",
        category="style",
        keywords=["tono", "voz", "estilo", "directo", "analítico", "profesional"],
        content=(
            "El tono debe ser directo, analítico, sobrio y práctico. Frases cortas, bloques escaneables, "
            "una idea central por post y ejemplos concretos. La claridad pesa más que la elegancia."
        ),
    ),
    KnowledgeItem(
        id="anti_noise_001",
        title="Filtro anti-ruido",
        category="quality",
        keywords=["anti ruido", "genérico", "frases", "humo", "gurú"],
        content=(
            "Eliminar frases como: 'En el mundo digital actual', 'Hoy en día es fundamental', "
            "'La IA llegó para quedarse', 'Si querés escalar tu negocio', 'La clave del éxito es', "
            "'Llevá tu marca al siguiente nivel'. Reemplazar por observaciones específicas sobre campañas, funnel, "
            "mercado, IA, métricas o negocio."
        ),
    ),
    KnowledgeItem(
        id="anti_obvious_001",
        title="Regla anti-obviedad",
        category="quality",
        keywords=["obvio", "básico", "profundidad", "diagnóstico", "mecanismo"],
        content=(
            "Un post no puede aprobarse si solo explica una idea básica que cualquier marketer diría. "
            "Debe incluir al menos una capa de profundidad: mecanismo, diagnóstico, decisión, riesgo, rubro, contraste "
            "o IA aplicada."
        ),
    ),
    KnowledgeItem(
        id="ctr_001",
        title="CTR mide atracción, no intención",
        category="campaign_analysis",
        keywords=["ctr", "leads", "calidad", "intención", "meta ads", "cpl"],
        content=(
            "El CTR mide atracción del anuncio, no intención real de compra. Un CTR alto puede venir de un hook amplio "
            "que genera curiosidad, pero atrae leads poco calificados. Antes de escalar, revisar ángulo del anuncio, "
            "promesa, segmentación, landing, fricción del formulario, calidad de consultas y tasa de cierre."
        ),
    ),
    KnowledgeItem(
        id="cpl_001",
        title="CPL bajo puede ocultar mala calidad",
        category="campaign_analysis",
        keywords=["cpl", "lead barato", "calidad", "ventas", "funnel"],
        content=(
            "Un CPL bajo no significa necesariamente eficiencia comercial. Puede indicar bajo costo de contacto, "
            "pero si esos contactos no tienen intención, presupuesto o encaje, el negocio puede estar pagando barato "
            "por oportunidades inútiles."
        ),
    ),
    KnowledgeItem(
        id="roas_001",
        title="ROAS alto no siempre significa negocio sano",
        category="metrics",
        keywords=["roas", "margen", "rentabilidad", "atribución", "ecommerce"],
        content=(
            "El ROAS puede ser engañoso si no se mira margen, ticket promedio, recompra, atribución, descuentos, "
            "costos operativos y CAC real. La métrica debe conectarse con rentabilidad, no solo con ingresos atribuidos."
        ),
    ),
    KnowledgeItem(
        id="funnel_001",
        title="Más presupuesto no arregla un funnel roto",
        category="funnel",
        keywords=["funnel", "presupuesto", "landing", "conversión", "seguimiento"],
        content=(
            "Subir presupuesto en un funnel roto acelera la pérdida. Antes de escalar, revisar claridad de oferta, "
            "landing, velocidad de respuesta, seguimiento comercial, calidad del lead y tasa de cierre."
        ),
    ),
    KnowledgeItem(
        id="ai_001",
        title="IA aplicada a marketing",
        category="ai",
        keywords=["ia", "automatización", "prompts", "análisis", "research"],
        content=(
            "La IA no debe usarse solo para escribir copies. Su mayor valor está en acelerar investigación, mapear "
            "objeciones, analizar reseñas, comparar competidores, generar hipótesis de campaña y crear sistemas de revisión."
        ),
    ),
    KnowledgeItem(
        id="market_001",
        title="Framework de análisis por rubro",
        category="market_analysis",
        keywords=["rubro", "mercado", "inmobiliario", "servicios", "ecommerce", "b2b"],
        content=(
            "Para analizar un rubro, revisar: cómo compra el cliente, objeciones, nivel de confianza necesario, rol del precio, "
            "prueba social, error publicitario frecuente, métrica prioritaria, oportunidad, funnel posible y aporte de la IA."
        ),
    ),
    KnowledgeItem(
        id="visibility_001",
        title="Visibilidad LinkedIn",
        category="linkedin_visibility",
        keywords=["linkedin", "seo", "visibilidad", "hashtags", "keyword", "descubribilidad"],
        content=(
            "LinkedIn no es SEO clásico. Optimizar para claridad temática, relevancia, consistencia, conversación y descubribilidad. "
            "Usar keyword principal natural, keywords secundarias coherentes, 2 a 5 hashtags y CTA conversacional."
        ),
    ),
    KnowledgeItem(
        id="scoring_001",
        title="Score severo",
        category="review",
        keywords=["score", "revisión", "calidad", "profundidad", "autoridad"],
        content=(
            "No inflar puntuaciones. Si el post solo explica una idea común, originalidad máxima 6. "
            "Si no muestra diagnóstico o mecanismo, autoridad máxima 7. Si no deja acción concreta, utilidad máxima 7. "
            "Si podría publicarlo cualquier agencia genérica, riesgo genérico alto."
        ),
    ),
]


def _tokens(text: str) -> set[str]:
    clean = re.sub(r"[^a-záéíóúñü0-9\s]", " ", text.lower())
    return {t for t in clean.split() if len(t) >= 3}


def search_knowledge(query: str, limit: int = 5) -> list[dict]:
    query_tokens = _tokens(query)
    results = []

    for item in KNOWLEDGE_ITEMS:
        haystack = " ".join([item.title, item.category, item.content, " ".join(item.keywords)])
        hay_tokens = _tokens(haystack)

        overlap = len(query_tokens & hay_tokens)
        keyword_hits = sum(1 for kw in item.keywords if kw.lower() in query.lower())
        score = overlap + (keyword_hits * 3)

        if score > 0:
            results.append({
                "id": item.id,
                "title": item.title,
                "category": item.category,
                "content": item.content,
                "score": score,
            })

    results.sort(key=lambda x: x["score"], reverse=True)

    if not results:
        fallback = [i for i in KNOWLEDGE_ITEMS if i.category in {"strategy", "style", "quality", "review"}]
        return [
            {
                "id": item.id,
                "title": item.title,
                "category": item.category,
                "content": item.content,
                "score": 1,
            }
            for item in fallback[:limit]
        ]

    return results[:limit]


def get_guidance_for_topic(topic: str, angle: str | None = None) -> list[str]:
    query = f"{topic} {angle or ''}".strip()
    refs = search_knowledge(query, limit=4)
    guidance = [r["content"] for r in refs]

    guidance.append(
        "Antes de redactar, elegí una capa de profundidad: mecanismo, diagnóstico, decisión, riesgo, rubro, contraste o IA aplicada."
    )
    guidance.append(
        "Evitá explicar solo lo básico. El post debe mostrar cómo piensa un analista, no solo definir una métrica."
    )

    return guidance
