"""Shared HTTP client, polite rate limiting, retry/backoff, hashing, and JSONL writers."""

from __future__ import annotations

import hashlib
import json
import logging
import os
import random
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

try:
    import httpx
except ImportError:  # pragma: no cover - fallback for minimal host Python without httpx
    httpx = None  # type: ignore[assignment]

logger = logging.getLogger(__name__)

DEFAULT_USER_AGENT = (
    "Global-BPD-Evidence-Observatory/1.0 "
    "(Research & Public Health Analytics; mailto:bpd-observatory@example.org)"
)

RETRYABLE_STATUS_CODES = {408, 429, 500, 502, 503, 504}


def utc_now_iso() -> str:
    """Return current UTC timestamp formatted as ISO-8601 with trailing Z."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def compute_content_hash(payload: dict[str, Any] | str) -> str:
    """Compute a deterministic SHA-256 hex digest for a dictionary or string."""
    if isinstance(payload, str):
        raw = payload.encode("utf-8")
    else:
        raw = json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode(
            "utf-8"
        )
    return hashlib.sha256(raw).hexdigest()


class PoliteHttpClient:
    """Polite HTTP client with User-Agent headers, rate limiting, and exponential backoff.

    Uses ``httpx.Client`` when available (standard inside Docker and venv), with a
    lightweight ``urllib`` fallback for bare Python environments.
    """

    def __init__(
        self,
        user_agent: str = DEFAULT_USER_AGENT,
        min_interval_seconds: float = 0.25,
        timeout_seconds: float = 30.0,
        max_retries: int = 4,
        backoff_base_seconds: float = 1.0,
    ) -> None:
        self.user_agent = user_agent
        self.min_interval_seconds = min_interval_seconds
        self.timeout_seconds = timeout_seconds
        self.max_retries = max_retries
        self.backoff_base_seconds = backoff_base_seconds
        self._last_request_ts: float = 0.0
        self._client = (
            httpx.Client(
                timeout=timeout_seconds,
                headers={"User-Agent": user_agent},
                follow_redirects=True,
            )
            if httpx is not None
            else None
        )

    def __enter__(self) -> "PoliteHttpClient":
        return self

    def __exit__(self, *_: Any) -> None:
        self.close()

    def close(self) -> None:
        if self._client is not None:
            self._client.close()

    def _respect_rate_limit(self) -> None:
        if self.min_interval_seconds <= 0:
            return
        elapsed = time.monotonic() - self._last_request_ts
        remaining = self.min_interval_seconds - elapsed
        if remaining > 0:
            time.sleep(remaining)

    def _sleep_backoff(self, attempt: int, retry_after: str | None = None) -> None:
        if retry_after:
            try:
                delay = min(float(retry_after), 30.0)
                time.sleep(delay)
                return
            except ValueError:
                pass
        jitter = random.uniform(0.0, 0.4)
        delay = min(self.backoff_base_seconds * (2**attempt) + jitter, 30.0)
        time.sleep(delay)

    def _request_raw(
        self,
        url: str,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> str:
        merged_headers = {"User-Agent": self.user_agent}
        if headers:
            merged_headers.update(headers)

        last_error: Exception | None = None
        for attempt in range(self.max_retries + 1):
            self._respect_rate_limit()
            self._last_request_ts = time.monotonic()

            if self._client is not None:
                try:
                    resp = self._client.get(url, params=params, headers=merged_headers)
                    if resp.status_code in RETRYABLE_STATUS_CODES:
                        last_error = RuntimeError(f"HTTP {resp.status_code} for {url}")
                        if attempt < self.max_retries:
                            logger.warning(
                                "Retryable HTTP %s for %s (attempt %d/%d)",
                                resp.status_code,
                                url,
                                attempt + 1,
                                self.max_retries,
                            )
                            self._sleep_backoff(attempt, resp.headers.get("Retry-After"))
                            continue
                        resp.raise_for_status()
                    resp.raise_for_status()
                    return resp.text
                except httpx.HTTPStatusError as exc:
                    if exc.response.status_code not in RETRYABLE_STATUS_CODES:
                        raise
                    last_error = exc
                    if attempt < self.max_retries:
                        self._sleep_backoff(attempt, exc.response.headers.get("Retry-After"))
                        continue
                    raise
                except Exception as exc:
                    last_error = exc
                    if attempt < self.max_retries:
                        logger.warning(
                            "HTTP error for %s: %s (attempt %d/%d)",
                            url,
                            exc,
                            attempt + 1,
                            self.max_retries,
                        )
                        self._sleep_backoff(attempt)
                        continue
                    raise
            else:  # pragma: no cover - stdlib fallback
                full_url = url
                if params:
                    query = urllib.parse.urlencode(
                        {k: v for k, v in params.items() if v is not None}, doseq=True
                    )
                    sep = "&" if "?" in url else "?"
                    full_url = f"{url}{sep}{query}"
                req = urllib.request.Request(full_url, headers=merged_headers)
                try:
                    with urllib.request.urlopen(req, timeout=self.timeout_seconds) as resp:
                        return resp.read().decode("utf-8", errors="replace")
                except urllib.error.HTTPError as exc:
                    last_error = exc
                    if exc.code in RETRYABLE_STATUS_CODES and attempt < self.max_retries:
                        logger.warning(
                            "Retryable HTTP %s for %s (attempt %d/%d)",
                            exc.code,
                            full_url,
                            attempt + 1,
                            self.max_retries,
                        )
                        self._sleep_backoff(attempt, exc.headers.get("Retry-After"))
                        continue
                    raise
                except Exception as exc:
                    last_error = exc
                    if attempt < self.max_retries:
                        logger.warning(
                            "HTTP error for %s: %s (attempt %d/%d)",
                            full_url,
                            exc,
                            attempt + 1,
                            self.max_retries,
                        )
                        self._sleep_backoff(attempt)
                        continue
                    raise

        raise RuntimeError(f"Failed to fetch {url}: {last_error}")

    def get_json(
        self,
        url: str,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> Any:
        merged = {"Accept": "application/json"}
        if headers:
            merged.update(headers)
        text = self._request_raw(url, params=params, headers=merged)
        return json.loads(text)

    def get_text(
        self,
        url: str,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> str:
        return self._request_raw(url, params=params, headers=headers)


def write_jsonl(
    records: Iterable[dict[str, Any]],
    output_path: Path,
    source_id: str,
    source_name: str,
    source_url: str,
) -> dict[str, Any]:
    """Atomically write records to a JSONL file and create a provenance manifest."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = output_path.with_suffix(output_path.suffix + ".tmp")

    count = 0
    hasher = hashlib.sha256()
    with tmp_path.open("w", encoding="utf-8") as fh:
        for rec in records:
            line = json.dumps(rec, ensure_ascii=False, sort_keys=True) + "\n"
            fh.write(line)
            hasher.update(line.encode("utf-8"))
            count += 1

    os.replace(tmp_path, output_path)

    manifest = {
        "id": source_id,
        "name": source_name,
        "url": source_url,
        "records_ingested": count,
        "last_fetched": utc_now_iso(),
        "file_path": str(output_path),
        "file_sha256": hasher.hexdigest(),
    }
    manifest_path = output_path.parent / "_manifest.json"
    manifest_tmp = manifest_path.with_suffix(".json.tmp")
    with manifest_tmp.open("w", encoding="utf-8") as mfh:
        json.dump(manifest, mfh, indent=2, ensure_ascii=False)
    os.replace(manifest_tmp, manifest_path)

    logger.info("Wrote %d records for %s to %s", count, source_id, output_path)
    return manifest


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    """Read a JSONL file into a list of dictionaries."""
    if not path.exists():
        return []
    records: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as fh:
        for line in fh:
            stripped = line.strip()
            if stripped:
                records.append(json.loads(stripped))
    return records
