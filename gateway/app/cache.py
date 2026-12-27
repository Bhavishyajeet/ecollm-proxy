import re
import time
import uuid
import chromadb
from app.embeddings import embed_text
import os

_client = chromadb.PersistentClient(path="./data/chroma_db")

_collection = _client.get_or_create_collection(
    name="semantic_cache",
    metadata={"hnsw:space": "cosine"},
)

SIMILARITY_THRESHOLD = float(os.getenv("SIMILARITY_THRESHOLD", "0.90"))
CACHE_TTL_SECONDS = 21600  # 6 hours - placeholder, to be tuned against real usage patterns
# How many nearest candidates to inspect, not just the single closest one.
# Needed because exact/near-duplicate prompts stored at different times can
# tie on similarity - only checking the top-1 result risks always landing on
# a stale duplicate while a valid, fresher duplicate sits right behind it.
CANDIDATE_POOL_SIZE = 5

TIME_SENSITIVE_KEYWORDS = [
    # --- Original Keywords ---
    "today", "now", "current", "currently", "right now",
    "wait time", "queue", "status", "deadline", "due date",
    "live", "latest", "this week", "token number",

    # --- Immediate & Relative Time ---
    "tonight", "this morning", "this afternoon", "this evening",
    "yesterday", "tomorrow", "day after tomorrow",
    "this month", "this year", "this weekend", "this quarter",
    "last night", "last week", "last month", "last year",
    "next week", "next month", "next year",
    "past week", "past month", "past year",
    "at the moment", "as of now", "as of today", "presently",
    "nowadays", "these days", "so far", "up to date", "up-to-date",
    "recent", "recently", "lately", "upcoming", "ongoing", "in progress",

    # --- News, Live Events & Sports ---
    "breaking", "trending", "headline", "news update", "latest update",
    "live score", "match score", "match result", "final score",
    "election", "poll result", "winner", "ranking", "leaderboard", "standings",
    "world record", "just announced", "just released", "release date",

    # --- Prices, Markets & Finance ---
    "price", "stock price", "share price", "market cap",
    "exchange rate", "conversion rate", "interest rate", "inflation rate",
    "gold rate", "silver rate", "petrol price", "diesel price", "fuel price",
    "crypto price", "bitcoin price", "fare", "ticket price",
    "on sale", "discount", "offer", "deal", "account balance", "bank balance",

    # --- Weather, Traffic & Transit ---
    "weather", "temperature", "forecast", "aqi", "air quality",
    "traffic", "road condition", "eta",
    "flight status", "train status", "running status", "pnr",
    "arrival time", "departure time", "timetable", "schedule",
    "delayed", "cancelled", "canceled", "on time",
    "opening hours", "closing time", "open now", "closed now",

    # --- Availability, Bookings & Tracking ---
    "available", "availability", "in stock", "out of stock", "sold out",
    "seat availability", "vacancy", "slot", "appointment",
    "waitlist", "waiting list", "booking status", "order status",
    "application status", "ticket status", "delivery status", "tracking",
    "refund status", "expiry", "expiration", "valid until", "last date",

    # --- Exams, Admissions & Notices ---
    "exam date", "result date", "admit card", "merit list",
    "cutoff", "cut off", "holiday", "notice", "circular",

    # --- Mutable Facts, Versions & Leadership ---
    "newest", "most recent", "latest version", "current version",
    "ceo", "prime minister", "president", "chief minister",
    "governor", "mayor", "minister", "captain", "head coach",
    "net worth", "population", "how old is", "still alive",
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
    # --- Simple / Everyday ---
    ("good", "bad"),
    ("big", "small"),
    ("large", "small"),
    ("long", "short"),
    ("tall", "short"),
    ("wide", "narrow"),
    ("deep", "shallow"),
    ("heavy", "light"),
    ("wet", "dry"),
    ("warm", "cool"),
    ("near", "far"),
    ("old", "new"),
    ("old", "young"),
    ("easy", "hard"),
    ("simple", "complex"),
    ("same", "different"),
    ("right", "wrong"),
    ("yes", "no"),
    ("real", "fake"),
    ("alive", "dead"),
    ("awake", "asleep"),
    ("raw", "cooked"),
    ("fresh", "stale"),
    ("rough", "smooth"),
    ("tight", "loose"),
    ("straight", "curved"),
    ("noisy", "silent"),
    ("cheap", "expensive"),
    ("major", "minor"),
    ("primary", "secondary"),
    ("single", "multiple"),
    ("give", "take"),
    ("push", "pull"),
    ("come", "go"),
    ("arrive", "depart"),
    ("enter", "exit"),
    ("build", "destroy"),
    ("create", "delete"),
    ("save", "spend"),
    ("borrow", "lend"),
    ("love", "hate"),
    ("agree", "disagree"),
    ("remember", "forget"),
    ("teach", "learn"),
    ("ask", "answer"),
    ("show", "hide"),
    ("find", "lose"),
    ("keep", "discard"),
    ("join", "leave"),
    ("break", "fix"),
    ("catch", "throw"),
    ("laugh", "cry"),
    ("live", "die"),

    # --- Comparatives & Superlatives ---
    ("faster", "slower"),
    ("fastest", "slowest"),
    ("higher", "lower"),
    ("bigger", "smaller"),
    ("larger", "smaller"),
    ("longer", "shorter"),
    ("longest", "shortest"),
    ("taller", "shorter"),
    ("older", "newer"),
    ("oldest", "newest"),
    ("older", "younger"),
    ("stronger", "weaker"),
    ("strongest", "weakest"),
    ("heavier", "lighter"),
    ("heaviest", "lightest"),
    ("hotter", "colder"),
    ("hottest", "coldest"),
    ("warmer", "cooler"),
    ("closer", "farther"),
    ("nearest", "farthest"),
    ("earlier", "later"),
    ("earliest", "latest"),
    ("easier", "harder"),
    ("easiest", "hardest"),
    ("better", "worse"),
    ("best", "worst"),
    ("more", "less"),
    ("most", "least"),
    ("wider", "narrower"),
    ("deeper", "shallower"),
    ("richer", "poorer"),
    ("brighter", "darker"),
    ("louder", "quieter"),
    ("safer", "riskier"),

    # --- Time, Frequency & Sequence ---
    ("first", "last"),
    ("beginning", "ending"),
    ("past", "future"),
    ("ancient", "modern"),
    ("always", "never"),
    ("often", "rarely"),
    ("frequently", "seldom"),
    ("temporary", "permanent"),
    ("brief", "lengthy"),
    ("sudden", "gradual"),
    ("instant", "delayed"),
    ("immediate", "eventual"),
    ("daytime", "nighttime"),
    ("sunrise", "sunset"),
    ("dawn", "dusk"),
    ("initial", "final"),
    ("previous", "next"),
    ("former", "latter"),
    ("prior", "subsequent"),

    # --- Direction, Space & Geography ---
    ("north", "south"),
    ("east", "west"),
    ("northern", "southern"),
    ("eastern", "western"),
    ("above", "below"),
    ("over", "under"),
    ("inside", "outside"),
    ("interior", "exterior"),
    ("internal", "external"),
    ("inner", "outer"),
    ("front", "back"),
    ("ahead", "behind"),
    ("vertical", "horizontal"),
    ("clockwise", "counterclockwise"),
    ("upward", "downward"),
    ("inward", "outward"),
    ("urban", "rural"),
    ("domestic", "foreign"),
    ("local", "global"),
    ("national", "international"),
    ("onshore", "offshore"),
    ("uphill", "downhill"),
    ("upstream", "downstream"),

    # --- Quantifiers & Logic ---
    ("all", "none"),
    ("everything", "nothing"),
    ("everyone", "nobody"),
    ("everybody", "nobody"),
    ("everywhere", "nowhere"),
    ("many", "few"),
    ("plenty", "scarce"),
    ("abundant", "rare"),
    ("majority", "minority"),
    ("whole", "partial"),
    ("total", "partial"),
    ("exact", "approximate"),
    ("likely", "unlikely"),
    ("both", "neither"),
    ("either", "neither"),

    # --- Tech, Programming & Systems ---
    ("upload", "download"),
    ("read", "write"),
    ("send", "receive"),
    ("add", "remove"),
    ("insert", "delete"),
    ("encode", "decode"),
    ("encrypt", "decrypt"),
    ("compress", "decompress"),
    ("serialize", "deserialize"),
    ("mount", "unmount"),
    ("lock", "unlock"),
    ("connect", "disconnect"),
    ("subscribe", "unsubscribe"),
    ("login", "logout"),
    ("online", "offline"),
    ("sync", "async"),
    ("synchronous", "asynchronous"),
    ("static", "dynamic"),
    ("mutable", "immutable"),
    ("stateful", "stateless"),
    ("frontend", "backend"),
    ("client", "server"),
    ("local", "remote"),
    ("input", "output"),
    ("source", "destination"),
    ("sender", "receiver"),
    ("producer", "consumer"),
    ("parent", "child"),
    ("primary", "replica"),
    ("ascending", "descending"),
    ("prefix", "suffix"),
    ("compile", "decompile"),
    ("install", "uninstall"),
    ("activate", "deactivate"),
    ("load", "unload"),
    ("pack", "unpack"),
    ("push", "pop"),
    ("enqueue", "dequeue"),
    ("pass", "fail"),
    ("allow", "deny"),
    ("grant", "revoke"),
    ("whitelist", "blacklist"),
    ("lossless", "lossy"),
    ("deterministic", "nondeterministic"),
    ("sequential", "parallel"),
    ("serial", "concurrent"),
    ("blocking", "nonblocking"),
    ("wired", "wireless"),
    ("analog", "digital"),
    ("hardware", "software"),
    ("physical", "virtual"),
    ("raw", "processed"),
    ("structured", "unstructured"),
    ("supervised", "unsupervised"),
    ("overfitting", "underfitting"),

    # --- Math, Science & Engineering ---
    ("plus", "minus"),
    ("add", "subtract"),
    ("multiply", "divide"),
    ("even", "odd"),
    ("prime", "composite"),
    ("rational", "irrational"),
    ("finite", "infinite"),
    ("discrete", "continuous"),
    ("linear", "nonlinear"),
    ("convex", "concave"),
    ("direct", "inverse"),
    ("constant", "variable"),
    ("numerator", "denominator"),
    ("parallel", "perpendicular"),
    ("acute", "obtuse"),
    ("convergent", "divergent"),
    ("scalar", "vector"),
    ("acid", "base"),
    ("acidic", "alkaline"),
    ("organic", "inorganic"),
    ("soluble", "insoluble"),
    ("conductor", "insulator"),
    ("kinetic", "potential"),
    ("exothermic", "endothermic"),
    ("reversible", "irreversible"),
    ("aerobic", "anaerobic"),
    ("benign", "malignant"),
    ("chronic", "acute"),
    ("dominant", "recessive"),
    ("hereditary", "acquired"),
    ("opaque", "transparent"),
    ("solid", "liquid"),
    ("freeze", "melt"),
    ("evaporate", "condense"),
    ("attract", "repel"),
    ("fission", "fusion"),

    # --- Business, Economics & Law ---
    ("profit", "loss"),
    ("revenue", "expense"),
    ("income", "expenditure"),
    ("asset", "liability"),
    ("credit", "debit"),
    ("surplus", "deficit"),
    ("inflation", "deflation"),
    ("boom", "recession"),
    ("bull", "bear"),
    ("supply", "demand"),
    ("wholesale", "retail"),
    ("gross", "net"),
    ("fixed", "variable"),
    ("tangible", "intangible"),
    ("liquid", "illiquid"),
    ("solvent", "insolvent"),
    ("monopoly", "competition"),
    ("employer", "employee"),
    ("landlord", "tenant"),
    ("buyer", "seller"),
    ("lender", "borrower"),
    ("creditor", "debtor"),
    ("plaintiff", "defendant"),
    ("guilty", "innocent"),
    ("lawful", "unlawful"),
    ("binding", "nonbinding"),
    ("liable", "exempt"),
    ("pros", "cons"),
    ("advantages", "disadvantages"),
    ("benefit", "drawback"),
    ("strength", "weakness"),
    ("reward", "penalty"),
    ("bonus", "fine"),

    # --- Extreme / Advanced / Formal ---
    ("benevolent", "malevolent"),
    ("altruistic", "egotistic"),
    ("ephemeral", "perpetual"),
    ("transient", "eternal"),
    ("ubiquitous", "scarce"),
    ("verbose", "concise"),
    ("explicit", "implicit"),
    ("overt", "covert"),
    ("objective", "subjective"),
    ("abstract", "concrete"),
    ("theoretical", "empirical"),
    ("deductive", "inductive"),
    ("qualitative", "quantitative"),
    ("homogeneous", "heterogeneous"),
    ("monolithic", "modular"),
    ("centralized", "decentralized"),
    ("autonomous", "subordinate"),
    ("mandatory", "discretionary"),
    ("stringent", "lenient"),
    ("austere", "lavish"),
    ("frugal", "extravagant"),
    ("prudent", "reckless"),
    ("meticulous", "careless"),
    ("diligent", "negligent"),
    ("lucid", "obscure"),
    ("orthodox", "unorthodox"),
    ("progressive", "conservative"),
    ("radical", "moderate"),
    ("zenith", "nadir"),
    ("apex", "base"),
    ("augment", "diminish"),
    ("exacerbate", "alleviate"),
    ("amplify", "attenuate"),
    ("accelerate", "decelerate"),
    ("proliferate", "dwindle"),
    ("corroborate", "refute"),
    ("validate", "invalidate"),
    ("endorse", "condemn"),
    ("praise", "criticize"),
    ("converge", "diverge"),
    ("assimilate", "segregate"),
    ("emancipate", "enslave"),
    ("harmful", "harmless"),
    ("useful", "useless"),
    ("careful", "careless"),
    ("hopeful", "hopeless"),
    ("fearful", "fearless"),
]

