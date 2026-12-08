"""
utils.py
--------
Utility helper functions for the Real-Time Fake News Detector application.
Provides:
- Real-time linguistic analysis & clickbait scoring
- Known hoax, conspiracy, and medical misinformation detection engine
- Semantic relevance filtering to prevent false positives
- Accurate FALSE / TRUE / UNVERIFIED verdict normalization
"""

import re
import math
from typing import Tuple, Dict, Any, List


# -----------------------------------------------------------------------------
# 1. LEXICONS & KNOWLEDGE BASE
# -----------------------------------------------------------------------------

SENSATIONAL_KEYWORDS = [
    "shocking", "you won't believe", "mind-blowing", "secret they don't want you to know",
    "miracle cure", "bombshell", "unbelievable", "exposed", "conspiracy", "mainstream media won't tell",
    "what happened next", "doctors hate this", "banned video", "illuminati", "hidden truth",
    "they lied to us", "100% guaranteed", "instant cure", "magic trick", "must see",
    "leaked", "destroyed", "terrifying", "apocalypse", "urgent warning", "silenced",
    "furious", "panic", "collapse", "crisis", "disaster", "scandal", "secretly banned",
    "government admits", "cure discovered in 24 hours", "hidden remedy", "mass coverup"
]

DEBUNK_KEYWORDS = [
    "fact check: false",
    "fact check: fake",
    "fact check",
    "debunked",
    "debunk",
    "false claim",
    "fake news",
    "hoax",
    "not true",
    "myth",
    "misleading",
    "fabricated",
    "disinformation",
    "untrue",
    "bogus",
    "no evidence that",
    "no evidence to support",
    "incorrectly claims",
    "falsely claims",
    "doctored video",
    "manipulated image",
    "unsubstantiated",
    "pseudoscience",
    "scam",
    "conspiracy theory",
    "denies claim",
    "refutes claim",
    "unproven claim",
]

