"""
Knowledge graph / RAG prototype (hackathon script).

Builds a small in-memory vector index over Quant StackExchange Q&A rows and runs
one example query.

Prereqs (example):
  pip install pandas beautifulsoup4 llama-index openai

Usage:
  export OPENAI_API_KEY="..."
  python api/build_knowledge_graph.py --input api/quant_stackexchange_data_all.csv --limit 200
"""

from __future__ import annotations

import argparse
import os
from dataclasses import dataclass

import pandas as pd
from bs4 import BeautifulSoup


@dataclass(frozen=True)
class RowDoc:
    doc_id: str
    text: str


def _strip_html(text: str) -> str:
    return BeautifulSoup(str(text or ""), "html.parser").get_text(" ", strip=True)


def load_docs(csv_path: str, limit: int) -> list[RowDoc]:
    df = pd.read_csv(csv_path)
    if limit > 0:
        df = df.head(limit)

    required = {"Title", "Link", "Question"}
    missing = sorted(required - set(df.columns))
    if missing:
        raise ValueError(f"Missing required columns in {csv_path}: {missing}")

    docs: list[RowDoc] = []
    for idx, row in df.iterrows():
        title = str(row.get("Title", "") or "")
        link = str(row.get("Link", "") or "")
        question = _strip_html(row.get("Question", ""))

        text = f"Title: {title}\nQuestion: {question}\nLink: {link}\n"
        docs.append(RowDoc(doc_id=str(idx), text=text))

    return docs


def build_index(docs: list[RowDoc]):
    openai_api_key = os.environ.get("OPENAI_API_KEY")
    if not openai_api_key:
        raise RuntimeError("Missing OPENAI_API_KEY env var.")

    try:
        from llama_index.core import Settings
        from llama_index.core import VectorStoreIndex
        from llama_index.core.schema import Document
        from llama_index.embeddings.openai import OpenAIEmbedding
        from llama_index.llms.openai import OpenAI
        from llama_index.vector_stores.in_memory import InMemoryVectorStore
        from llama_index.core import StorageContext
    except ModuleNotFoundError as e:
        raise ModuleNotFoundError(
            "Missing dependencies. Try: pip install llama-index openai"
        ) from e

    Settings.llm = OpenAI(api_key=openai_api_key, model="gpt-4o-mini", temperature=0.1)
    Settings.embed_model = OpenAIEmbedding(api_key=openai_api_key, model="text-embedding-3-small")

    vector_store = InMemoryVectorStore()
    storage_context = StorageContext.from_defaults(vector_store=vector_store)

    llama_docs = [Document(text=d.text, doc_id=d.doc_id) for d in docs]
    return VectorStoreIndex.from_documents(llama_docs, storage_context=storage_context)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="api/quant_stackexchange_data_all.csv")
    parser.add_argument("--limit", type=int, default=200, help="0 = no limit")
    parser.add_argument("--query", default="What are common topics discussed?")
    args = parser.parse_args()

    docs = load_docs(args.input, limit=args.limit)
    index = build_index(docs)

    engine = index.as_query_engine()
    response = engine.query(args.query)
    print(str(response))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

