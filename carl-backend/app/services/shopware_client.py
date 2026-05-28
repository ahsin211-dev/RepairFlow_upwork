"""Shop-Ware API client (placeholder with mock data for local development)."""

from typing import Any

import httpx

from app.config import get_settings


class ShopwareClient:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.base_url = self.settings.shopware_api_url.rstrip("/")
        self.api_key = self.settings.shopware_api_key

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Accept": "application/json",
            "Content-Type": "application/json",
        }

    async def fetch_repair_orders_needing_estimate(self) -> list[dict[str, Any]]:
        """Fetch ROs with status 'Needs Estimate' from Shop-Ware."""
        if not self.api_key:
            return self._mock_repair_orders()

        url = f"{self.base_url}/v1/repair_orders"
        params = {"status": "Needs Estimate"}
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(
                url, headers=self._headers(), params=params
            )
            response.raise_for_status()
            data = response.json()
            if isinstance(data, list):
                return data
            return data.get("repair_orders", data.get("data", []))

    def _mock_repair_orders(self) -> list[dict[str, Any]]:
        return [
            {
                "id": "SW-RO-1001",
                "status": "Needs Estimate",
                "customer": {
                    "name": "Jane Smith",
                    "email": "jane@example.com",
                    "phone": "555-0100",
                },
                "vehicle": {
                    "vin": "1HGCM82633A004352",
                    "year": 2019,
                    "make": "Honda",
                    "model": "Accord",
                    "mileage": 62400,
                    "license_plate": "ABC1234",
                },
                "inspection_notes": "Front brakes worn; rear pads at 30%.",
                "technician_findings": [
                    {
                        "category": "Brakes",
                        "description": "Front pads below 3mm",
                        "severity": "high",
                    },
                    {
                        "category": "Brakes",
                        "description": "Rear pads at 30% remaining",
                        "severity": "medium",
                    },
                ],
            },
            {
                "id": "SW-RO-1002",
                "status": "Needs Estimate",
                "customer": {
                    "name": "John Doe",
                    "email": "john@example.com",
                    "phone": "555-0200",
                },
                "vehicle": {
                    "vin": "5YJSA1E47HF000001",
                    "year": 2017,
                    "make": "Tesla",
                    "model": "Model S",
                    "mileage": 89000,
                    "license_plate": "EV4LIFE",
                },
                "inspection_notes": "Customer reports AC not cooling.",
                "technician_findings": [
                    {
                        "category": "HVAC",
                        "description": "Low refrigerant; leak test recommended",
                        "severity": "medium",
                    },
                ],
            },
        ]