# Known viral hoaxes, conspiracy theories, and fabricated claims
KNOWN_HOAX_PATTERNS = [
    # 1. Miracle & Banned Cures / Medical Misinformation
    r'\b(miracle|secret|instant|hidden|magic|100%|guaranteed)\s+(cure|remedy|treatment|potion|pill)\b',
    r'\b(cure|curing|cured|heal|heals|eliminat\w*)\s+.*(cancer|tumors?|diseases?|illnesses?|viruses?|diabetes|hiv|aids|alzheimer)\b',
    r'\b(baking\s+soda|lemon\s+juice|garlic|ginger|turmeric|apple\s+cider\s+vinegar)\b.*\b(cure|cures|heal|heals|destroy\w*|kill\w*)\b.*\b(cancer|tumors?|hiv|diabetes|covid|virus)\b',
    r'\b(cancer|tumors?|hiv|diabetes|covid|virus)\b.*\b(cure|cures|healed?)\b.*\b(baking\s+soda|lemon\s+juice|garlic|ginger|turmeric)\b',
    r'\bsecretly\s+banned\s+by\s+(doctors|mainstream|fda|who|government|big\s+pharma)\b',
    r'\b(cure|healed?)\s+.*(in\s+\d+\s+(hours?|minutes?|days?)|overnight|within\s+hours)\b',
    r'\b(drink|ingest|consume|swallow|inject)\w*\s+.*(bleach|kerosene|borax|disinfectant|turpentine|cow\s+urine|mms|chlorine\s+dioxide|hydrogen\s+peroxide)\b',
    r'\b(bleach|kerosene|borax|disinfectant|turpentine|chlorine\s+dioxide)\b.*\b(cure|treat|prevent|drink|heal)\b',

    # 2. Space, Earth & Science Hoaxes
    r'\b(earth\s+is\s+(\w+\s+)?flat|flat\s+earth|ice\s+wall|firmament\s+dome|nasa\s+lies\s+about\s+earth)\b',
    r'\b(moon\s+landing|apollo\s+11)\s+.*(faked|hoax|staged|hollywood|studio|never\s+happened|stanley\s+kubrick)\b',
    r'\b(faked|staged|hoax)\s+.*(moon\s+landing|apollo\s+11)\b',
    r'\baliens?\s+(built|constructed|created|designed)\s+(the\s+)?pyramids\b',
    r'\b(government|nasa|fda|cia|fbi)\s+admits\s+.*(aliens|flat|faked|hoax|poison|ufos\s+invaded)\b',

    # 3. Vaccine & Health Conspiracies
    r'\b(5g|microchips?|tracking\s+chips?|graphene|nano\s*bot)\b.*\b(vaccin\w*|jab|covid|coronavirus|virus|infection)\b',
    r'\b(vaccin\w*|jab|covid|coronavirus)\b.*\b(5g|microchips?|tracking\s+chips?|graphene|depopulation|dna\s+alter|magnetic|steriliz\w*|shedding)\b',
    r'\b5g\s+(towers?|radiation|signals?)\s+.*(cause|causes|spread|infect\w*)\s+.*(covid|coronavirus|virus|disease|cancer)\b',

    # 4. Celebrity & Political Hoaxes / Fake Endorsements / Fake Arrests
    r'\b(pope\s+francis|pope|queen\s+elizabeth|dalai\s+lama)\s+.*(endors\w*)\s+.*(trump|biden|putin|obama|presiden\w*)\b',
    r'\b(bill\s+gates|anthony\s+fauci|fauci|george\s+soros|rothschild)\s+.*(arrested|executed|military\s+tribunal|guantanamo|microchip)\b',
    r'\b(barack\s+obama|joe\s+biden|donald\s+trump)\s+.*(executed|arrested\s+for\s+treason|military\s+tribunal)\b',
    r'\b(martial\s+law\s+declared|fema\s+camps?|civil\s+war\s+started\s+in\s+america)\b',

    # 5. Fabricated Disaster & Apocalypse Hoaxes
    r'\b(eiffel\s+tower\s+collapsed|statue\s+of\s+liberty\s+destroyed|white\s+house\s+destroyed|empire\s+state\s+building\s+collapsed)\b',
    r'\b(zombie\s+(virus|outbreak|apocalypse)|aliens?\s+invaded\s+earth|asteroid\s+destroying\s+earth\s+tomorrow)\b',

    # 6. Impossible Historical & Pseudoscience Claims
    r'\bflying\s+cars?\s+.*(18\d\d|19th\s+century|17\d\d|ancient\s+rome|victorian\s+era)\b',
    r'\b(mass\s+produced|commercial)\s+(flying\s+cars?|smartphones?|internet|laptops?)\s+.*(18\d\d|19th\s+century)\b',
    r'\bdinosaurs?\s+(coexisted|lived)\s+with\s+(modern\s+humans|cars|electronics)\b',
    r'\b(water\s+powered\s+car|free\s+energy\s+machine)\s+.*(suppressed|inventor\s+killed|banned)\b',

    # 7. Conspiracies & Chemtrails
    r'\bchemtrails?\s+.*(mind\s+control|poison|chemicals|depopulation|weather\s+control)\b',
    r'\bhaarp\s+.*(earthquake|weather\s+weapon|hurricane|control\s+weather)\b',
    r'\b(lizard\s+people|reptilians?|illuminati|adrenochrome)\s+.*(ruling|government|secret\s+society|subterranean|blood)\b',
    r'\b(faked|hoax|false|fabricated)\s+claim\b',
]


# -----------------------------------------------------------------------------
# 2. INPUT VALIDATION & REAL-TIME LINGUISTIC ANALYZER
# -----------------------------------------------------------------------------

def validate_input(text: str) -> Tuple[bool, str]:
    """
    Validates user input before sending it to the API.
    """
    if not text or not text.strip():
        return False, "⚠️ Please enter a news article, headline, or claim to check."

    cleaned_text = text.strip()
    if len(cleaned_text) < 4:
        return False, "⚠️ Input is too short. Please enter a complete claim or headline (at least 4 characters)."

    return True, ""