_NEGATION_PREFIXES = (
    # --- Core Negation (Original Order) ---
    "il", "im", "in", "un", "non",
    "ir", "dis", "mis", "mal", "dys", "anti", "contra", "contro", "counter", "de",

    # --- Degree, Size, Scale & Intensity ---
    "over", "under", "sub", "super", "supra", "infra",
    "hyper", "hypo", "ultra", "extra", "mega", "giga", "tera", "peta", "exa",
    "micro", "macro", "mini", "midi", "maxi", "nano", "pico", "femto",
    "milli", "centi", "deci", "deca", "hecto", "kilo",
    "arch", "uber", "out", "sur", "pan", "omni", "all",

    # --- Time, Order & Repetition ---
    "pre", "post", "ante", "fore", "mid", "after",
    "re", "neo", "proto", "retro", "paleo", "archaeo", "ur", "ex",

    # --- Number, Quantity & Multiplicity ---
    "mono", "uni", "bi", "di", "du", "duo", "tri", "quad", "quadri", "tetra",
    "penta", "quint", "hexa", "sex", "hepta", "sept", "octa", "octo",
    "nona", "deca", "multi", "poly", "pluri", "myria", "semi", "hemi", "demi",

    # --- Space, Position & Direction ---
    "inter", "intra", "intro", "extro", "extra", "trans", "cis",
    "para", "peri", "epi", "endo", "exo", "ecto", "meso", "meta",
    "circum", "tele", "dia", "per", "pro", "sym", "syn", "com", "con", "co",
    "up", "down", "back", "off", "on", "side", "cross", "by", "through",

    # --- Identity, Sameness & Approximation ---
    "pseudo", "quasi", "self", "auto", "iso", "homo", "hetero", "allo",
    "ortho", "idios", "equi", "vice", "step", "half", "mock", "faux",

    # --- Causation, Action & State Change ---
    "en", "em", "be", "for", "with", "under", "over",

    # --- Science, Tech & Domain Modifiers ---
    "cyber", "crypto", "digi", "techno", "info", "net", "web", "cloud",
    "bio", "geo", "eco", "enviro", "hydro", "aqua", "aero", "astro", "cosmo",
    "thermo", "cryo", "pyro", "electro", "magneto", "photo", "opti", "audio",
    "radio", "chemo", "physio", "neuro", "psycho", "socio", "ethno", "anthro",
    "cardio", "derma", "gastro", "hemo", "immuno", "patho", "pharmaco", "toxico",
    "bacterio", "viro", "myco", "pneumo", "osteo", "nephro", "hepato",
    "chrono", "morpho", "phono", "biblio", "grapho", "logo", "lexico",
    "econ", "fin", "agro", "petro", "hydro", "nucleo", "quantum", "nano",
    "robo", "mecha", "moto", "auto", "avto", "heli", "veloci",
)
_PREFIX_PATTERN = re.compile(r"\b(" + "|".join(_NEGATION_PREFIXES) + r")([a-z]{3,})\b")
_ORDER_STOP = {"a", "an", "the", "what", "whats", "is", "are", "was", "were", "of", "to",
               "in", "on", "do", "does", "did", "how", "why", "which", "who", "please",
               "tell", "me", "can", "you", "i", "explain", "define"}
