from __future__ import annotations

from abc import ABC, abstractmethod
from collections import OrderedDict
import hashlib
import logging
import math
import re
import threading
import time

import httpx

from app.ai.query_processor import expand_cross_lingual_tokens
from app.core.config import get_settings

logger = logging.getLogger(__name__)


class EmbeddingProviderError(RuntimeError):
    """Raised when the configured embedding provider fails."""


class EmbeddingProvider(ABC):
    provider_name: str = "abstract"
    model_name: str = "unknown"
    dimensions: int = 384

    @abstractmethod
    def embed_passages(self, texts: list[str]) -> list[list[float]]:
        """Generate normalized vectors for document chunks/passages in batches."""

    @abstractmethod
    def embed_query(self, query: str) -> list[float]:
        """Generate a normalized vector for a student search query."""


class FastEmbedMultilingualProvider(EmbeddingProvider):
    """Local ONNX multilingual embedding provider using intfloat/multilingual-e5-small (384-dim).

    Handles English, Urdu, and cross-lingual queries via E5 asymmetric 'query: ' / 'passage: ' prefixes.
    """

    provider_name = "fastembed"
    _model_lock = threading.Lock()
    _model_cache: dict[str, object] = {}

    def __init__(self, model_name: str = "intfloat/multilingual-e5-small", dimensions: int = 384) -> None:
        self.model_name = model_name
        self.dimensions = dimensions

    def _get_model(self) -> object:
        with self._model_lock:
            cached = self._model_cache.get(self.model_name)
            if cached is not None:
                return cached
            try:
                from fastembed import TextEmbedding

                model = TextEmbedding(model_name=self.model_name)
                self._model_cache[self.model_name] = model
                return model
            except Exception as exc:
                hint = ""
                if "dll load failed" in str(exc).lower() or "onnxruntime" in str(exc).lower():
                    hint = (
                        " (On Windows, install Microsoft Visual C++ Redistributable 2015-2022, "
                        "or switch EMBEDDING_PROVIDER to openai_compatible or local_lexical.)"
                    )
                raise EmbeddingProviderError(
                    f"Failed to initialize FastEmbed model '{self.model_name}': {exc}{hint}"
                ) from exc

    def _format_passage(self, text: str) -> str:
        if "e5" in self.model_name.lower() and not text.startswith("passage:"):
            return f"passage: {text}"
        return text

    def _format_query(self, query: str) -> str:
        if "e5" in self.model_name.lower() and not query.startswith("query:"):
            return f"query: {query}"
        return query

    def embed_passages(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        model = self._get_model()
        formatted = [self._format_passage(t) for t in texts]
        try:
            vectors = list(model.embed(formatted, batch_size=32))  # type: ignore[attr-defined]
            return [_normalize_vector([float(x) for x in vec]) for vec in vectors]
        except Exception as exc:
            raise EmbeddingProviderError(f"FastEmbed passage embedding failed: {exc}") from exc

    def embed_query(self, query: str) -> list[float]:
        model = self._get_model()
        formatted = self._format_query(query)
        try:
            vectors = list(model.embed([formatted]))  # type: ignore[attr-defined]
            return _normalize_vector([float(x) for x in vectors[0]])
        except Exception as exc:
            raise EmbeddingProviderError(f"FastEmbed query embedding failed: {exc}") from exc


class OpenAICompatibleEmbeddingProvider(EmbeddingProvider):
    """Calls any OpenAI-compatible /embeddings endpoint (OpenAI, Gemini, OpenRouter, Ollama)."""

    provider_name = "openai_compatible"

    def __init__(
        self,
        *,
        model_name: str,
        api_key: str | None,
        base_url: str | None = None,
        dimensions: int = 384,
        timeout_seconds: float = 30.0,
    ) -> None:
        self.model_name = model_name
        self.api_key = api_key
        self.base_url = (base_url or "https://api.openai.com/v1").rstrip("/")
        self.dimensions = dimensions
        self.timeout_seconds = timeout_seconds

    def _request_embeddings(self, inputs: list[str]) -> list[list[float]]:
        if not inputs:
            return []
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        payload: dict[str, object] = {
            "model": self.model_name,
            "input": inputs,
        }
        if self.dimensions > 0 and "text-embedding-3" in self.model_name:
            payload["dimensions"] = self.dimensions

        last_err: Exception | None = None
        for attempt in range(3):
            try:
                resp = httpx.post(
                    f"{self.base_url}/embeddings",
                    headers=headers,
                    json=payload,
                    timeout=self.timeout_seconds,
                )
                if resp.status_code in (429, 500, 502, 503, 504) and attempt < 2:
                    time.sleep(0.6 * (attempt + 1))
                    continue
                resp.raise_for_status()
                body = resp.json()
                ordered = sorted(body["data"], key=lambda item: item["index"])
                return [
                    _fit_dimension(_normalize_vector([float(v) for v in item["embedding"]]), self.dimensions)
                    for item in ordered
                ]
            except Exception as exc:
                last_err = exc
                if attempt < 2:
                    time.sleep(0.5 * (attempt + 1))
        raise EmbeddingProviderError(f"External embedding API failed: {last_err}")

    def embed_passages(self, texts: list[str]) -> list[list[float]]:
        results: list[list[float]] = []
        batch_size = 32
        for i in range(0, len(texts), batch_size):
            results.extend(self._request_embeddings(texts[i : i + batch_size]))
        return results

    def embed_query(self, query: str) -> list[float]:
        return self._request_embeddings([query])[0]


class LocalLexicalEmbeddingProvider(EmbeddingProvider):
    """Deterministic zero-dependency multilingual concept + character-ngram hash embeddings (384d).

    Used for fast offline automated tests or environments where ONNX/external APIs are unavailable.
    Maps English, Urdu, and Roman Urdu academic terms into a shared semantic hash space.
    """

    provider_name = "local_lexical"

    def __init__(self, model_name: str = "smartstudy-multilingual-hash-384", dimensions: int = 384) -> None:
        self.model_name = model_name
        self.dimensions = dimensions

    def _embed_single(self, text: str) -> list[float]:
        vec = [0.0] * self.dimensions
        expanded_tokens = expand_cross_lingual_tokens(text)

        # Word unigrams (strong weight)
        for tok in expanded_tokens:
            if len(tok) < 2:
                continue
            _add_feature(vec, f"w:{tok}", weight=2.5)
            # Stem prefix for English plurals/verb endings
            if tok.isascii() and len(tok) >= 5:
                _add_feature(vec, f"s:{tok[:5]}", weight=1.2)
            # Character 3-grams for fuzzy Roman Urdu / morphological matching
            if len(tok) >= 3:
                for idx in range(len(tok) - 2):
                    _add_feature(vec, f"c:{tok[idx : idx + 3]}", weight=0.35)

        # Word bigrams (captures phrases like "second law", "quadratic equation", "ohm law")
        for i in range(len(expanded_tokens) - 1):
            a, b = expanded_tokens[i], expanded_tokens[i + 1]
            if len(a) >= 2 and len(b) >= 2:
                _add_feature(vec, f"b:{a}_{b}", weight=2.0)

        return _normalize_vector(vec)

    def embed_passages(self, texts: list[str]) -> list[list[float]]:
        return [self._embed_single(t) for t in texts]

    def embed_query(self, query: str) -> list[float]:
        return self._embed_single(query)


def _add_feature(vec: list[float], feature: str, weight: float) -> None:
    digest = hashlib.blake2b(feature.encode("utf-8"), digest_size=8).digest()
    raw = int.from_bytes(digest, "little")
    bucket = raw % len(vec)
    sign = 1.0 if ((raw >> 31) & 1) == 0 else -1.0
    vec[bucket] += sign * weight


def _normalize_vector(vec: list[float]) -> list[float]:
    norm = math.sqrt(sum(v * v for v in vec))
    if norm <= 1e-12:
        return vec
    return [v / norm for v in vec]


def _fit_dimension(vec: list[float], target_dim: int) -> list[float]:
    if len(vec) == target_dim:
        return vec
    if len(vec) > target_dim:
        return _normalize_vector(vec[:target_dim])
    return vec + [0.0] * (target_dim - len(vec))


def cosine_similarity(vec_a: list[float] | None, vec_b: list[float] | None) -> float:
    if not vec_a or not vec_b or len(vec_a) != len(vec_b):
        return 0.0
    dot = sum(a * b for a, b in zip(vec_a, vec_b))
    norm_a = math.sqrt(sum(a * a for a in vec_a))
    norm_b = math.sqrt(sum(b * b for b in vec_b))
    if norm_a <= 1e-12 or norm_b <= 1e-12:
        return 0.0
    return float(dot / (norm_a * norm_b))


# Small LRU query embedding cache to speed up repeated/similar queries
_query_cache_lock = threading.Lock()
_query_cache: OrderedDict[tuple[str, str, str], list[float]] = OrderedDict()
_QUERY_CACHE_MAX = 256


def get_cached_query_embedding(provider: EmbeddingProvider, query: str) -> list[float]:
    key = (provider.provider_name, provider.model_name, query)
    with _query_cache_lock:
        if key in _query_cache:
            _query_cache.move_to_end(key)
            return _query_cache[key]
    vec = provider.embed_query(query)
    with _query_cache_lock:
        _query_cache[key] = vec
        if len(_query_cache) > _QUERY_CACHE_MAX:
            _query_cache.popitem(last=False)
    return vec


def clear_embedding_cache() -> None:
    with _query_cache_lock:
        _query_cache.clear()


def get_embedding_provider() -> EmbeddingProvider:
    settings = get_settings()
    provider_key = settings.EMBEDDING_PROVIDER.lower()
    if provider_key == "fastembed":
        return FastEmbedMultilingualProvider(
            model_name=settings.EMBEDDING_MODEL,
            dimensions=settings.EMBEDDING_DIMENSIONS,
        )
    if provider_key == "openai_compatible":
        return OpenAICompatibleEmbeddingProvider(
            model_name=settings.EMBEDDING_MODEL,
            api_key=settings.EMBEDDING_API_KEY or settings.LLM_API_KEY,
            base_url=settings.EMBEDDING_BASE_URL or settings.LLM_BASE_URL,
            dimensions=settings.EMBEDDING_DIMENSIONS,
            timeout_seconds=settings.LLM_TIMEOUT_SECONDS,
        )
    return LocalLexicalEmbeddingProvider(
        model_name=settings.EMBEDDING_MODEL or "smartstudy-multilingual-hash-384",
        dimensions=settings.EMBEDDING_DIMENSIONS,
    )
