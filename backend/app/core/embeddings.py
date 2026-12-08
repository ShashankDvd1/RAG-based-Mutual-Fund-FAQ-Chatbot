import os
from app.core.config import settings

def get_embeddings():
    """
    Return embeddings. Uses local HuggingFaceEmbeddings if sentence-transformers is installed
    (for offline local development/testing), otherwise falls back to hosted
    HuggingFaceInferenceAPIEmbeddings (for production on Render).
    """
    try:
        import sentence_transformers
        from langchain_huggingface import HuggingFaceEmbeddings
        print(f"Loading local embedding model: {settings.EMBEDDING_MODEL} (development mode)...")
        return HuggingFaceEmbeddings(
            model_name=settings.EMBEDDING_MODEL,
            model_kwargs={'device': 'cpu'}
        )
    except ImportError:
        print(f"Loading hosted embedding model: {settings.EMBEDDING_MODEL} (production mode)...")
        import requests
        from langchain_core.embeddings import Embeddings

        api_url = f"https://router.huggingface.co/hf-inference/models/{settings.EMBEDDING_MODEL}"
        api_key = settings.HF_TOKEN.strip() if settings.HF_TOKEN else ""

        class HFRouterEmbeddings(Embeddings):
            def embed_documents(self, texts: list[str]) -> list[list[float]]:
                headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}
                resp = requests.post(
                    api_url,
                    headers=headers,
                    json={"inputs": texts, "options": {"wait_for_model": True}},
                    timeout=30,
                )
                if resp.status_code != 200:
                    raise RuntimeError(f"HF API {resp.status_code}: {resp.text[:300]}")
                data = resp.json()
                if isinstance(data, dict) and "error" in data:
                    raise RuntimeError(f"HF API error: {data['error']}")
                return data

            def embed_query(self, text: str) -> list[float]:
                return self.embed_documents([text])[0]

        return HFRouterEmbeddings()