_RELATION_WORDS = {"is", "are", "was", "were", "than", "before", "after", "from", "to",
                   "versus", "vs"}
_FLIP_WORDS = {"not", "no", "never", "without", "only", "except", "none", "neither", "nor",
               "cannot", "cant", "dont", "doesnt", "isnt", "arent", "wont", "didnt",
               "wasnt", "werent", "shouldnt"}

_SHORT_TERMS = {"goa", "usa", "uk"}


_HTTP_CONTEXT = re.compile(r"\b(http|https|error|errors|status|code|codes|response|exception)\b", re.IGNORECASE)


def _private_entities(text: str) -> set:
    """Identifiers that must stay inside one session. Years (1900-2100) and 3-digit HTTP status
    codes next to a word like error/status/code are public: they must still match between
    prompts, but they are not private."""
    entities = _extract_entities(text)
    http_context = bool(_HTTP_CONTEXT.search(text))

    def is_public(e: str) -> bool:
        if not e.isdigit():
            return False
        if len(e) == 4 and 1900 <= int(e) <= 2100:      # a year, e.g. "world cup 2018"
            return True
        return http_context and len(e) == 3 and 100 <= int(e) <= 599

    return {e for e in entities if not is_public(e)}


def _extract_confusable_terms(text: str, category: set) -> set:
    lowered = text.lower()
    found = set()
    for term in category:
        if term in _SHORT_TERMS:
            if re.search(r"\b" + re.escape(term) + r"\b", lowered):
                found.add(term)
        elif term in lowered:  # substring on purpose: catches "indian", "pakistani"
            found.add(term)
    return found

