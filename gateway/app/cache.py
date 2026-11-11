import re
import time
import uuid
import chromadb
from app.embeddings import embed_text

_client = chromadb.PersistentClient(path="./data/chroma_db")

_collection = _client.get_or_create_collection(
    name="semantic_cache",
    metadata={"hnsw:space": "cosine"},
)

SIMILARITY_THRESHOLD = 0.90
CACHE_TTL_SECONDS = 21600  # 6 hours - placeholder, to be tuned against real usage patterns
# How many nearest candidates to inspect, not just the single closest one.
# Needed because exact/near-duplicate prompts stored at different times can
# tie on similarity - only checking the top-1 result risks always landing on
# a stale duplicate while a valid, fresher duplicate sits right behind it.
CANDIDATE_POOL_SIZE = 5

TIME_SENSITIVE_KEYWORDS = [
    "today", "now", "current", "currently", "right now",
    "wait time", "queue", "status", "deadline", "due date",
    "live", "latest", "this week", "token number",
]

_TIME_SENSITIVE_PATTERN = re.compile(
    r"\b(" + "|".join(re.escape(k) for k in TIME_SENSITIVE_KEYWORDS) + r")(?:e?s)?\b",
    re.IGNORECASE,
)

_ENTITY_PATTERN = re.compile(r"\b[A-Za-z]*\d[\dA-Za-z]{2,}\b")

_COUNTRIES = {
    "india", "pakistan", "china", "bangladesh", "nepal", "bhutan",
    "sri lanka", "afghanistan", "myanmar", "usa", "america", "uk",
    "britain", "france", "germany", "japan", "russia", "australia",
    "canada", "brazil", "italy", "spain",
}
_INDIAN_STATES_UTS = {
    "punjab", "haryana", "rajasthan", "gujarat", "maharashtra", "goa",
    "karnataka", "kerala", "tamil nadu", "andhra pradesh", "telangana",
    "odisha", "bihar", "jharkhand", "west bengal", "assam", "sikkim",
    "uttar pradesh", "uttarakhand", "himachal pradesh", "delhi",
    "chandigarh", "jammu", "kashmir", "ladakh", "manipur", "meghalaya",
    "mizoram", "nagaland", "tripura", "arunachal pradesh", "chhattisgarh",
    "madhya pradesh",
}
_CONFUSABLE_CATEGORIES = [_COUNTRIES, _INDIAN_STATES_UTS]
_ANTONYM_PAIRS = [
    ("largest", "smallest"),
    ("biggest", "smallest"),
    ("cheapest", "expensive"),
    ("increase", "decrease"),
    ("open", "closed"),
    ("buy", "sell"),
    ("allowed", "banned"),
    ("mandatory", "optional"),
    ("free", "paid"),
    ("true", "false"),
    ("public", "private"),
    ("maximum", "minimum"),
    ("start", "end"),
    ("import", "export"),
]

_NEGATION_PREFIXES = ("il", "im", "in", "un", "non")
_PREFIX_PATTERN = re.compile(r"\b(" + "|".join(_NEGATION_PREFIXES) + r")([a-z]{3,})\b")

def _extract_entities(text: str) -> set:
    matches = _ENTITY_PATTERN.findall(text)
    return {m.upper() for m in matches if sum(c.isdigit() for c in m) >= 3}


def _extract_confusable_terms(text: str, category: set) -> set:
    lowered = text.lower()
    return {term for term in category if term in lowered}


def _has_category_mismatch(prompt_a: str, prompt_b: str) -> bool:
    for category in _CONFUSABLE_CATEGORIES:
        terms_a = _extract_confusable_terms(prompt_a, category)
        terms_b = _extract_confusable_terms(prompt_b, category)
        if terms_a or terms_b:
            if terms_a != terms_b:
                return True
    return False

def _has_antonym_mismatch(prompt_a: str, prompt_b: str) -> bool:
    lowered_a = prompt_a.lower()
    lowered_b = prompt_b.lower()

    for word1, word2 in _ANTONYM_PAIRS:
        a_has_1 = word1 in lowered_a
        a_has_2 = word2 in lowered_a
        b_has_1 = word1 in lowered_b
        b_has_2 = word2 in lowered_b

        if (a_has_1 and b_has_2 and not a_has_2 and not b_has_1):
            return True
        if (a_has_2 and b_has_1 and not a_has_1 and not b_has_2):
            return True

    return False
def _extract_negated_bases(text: str) -> set:
    lowered = text.lower()
    matches = _PREFIX_PATTERN.findall(lowered)
    return {base for prefix, base in matches}


def _has_negation_prefix_mismatch(prompt_a: str, prompt_b: str) -> bool:
    lowered_a = prompt_a.lower()
    lowered_b = prompt_b.lower()

    negated_bases_a = _extract_negated_bases(prompt_a)
    negated_bases_b = _extract_negated_bases(prompt_b)

    for base in negated_bases_a:
        if base in lowered_b and base not in negated_bases_b:
            return True

    for base in negated_bases_b:
        if base in lowered_a and base not in negated_bases_a:
            return True

    return False
def _is_time_sensitive(prompt: str) -> bool:
    return bool(_TIME_SENSITIVE_PATTERN.search(prompt))


def check_cache(prompt: str, session_id: str = None):
    if _is_time_sensitive(prompt):
        return False, None, None

    if _collection.count() == 0:
        return False, None, None

    vector = embed_text(prompt)
    results = _collection.query(
        query_embeddings=[vector],
        n_results=min(CANDIDATE_POOL_SIZE, _collection.count()),
    )

    distances = results["distances"][0]
    metadatas = results["metadatas"][0]
    best_similarity = 1 - distances[0] if distances else None

    for distance, metadata in zip(distances, metadatas):
        similarity = 1 - distance

        if similarity < SIMILARITY_THRESHOLD:
            break  # results are sorted by distance; nothing further will qualify

        cached_prompt = metadata["prompt"]

        incoming_entities = _extract_entities(prompt)
        cached_entities = _extract_entities(cached_prompt)
        if (incoming_entities or cached_entities) and incoming_entities != cached_entities:
            continue
        if incoming_entities:
            cached_session_id = metadata.get("session_id")
            if session_id is None or cached_session_id != session_id:
                continue

        if _has_category_mismatch(prompt, cached_prompt):
            continue

        if _has_antonym_mismatch(prompt, cached_prompt):
            continue

        if _has_negation_prefix_mismatch(prompt, cached_prompt):
            continue

        cached_at = metadata.get("created_at", 0)
        age_seconds = time.time() - cached_at
        if age_seconds > CACHE_TTL_SECONDS:
            continue

        return True, metadata["answer"], similarity

    return False, None, best_similarity


def store_in_cache(prompt: str, answer: str, session_id: str = None):
    vector = embed_text(prompt)
    _collection.add(
        ids=[str(uuid.uuid4())],
        embeddings=[vector],
        metadatas=[{
            "prompt": prompt,
            "answer": answer,
            "created_at": time.time(),
            "session_id": session_id or "",
        }],
    )
