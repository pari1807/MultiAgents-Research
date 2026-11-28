import asyncio
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from config import get_settings
from core.llm_client import LLMClient
from core.schemas import QueryPlan, SubQuery

settings = get_settings()
settings.llm_provider = "ollama"
settings.ollama_model = "qwen3:4b"

prompt = (
    "You are a query agent. Given a research question, output a JSON object with: "
    "'research_question' and 'sub_queries' (list of objects with 'query_id', 'query', 'theme', 'search_intent'). "
    "Output ONLY valid JSON."
)

llm = LLMClient(settings)
agent = llm.create_agent("QueryAgent", prompt)

async def main():
    try:
        res = await llm.run_structured(
            agent,
            {"research_question": "How does chunk size in RAG affect retrieval latency and factual hallucination?"},
            QueryPlan
        )
        print("SUCCESS! QueryPlan created with Qwen3:4b:")
        print(res.model_dump_json(indent=2))
    except Exception as e:
        print("FAILED with Qwen3:4b:", type(e).__name__, e)

asyncio.run(main())