def _simple_tokens(text: str) -> list:
    cleaned = text.lower().replace("'", "").replace("\u2019", "")
    return re.findall(r"[a-z0-9]+", cleaned)


def _has_order_or_negation_mismatch(prompt_a: str, prompt_b: str) -> bool:
    ta, tb = _simple_tokens(prompt_a), _simple_tokens(prompt_b)

    # negation or restriction word present on one side only
    if set(ta) & _FLIP_WORDS != set(tb) & _FLIP_WORDS:
        return True

    # same content words in a different order, with a relation word on both sides
    ca = [t for t in ta if t not in _ORDER_STOP]
    cb = [t for t in tb if t not in _ORDER_STOP]
    if (ca != cb and sorted(ca) == sorted(cb)
            and _RELATION_WORDS & set(ta) and _RELATION_WORDS & set(tb)):
        return True

    return False
def _extract_entities(text: str) -> set:
    matches = _ENTITY_PATTERN.findall(text)
    return {m.upper() for m in matches if sum(c.isdigit() for c in m) >= 3}



def _has_category_mismatch(prompt_a: str, prompt_b: str) -> bool:
    for category in _CONFUSABLE_CATEGORIES:
        terms_a = _extract_confusable_terms(prompt_a, category)
        terms_b = _extract_confusable_terms(prompt_b, category)
        if terms_a or terms_b:
            if terms_a != terms_b:
                return True
    return False

