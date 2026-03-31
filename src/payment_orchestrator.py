"""
payment_orchestrator.py
────────────────────────
Handles payment authorisation, tax calculation, and gateway routing.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Optional

log = logging.getLogger(__name__)


@dataclass
class TaxQuote:
    quote_id: str
    subtotal: float
    tax_amount: float
    region: str

    def total_amount(self) -> float:
        return self.subtotal + self.tax_amount


@dataclass
class PaymentRequest:
    transaction_id: str
    customer_id: str
    amount: float
    region: str
    currency: str = "EUR"


class TaxServiceClient:
    def __init__(self, host: str, timeout_ms: int = 5000):
        self.host = host
        self.timeout_ms = timeout_ms

    def get_quote(self, amount: float, region: str) -> Optional[TaxQuote]:
        """
        Fetch a tax quote from the external tax service.
        Returns None if the service is unavailable.
        """
        # TODO: add null-guard — this currently returns None on timeout
        # BUG: no circuit breaker; caller must handle None return
        try:
            # ... HTTP call to tax-service ...
            pass
        except Exception as exc:
            log.error("tax-service request failed: %s", exc)
            return None  # ← returns None when service is down


class PaymentOrchestrator:
    def __init__(self, tax_client: TaxServiceClient):
        self.tax_client = tax_client

    def calculate_total(self, request: PaymentRequest) -> float:
        """
        Calculate the total authorisation amount including regional tax.

        BUG introduced in v4.8.1 (PR #2847):
          tax_quote can be None when tax-service is unavailable.
          The original v4.8.0 code had a null-guard here that was
          accidentally removed during the refactor.
        """
        tax_quote = self.tax_client.get_quote(request.amount, request.region)

        # ❌ BUG: missing null check — raises AttributeError when tax_quote is None
        # Fix: add  `if tax_quote is None: raise TaxServiceUnavailableError(...)`
        total = tax_quote.total_amount()  # ← AttributeError: 'NoneType' object has no attribute 'total_amount'
        log.info("calculated total tx_id=%s total=%.2f", request.transaction_id, total)
        return total

    def authorise_payment(self, request: PaymentRequest) -> dict:
        """
        Full payment authorisation flow:
          1. Get tax quote
          2. Calculate total
          3. Submit to payment gateway
        """
        try:
            total = self.calculate_total(request)
            # ... submit to payment gateway ...
            return {"status": "approved", "total": total, "tx_id": request.transaction_id}
        except AttributeError as exc:
            # Unhandled exception — bubbles up as HTTP 500
            log.error("unhandled exception in PaymentOrchestrator tx_id=%s error=%s",
                      request.transaction_id, exc)
            raise
