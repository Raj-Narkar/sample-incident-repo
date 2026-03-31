"""
tax_service_client.py
──────────────────────
HTTP client for the external tax-service.
"""
from __future__ import annotations

import logging
import time
from typing import Optional

import httpx

log = logging.getLogger(__name__)

MAX_RETRIES = 3
RETRY_BACKOFF_MS = 500


class TaxServiceUnavailableError(Exception):
    """Raised when tax-service is unreachable after all retries."""
    pass


class TaxServiceClient:
    def __init__(self, base_url: str, timeout_ms: int = 5000):
        self.base_url = base_url
        self.timeout = timeout_ms / 1000.0

    def get_quote(self, amount: float, region: str) -> Optional[dict]:
        """
        Request a tax quote.
        Returns None on failure — callers must guard against None.

        Known issue (v4.8.1): the null return is not guarded in PaymentOrchestrator.
        This causes an unhandled AttributeError when tax-service is down.
        """
        last_exc = None
        for attempt in range(1, MAX_RETRIES + 1):
            try:
                resp = httpx.get(
                    f"{self.base_url}/v1/tax/quote",
                    params={"amount": amount, "region": region},
                    timeout=self.timeout,
                )
                resp.raise_for_status()
                return resp.json()
            except httpx.TimeoutException as exc:
                log.warning("tax-service timeout attempt=%d/%d: %s", attempt, MAX_RETRIES, exc)
                last_exc = exc
                time.sleep(RETRY_BACKOFF_MS / 1000.0)
            except httpx.ConnectError as exc:
                log.error("tax-service connection refused attempt=%d: %s", attempt, exc)
                last_exc = exc
                break  # no point retrying a connection refused
            except Exception as exc:
                log.error("tax-service unexpected error: %s", exc)
                last_exc = exc
                break

        log.error("tax-service returning null after %d retries — last_error=%s", MAX_RETRIES, last_exc)
        return None  # ← this None propagates to PaymentOrchestrator.calculate_total()
