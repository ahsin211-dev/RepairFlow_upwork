"""Shop-Ware API client (placeholder with mock data for MVP)."""

from dataclasses import dataclass, field
from typing import Any

import httpx

from app.config import Settings


@dataclass
class ShopwareRepairOrderPayload:
    external_id: str
    status: str
    customer_name: str | None = None
    customer_email: str | None = None
    customer_phone: str | None = None
    vehicle: dict[str, Any] = field(default_factory=dict)
    technician_notes: list[dict[str, str]] = field(default_factory=list)


NEEDS_ESTIMATE_STATUS = "Needs Estimate"


class ShopwareClient:
    """REST client for Shop-Ware repair orders."""

    def __init__(self, settings: Settings) -> None:
        self._base_url = settings.shopware_api_url.rstrip("/")
        self._api_key = settings.shopware_api_key

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self._api_key}",
            "Accept": "application/json",
        }

    def _use_mock(self) -> bool:
        key = (self._api_key or "").strip()
        return not key or key.startswith("your-")

    async def fetch_repair_orders_needing_estimate(self) -> list[ShopwareRepairOrderPayload]:
        """
        Poll Shop-Ware for ROs with status 'Needs Estimate'.
        Falls back to mock payloads when API key is unset (local dev).
        """
        if self._use_mock():
            return self._mock_orders()

        url = f"{self._base_url}/v1/repair_orders"
        params = {"status": NEEDS_ESTIMATE_STATUS}
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(url, headers=self._headers(), params=params)
            response.raise_for_status()
            data = response.json()
        return [self._parse_order(item) for item in data.get("repair_orders", data)]

    def _parse_order(self, item: dict[str, Any]) -> ShopwareRepairOrderPayload:
        return ShopwareRepairOrderPayload(
            external_id=str(item.get("id", item.get("external_id", ""))),
            status=item.get("status", NEEDS_ESTIMATE_STATUS),
            customer_name=item.get("customer", {}).get("name") if isinstance(item.get("customer"), dict) else item.get("customer_name"),
            customer_email=item.get("customer", {}).get("email") if isinstance(item.get("customer"), dict) else item.get("customer_email"),
            customer_phone=item.get("customer", {}).get("phone") if isinstance(item.get("customer"), dict) else item.get("customer_phone"),
            vehicle=item.get("vehicle", {}),
            technician_notes=item.get("technician_notes", item.get("findings", [])),
        )

    def _mock_orders(self) -> list[ShopwareRepairOrderPayload]:
        return [
            ShopwareRepairOrderPayload(
                external_id="SW-RO-1001",
                status=NEEDS_ESTIMATE_STATUS,
                customer_name="Jane Driver",
                customer_email="jane@example.com",
                customer_phone="555-0100",
                vehicle={
                    "vin": "1HGBH41JXMN109186",
                    "year": 2019,
                    "make": "Honda",
                    "model": "Civic",
                    "mileage": 84200,
                },
                technician_notes=[
                    {
                        "note_type": "inspection",
                        "content": "Front brakes metal-to-metal. Rotors scored. Recommend pads and rotors.",
                    },
                    {
                        "note_type": "inspection",
                        "content": "Engine air filter dirty. Cabin filter restricted.",
                    },
                ],
            ),
            ShopwareRepairOrderPayload(
                external_id="SW-RO-1002",
                status=NEEDS_ESTIMATE_STATUS,
                customer_name="Bob Fleet",
                customer_email="bob@example.com",
                vehicle={
                    "vin": "5YJSA1E14HF000001",
                    "year": 2017,
                    "make": "Tesla",
                    "model": "Model S",
                    "mileage": 120500,
                },
                technician_notes=[
                    {
                        "note_type": "inspection",
                        "content": "12V battery weak. Coolant level low. No obvious leaks.",
                    },
                ],
            ),
        ]
