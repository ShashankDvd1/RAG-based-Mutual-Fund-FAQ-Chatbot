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
        print(f"Loading local ONNX embedding model: {settings.EMBEDDING_MODEL} (production mode)...")
        from fastembed import TextEmbedding
        from langchain_core.embeddings import Embeddings

        model = TextEmbedding(model_name=settings.EMBEDDING_MODEL)

        class FastEmbedWrapper(Embeddings):
            def embed_documents(self, texts: list[str]) -> list[list[float]]:
                return [vec.tolist() for vec in model.embed(texts)]

            def embed_query(self, text: str) -> list[float]:
                return list(model.embed([text]))[0].tolist()

        return FastEmbedWrapper()