_ANTONYM_WORDS = {w for pair in _ANTONYM_PAIRS for w in pair}
_WORD_ENDINGS = ("", "s", "es", "ed", "d", "er", "r", "est", "st", "ing", "ly")


def _antonym_words_in(text: str) -> set:
    """Antonym-list words present as whole words, allowing common endings
    (largest -> large, increases -> increase) but not substrings (know != no, good != go)."""
    found = set()
    for token in _simple_tokens(text):
        for ending in _WORD_ENDINGS:
            if ending and not token.endswith(ending):
                continue
            root = token[:len(token) - len(ending)]
            for candidate in (root, root + "e"):
                if candidate in _ANTONYM_WORDS:
                    found.add(candidate)
    return found


def _has_antonym_mismatch(prompt_a: str, prompt_b: str) -> bool:
    words_a = _antonym_words_in(prompt_a)
    words_b = _antonym_words_in(prompt_b)

    for word1, word2 in _ANTONYM_PAIRS:
        if (word1 in words_a and word2 in words_b and word2 not in words_a and word1 not in words_b):
            return True
        if (word2 in words_a and word1 in words_b and word1 not in words_a and word2 not in words_b):
            return True

    return False


def _extract_negated_bases(text: str) -> set:
    lowered = text.lower()
    matches = _PREFIX_PATTERN.findall(lowered)
    return {base for prefix, base in matches}


