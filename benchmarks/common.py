"""Loads the repo's real app/cache.py, with the embedder pointed at a local model folder.
Env: GATEWAY_DIR = path to ecollm-proxy/gateway. MINILM_DIR = model folder (omit to use the repo's fastembed)."""
import os, sys, types, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
GW = os.path.abspath(os.getenv("GATEWAY_DIR", os.path.join(HERE, "..", "gateway")))
sys.path[:0] = [HERE, GW]
os.environ.setdefault("ANONYMIZED_TELEMETRY", "False")
os.environ["SIMILARITY_THRESHOLD"] = "0.90"
import app
if os.getenv("MINILM_DIR"):
    import local_embed
    m = types.ModuleType("app.embeddings"); m.embed_text = local_embed.embed_text; sys.modules["app.embeddings"] = m
_cwd = os.getcwd(); os.chdir(tempfile.mkdtemp())      # cache.py opens ./data/chroma_db: keep it throwaway
import app.cache as C
os.chdir(_cwd)
import chromadb
C._collection = chromadb.EphemeralClient().get_or_create_collection("bench", metadata={"hnsw:space": "cosine"})
embed = C.embed_text

GUARDS = ["time-sensitive bypass", "numeric ID", "session", "country/state", "antonym", "negation prefix", "order/negation"]
def rejects(a, b):
    """Which guards would reject cached prompt a for incoming prompt b (two different sessions)."""
    ea, eb = C._extract_entities(a), C._extract_entities(b)
    return [C._is_time_sensitive(b), bool(ea or eb) and ea != eb, bool(eb) and ea == eb,
            C._has_category_mismatch(b, a), C._has_antonym_mismatch(b, a),
            C._has_negation_prefix_mismatch(b, a), C._has_order_or_negation_mismatch(b, a)]

if hasattr(C, "_candidate_rejections"):          # patched gateway: use its own per-candidate logic
    def rejects(a, b):
        return [C._is_time_sensitive(b)] + list(C._candidate_rejections(b, a, "s2", "s1"))
