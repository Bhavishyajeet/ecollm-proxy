import sys, types, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import local_embed
m = types.ModuleType("app.embeddings"); m.embed_text = local_embed.embed_text; sys.modules["app.embeddings"] = m