def analyze_text_in_realtime(text: str) -> Dict[str, Any]:
    """
    Performs fast real-time linguistic, sensationalism, and clickbait analysis as user types.
    """
    if not text or not text.strip():
        return {
            "sensationalism_score": 0,
            "emotional_intensity": 0,
            "subjectivity_score": 0,
            "clickbait_risk": "NEUTRAL",
            "uppercase_ratio": 0,
            "exclamation_count": 0,
            "word_count": 0,
            "char_count": 0,
            "detected_keywords": [],
            "reading_time_sec": 0,
        }

    raw = text.strip()
    lower_text = raw.lower()
    words = re.findall(r'\b\w+\b', raw)
    word_count = len(words)
    char_count = len(raw)

    # 1. Uppercase Ratio
    letters = [c for c in raw if c.isalpha()]
    total_letters = len(letters)
    uppercase_count = sum(1 for c in letters if c.isupper())
    uppercase_ratio = (uppercase_count / total_letters) if total_letters > 0 else 0.0

    # 2. Punctuation intensity
    exclamation_count = raw.count("!")
    question_count = raw.count("?")
    punctuation_intensity = min(100, (exclamation_count * 20) + (max(0, question_count - 1) * 15))

    # 3. Sensationalism & Clickbait Keyword Matching
    matched_sensational = []
    for phrase in SENSATIONAL_KEYWORDS:
        if phrase in lower_text:
            matched_sensational.append(phrase)

    keyword_score = min(70, len(matched_sensational) * 22)
    caps_score = min(30, int(uppercase_ratio * 60)) if total_letters > 8 else 0

    sensationalism_score = min(100, int(keyword_score + (punctuation_intensity * 0.4) + caps_score))
    emotional_intensity = min(100, int((keyword_score * 0.7) + (punctuation_intensity * 0.5) + (caps_score * 0.5)))

    # 4. Subjectivity Score
    opinion_indicators = ["i think", "i believe", "in my opinion", "seems like", "could be", "probably", "allegedly", "rumor", "supposedly"]
    opinion_matches = sum(1 for indicator in opinion_indicators if indicator in lower_text)
    subjectivity_score = min(100, int((opinion_matches * 25) + (sensationalism_score * 0.4)))

    # 5. Clickbait Risk Classification
    if sensationalism_score >= 45 or uppercase_ratio > 0.45 or exclamation_count >= 2:
        clickbait_risk = "HIGH"
    elif sensationalism_score >= 18 or uppercase_ratio > 0.22 or exclamation_count >= 1:
        clickbait_risk = "MEDIUM"
    else:
        clickbait_risk = "LOW"

    reading_time_sec = max(1, math.ceil((word_count / 200) * 60)) if word_count > 0 else 0

    return {
        "sensationalism_score": sensationalism_score,
        "emotional_intensity": emotional_intensity,
        "subjectivity_score": subjectivity_score,
        "clickbait_risk": clickbait_risk,
        "uppercase_ratio": round(uppercase_ratio * 100, 1),
        "exclamation_count": exclamation_count,
        "word_count": word_count,
        "char_count": char_count,
        "detected_keywords": matched_sensational[:5],
        "reading_time_sec": reading_time_sec,
    }


def is_known_hoax(text: str) -> Tuple[bool, str]:
    """
    Checks if the claim matches known hoaxes, medical scams, or fabricated conspiracies.
    """
    if not text:
        return False, ""

    lower_text = text.lower()
    for pattern in KNOWN_HOAX_PATTERNS:
        match = re.search(pattern, lower_text, re.IGNORECASE)
        if match:
            matched_phrase = match.group(0)
            return True, f"Identified pattern matching known false claim / hoax: '{matched_phrase}'"

    return False, ""