def _has_negation_prefix_mismatch(prompt_a: str, prompt_b: str) -> bool:
    words_a = set(_simple_tokens(prompt_a))
    words_b = set(_simple_tokens(prompt_b))
    negated_bases_a = _extract_negated_bases(prompt_a)
    negated_bases_b = _extract_negated_bases(prompt_b)

    for base in negated_bases_a:
        if base in words_b and base not in negated_bases_b:
            return True
    for base in negated_bases_b:
        if base in words_a and base not in negated_bases_a:
            return True
    return False


def _is_time_sensitive(prompt: str) -> bool:
    return bool(_TIME_SENSITIVE_PATTERN.search(prompt))


def _candidate_rejections(prompt: str, cached_prompt: str, session_id, cached_session_id) -> list:
    """Booleans in guard order: numeric ID, session, category, antonym, negation prefix, order/negation."""
    incoming_entities = _extract_entities(prompt)
    cached_entities = _extract_entities(cached_prompt)
    entity_mismatch = bool(incoming_entities or cached_entities) and incoming_entities != cached_entities
    needs_session = bool(_private_entities(prompt))
    session_mismatch = needs_session and (session_id is None or cached_session_id != session_id)
    return [
        entity_mismatch,
        (not entity_mismatch) and session_mismatch,
        _has_category_mismatch(prompt, cached_prompt),
        _has_antonym_mismatch(prompt, cached_prompt),
        _has_negation_prefix_mismatch(prompt, cached_prompt),
        _has_order_or_negation_mismatch(prompt, cached_prompt),
    ]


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

        if any(_candidate_rejections(prompt, cached_prompt, session_id, metadata.get("session_id"))):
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