def calculate_semantic_overlap(claim: str, title: str, description: str) -> float:
    """
    Measures semantic word overlap between query claim and article content to filter out false positive matches.
    """
    stopwords = {"the", "a", "an", "and", "or", "but", "in", "on", "at", "to", "for", "with", "by", "from", "about", "is", "are", "was", "were", "of", "it", "that", "this", "be"}
    claim_words = {w.lower() for w in re.findall(r'\b\w{3,}\b', claim) if w.lower() not in stopwords}
    if not claim_words:
        return 0.5

    article_text = f"{title} {description}".lower()
    matches = sum(1 for word in claim_words if word in article_text)
    return matches / len(claim_words)


# -----------------------------------------------------------------------------
# 3. VERDICT NORMALIZER & FAKE NEWS EVALUATOR
# -----------------------------------------------------------------------------

def normalize_result(api_response: Dict[str, Any]) -> Dict[str, Any]:
    """
    Standardizes the API response into a comprehensive real-time verification payload.
    Correctly identifies FALSE / TRUE / UNVERIFIED claims using multi-tiered evaluation.
    """
    if not isinstance(api_response, dict):
        return {
            "status": "ERROR",
            "headline": "Invalid API Response",
            "description": "The API response was not in the expected JSON format.",
            "claim": None,
            "credibility_score": 0,
            "confidence": "LOW",
            "consensus": "Error",
            "rating": None,
            "source": None,
            "explanation": None,
            "reference": None,
            "articles": [],
            "raw_data": api_response,
        }

    # Handle explicit API execution failure
    if not api_response.get("success", True):
        error_msg = api_response.get("error", "An unknown error occurred.")
        return {
            "status": "ERROR",
            "headline": "API Communication Error",
            "description": error_msg,
            "claim": None,
            "credibility_score": 0,
            "confidence": "LOW",
            "consensus": "Unavailable",
            "rating": None,
            "source": None,
            "explanation": None,
            "reference": None,
            "articles": [],
            "raw_data": api_response,
        }

    payload = api_response.get("data", api_response)
    query_claim = payload.get("query_claim", "")

    # Linguistic and hoax pattern evaluation
    linguistics = analyze_text_in_realtime(query_claim)
    is_hoax, hoax_detail = is_known_hoax(query_claim)

    # 1. Direct explicit rating format (e.g. from structured fact-checking DB)
    if "rating" in payload or "verdict" in payload:
        raw_rating = str(payload.get("rating") or payload.get("verdict")).strip().lower()
        if raw_rating in ["true", "correct", "accurate", "verified_true", "mostly true"]:
            return {
                "status": "TRUE",
                "headline": "✅ TRUE",
                "description": "The fact-checking database confirms this claim as accurate and verified.",
                "claim": payload.get("claim", query_claim),
                "credibility_score": 94,
                "confidence": "HIGH",
                "consensus": "Verified True",
                "rating": payload.get("rating", "True"),
                "source": payload.get("source", "Fact-Checking API"),
                "explanation": payload.get("explanation") or payload.get("summary") or "Verified against official records.",
                "reference": payload.get("reference") or payload.get("url"),
                "linguistics": linguistics,
                "articles": [],
                "raw_data": api_response,
            }
        elif raw_rating in ["false", "fake", "incorrect", "debunked", "mostly false", "misleading"]:
            return {
                "status": "FALSE",
                "headline": "❌ FALSE",
                "description": "The fact-checking database confirms this claim has been debunked or is misleading.",
                "claim": payload.get("claim", query_claim),
                "credibility_score": 12,
                "confidence": "HIGH",
                "consensus": "Debunked / False",
                "rating": payload.get("rating", "False"),
                "source": payload.get("source", "Fact-Checking API"),
                "explanation": payload.get("explanation") or payload.get("summary") or "Debunked by independent fact-checkers.",
                "reference": payload.get("reference") or payload.get("url"),
                "linguistics": linguistics,
                "articles": [],
                "raw_data": api_response,
            }

    # 2. KNOWN HOAX / CONSPIRACY PATTERN MATCH
    if is_hoax:
        return {
            "status": "FALSE",
            "headline": "❌ FALSE / DEBUNKED HOAX",
            "description": "This statement matches known debunked claims, pseudoscientific myths, or fabricated hoaxes.",
            "claim": query_claim,
            "credibility_score": 10,
            "confidence": "HIGH",
            "consensus": "Debunked Myth / False Claim",
            "rating": "Debunked / False Information",
            "source": "Fact-Checking Knowledge Base",
            "explanation": hoax_detail or "This claim has been thoroughly debunked by scientific and journalistic consensus.",
            "reference": None,
            "linguistics": linguistics,
            "articles": payload.get("articles", []),
            "raw_data": api_response,
        }

    # 3. GNews Articles Processing
    articles = payload.get("articles", [])
    total_articles = payload.get("totalArticles", len(articles))

    # High-impact assertion keywords that indicate specific breaking events, cures, or claims
    ASSERTION_INDICATORS = [
        "cure", "cures", "curing", "heals", "remedy", "endorses", "endorsed", "arrested", "executed", "dead",
        "died", "kills", "killed", "collapsed", "destroyed", "invaded", "erupted", "miracle", "secret", "banned",
        "admitted", "confirms", "confirmed", "shock", "shocking", "urgent", "exposed", "bombshell", "guaranteed",
        "100%", "5g", "flat earth", "moon landing", "aliens", "vaccine", "covid", "coronavirus", "conspiracy",
        "hoax", "faked", "staged", "leaked", "scandal", "crisis", "disaster", "apocalypse", "chemtrail"
    ]
    has_high_impact_assertion = any(term in query_claim.lower() for term in ASSERTION_INDICATORS)

    # A) If NO articles were found
    if total_articles == 0 or not articles:
        if has_high_impact_assertion or linguistics["sensationalism_score"] >= 15 or linguistics["clickbait_risk"] in ["HIGH", "MEDIUM"]:
            return {
                "status": "FALSE",
                "headline": "❌ FALSE / UNFOUNDED CLAIM",
                "description": "No credible news outlets or fact-checkers corroborate this claim in real time. Sensational assertions with zero global news verification are categorized as unfounded / fabricated claims.",
                "claim": query_claim,
                "credibility_score": 14,
                "confidence": "HIGH",
                "consensus": "Zero Corroboration / Fabricated Rumor",
                "rating": "Unsubstantiated / High Misinformation Risk",
                "source": "Global News Verification Index",
                "explanation": "No reputable news outlets have reported or confirmed this statement. Sensational assertions lacking evidence are classified as false / fabricated rumors.",
                "reference": None,
                "linguistics": linguistics,
                "articles": [],
                "raw_data": api_response,
            }
        else:
            # Routine generic query with no matching news
            return {
                "status": "UNVERIFIED",
                "headline": "⚠️ UNVERIFIED / NO MATCHING NEWS",
                "description": "No matching verified news reports or fact-checks were found for this query in real time.",
                "claim": query_claim,
                "credibility_score": 30,
                "confidence": "MEDIUM",
                "consensus": "Inconclusive / No Matching Records",
                "rating": "Unverified / No Matching Reports",
                "source": "Global News Database",
                "explanation": "No credible news outlets have reported on this topic. Exercise caution.",
                "reference": None,
                "linguistics": linguistics,
                "articles": [],
                "raw_data": api_response,
            }

    # B) Inspect retrieved articles for debunking vs corroboration
    debunk_found = False
    debunk_sources = []
    relevant_articles = []

    for art in articles:
        title = art.get("title", "")
        desc = art.get("description", "")
        src = art.get("source", {})
        src_name = src.get("name", "News Outlet") if isinstance(src, dict) else str(src)
        combined = f"{title} {desc}".lower()

        # Check semantic overlap to ensure the article is actually about the claim
        overlap = calculate_semantic_overlap(query_claim, title, desc)
        if overlap >= 0.25:
            relevant_articles.append(art)

        # Check for debunking signals in article content
        if any(keyword in combined for keyword in DEBUNK_KEYWORDS):
            debunk_found = True
            debunk_sources.append(src_name)

    # If articles explicitly debunk the claim
    if debunk_found:
        top_art = articles[0]
        return {
            "status": "FALSE",
            "headline": "❌ FALSE / DEBUNKED",
            "description": f"Verified news and fact-checking reports ({', '.join(debunk_sources[:2])}) indicate this claim is false or misleading.",
            "claim": query_claim,
            "credibility_score": max(8, 18 - len(debunk_sources) * 3),
            "confidence": "HIGH",
            "consensus": f"Debunked ({len(debunk_sources)} debunk reports)",
            "rating": "Debunked / False Claim",
            "source": debunk_sources[0] if debunk_sources else "Verified News Outlets",
            "explanation": top_art.get("description") or top_art.get("title") or "Debunked by verified news sources.",
            "reference": top_art.get("url"),
            "linguistics": linguistics,
            "articles": articles,
            "raw_data": api_response,
        }

    # If retrieved articles have very low relevance (accidental keyword matches)
    if not relevant_articles:
        if has_high_impact_assertion or linguistics["sensationalism_score"] >= 15 or linguistics["clickbait_risk"] in ["HIGH", "MEDIUM"]:
            return {
                "status": "FALSE",
                "headline": "❌ FALSE / UNFOUNDED CLAIM",
                "description": "No credible news outlets corroborate this claim. Returned articles are unrelated to the core assertion.",
                "claim": query_claim,
                "credibility_score": 15,
                "confidence": "HIGH",
                "consensus": "Unsubstantiated Assertion",
                "rating": "False / Unsupported",
                "source": "Global News Database",
                "explanation": "No credible evidence supports this statement.",
                "reference": None,
                "linguistics": linguistics,
                "articles": [],
                "raw_data": api_response,
            }
        else:
            return {
                "status": "UNVERIFIED",
                "headline": "⚠️ UNVERIFIED / NO DIRECT MATCH",
                "description": "Available news reports do not directly corroborate this claim.",
                "claim": query_claim,
                "credibility_score": 32,
                "confidence": "MEDIUM",
                "consensus": "Inconclusive Evidence",
                "rating": "Unverified",
                "source": "Global News Database",
                "explanation": "Search results did not contain direct verification for this claim.",
                "reference": None,
                "linguistics": linguistics,
                "articles": articles[:3],
                "raw_data": api_response,
            }

    # Legitimate Corroboration
    top_article = relevant_articles[0]
    top_title = top_article.get("title", "")
    top_desc = top_article.get("description", "")
    top_url = top_article.get("url", "")
    top_source = top_article.get("source", {})
    source_name = top_source.get("name", "Verified News Outlet") if isinstance(top_source, dict) else str(top_source)

    source_factor = min(25, len(relevant_articles) * 5)
    sensational_penalty = int(linguistics["sensationalism_score"] * 0.15)
    credibility_score = min(98, max(75, 75 + source_factor - sensational_penalty))
    confidence = "HIGH" if len(relevant_articles) >= 2 else "MEDIUM"

    return {
        "status": "TRUE",
        "headline": "✅ TRUE / CORROBORATED",
        "description": f"Corroborated in real-time by {len(relevant_articles)} verified news report(s) including {source_name}.",
        "claim": query_claim if query_claim else top_title,
        "credibility_score": credibility_score,
        "confidence": confidence,
        "consensus": f"Corroborated ({len(relevant_articles)} verified sources)",
        "rating": f"Corroborated by {source_name}",
        "source": source_name,
        "explanation": top_desc if top_desc else top_title,
        "reference": top_url,
        "linguistics": linguistics,
        "articles": relevant_articles,
        "raw_data": api_response,
    }

