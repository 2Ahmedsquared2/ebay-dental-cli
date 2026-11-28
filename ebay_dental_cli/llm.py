"""LLM integration for generating listing content from images."""

import base64
import re
from pathlib import Path
from typing import List, Optional

import httpx
from rich.console import Console

from .config import Settings
from .models import ListingGeneration

console = Console()

RESTRICTED_DENTAL_ITEMS = [
    "prescription",
    "rx only",
    "anesthetic",
    "anesthesia",
    "needle",
    "syringe",
    "implant",
    "x-ray unit",
    "xray unit",
    "radiograph unit",
    "amalgam",
    "mercury",
]

CONSUMABLE_KEYWORDS = [
    "glove",
    "mask",
    "gauze",
    "cotton",
    "swab",
    "tip",
    "bur",
    "drill bit",
    "composite",
    "bonding",
    "cement",
    "etchant",
    "gel",
    "solution",
    "sealant",
]

GENERATION_PROMPT = """You are analyzing a dental supply item for eBay listing. Based on the image(s), generate:

1. A concise, accurate title (max 80 characters) including brand, model, type, and key features
2. A detailed description highlighting condition, features, contents, and what's included
3. The condition (NEW, USED_EXCELLENT, USED_GOOD, etc.)
4. Item specifics as key-value pairs (Brand, Model, Type, Material, Size, Quantity, etc.)
5. Any warnings if this appears to be a restricted dental item (prescription devices, anesthetics, needles/syringes, implants, X-ray units, amalgam)
6. Whether an expiration date is visible (required for consumables like gloves, composites, bonding agents)

Return JSON format:
{
  "title": "80-char title",
  "description": "detailed description",
  "condition": "NEW",
  "item_specifics": {"Brand": "...", "Model": "...", ...},
  "warnings": ["list any restrictions"],
  "expiration_date_visible": true/false,
  "is_consumable": true/false
}"""


class LLMGenerator:
    """Generate listing content using vision LLMs."""

    def __init__(self, settings: Settings):
        self.settings = settings
        self.provider = settings.llm_provider

    def _encode_image(self, image_path: Path) -> str:
        """Encode image to base64."""
        with open(image_path, "rb") as f:
            return base64.b64encode(f.read()).decode("utf-8")

    async def generate_listing(
        self, image_paths: List[Path], dry_run: bool = False
    ) -> ListingGeneration:
        """Generate listing content from images."""
        if dry_run or not self.provider:
            return self._dry_run_generation()

        if self.provider == "xai":
            return await self._generate_xai(image_paths)
        elif self.provider == "openai":
            return await self._generate_openai(image_paths)
        elif self.provider == "anthropic":
            return await self._generate_anthropic(image_paths)
        else:
            raise ValueError(f"Unknown LLM provider: {self.provider}")

    def _dry_run_generation(self) -> ListingGeneration:
        """Return stub data for dry-run mode."""
        return ListingGeneration(
            title="[DRY RUN] Dental Supply Item - Brand Model Name",
            description="[DRY RUN] This is a placeholder description. Enable LLM provider to generate real content.",
            condition="NEW",
            item_specifics={
                "Brand": "Example Brand",
                "Type": "Dental Instrument",
                "Condition": "New",
            },
            warnings=[],
            requires_expiration_date=False,
        )

    async def _generate_xai(self, image_paths: List[Path]) -> ListingGeneration:
        """Generate using xAI Grok."""
        if not self.settings.xai_api_key:
            raise ValueError("XAI_API_KEY not set")

        url = "https://api.x.ai/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.settings.xai_api_key}",
            "Content-Type": "application/json",
        }

        content = [{"type": "text", "text": GENERATION_PROMPT}]
        for img_path in image_paths:
            encoded = self._encode_image(img_path)
            content.append(
                {
                    "type": "image_url",
                    "image_url": {"url": f"data:image/jpeg;base64,{encoded}"},
                }
            )

        payload = {
            "model": "grok-2-vision-1212",
            "messages": [{"role": "user", "content": content}],
            "temperature": 0.3,
        }

        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(url, headers=headers, json=payload)
            response.raise_for_status()
            result = response.json()

        return self._parse_llm_response(result["choices"][0]["message"]["content"])

    async def _generate_openai(self, image_paths: List[Path]) -> ListingGeneration:
        """Generate using OpenAI."""
        if not self.settings.openai_api_key:
            raise ValueError("OPENAI_API_KEY not set")

        url = "https://api.openai.com/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.settings.openai_api_key}",
            "Content-Type": "application/json",
        }

        content = [{"type": "text", "text": GENERATION_PROMPT}]
        for img_path in image_paths:
            encoded = self._encode_image(img_path)
            content.append(
                {
                    "type": "image_url",
                    "image_url": {"url": f"data:image/jpeg;base64,{encoded}"},
                }
            )

        payload = {
            "model": "gpt-4o",
            "messages": [{"role": "user", "content": content}],
            "temperature": 0.3,
        }

        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(url, headers=headers, json=payload)
            response.raise_for_status()
            result = response.json()

        return self._parse_llm_response(result["choices"][0]["message"]["content"])

    async def _generate_anthropic(
        self, image_paths: List[Path]
    ) -> ListingGeneration:
        """Generate using Anthropic Claude."""
        if not self.settings.anthropic_api_key:
            raise ValueError("ANTHROPIC_API_KEY not set")

        url = "https://api.anthropic.com/v1/messages"
        headers = {
            "x-api-key": self.settings.anthropic_api_key,
            "anthropic-version": "2023-06-01",
            "Content-Type": "application/json",
        }

        content = []
        for img_path in image_paths:
            encoded = self._encode_image(img_path)
            media_type = "image/jpeg"
            if img_path.suffix.lower() == ".png":
                media_type = "image/png"
            content.append(
                {
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": media_type,
                        "data": encoded,
                    },
                }
            )
        content.append({"type": "text", "text": GENERATION_PROMPT})

        payload = {
            "model": "claude-3-5-sonnet-20241022",
            "max_tokens": 2048,
            "messages": [{"role": "user", "content": content}],
            "temperature": 0.3,
        }

        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(url, headers=headers, json=payload)
            response.raise_for_status()
            result = response.json()

        return self._parse_llm_response(result["content"][0]["text"])

    def _parse_llm_response(self, response_text: str) -> ListingGeneration:
        """Parse LLM response into ListingGeneration."""
        import json

        json_match = re.search(r"\{.*\}", response_text, re.DOTALL)
        if not json_match:
            raise ValueError(f"Could not parse JSON from LLM response: {response_text}")

        data = json.loads(json_match.group())

        warnings = data.get("warnings", [])
        is_consumable = data.get("is_consumable", False)
        expiration_visible = data.get("expiration_date_visible", False)

        title_lower = data["title"].lower()
        desc_lower = data["description"].lower()
        combined_text = f"{title_lower} {desc_lower}"

        for keyword in RESTRICTED_DENTAL_ITEMS:
            if keyword in combined_text:
                warnings.append(
                    f"⚠️  Possibly restricted: contains '{keyword}' - verify eBay dental equipment policy"
                )

        requires_exp_date = False
        for keyword in CONSUMABLE_KEYWORDS:
            if keyword in combined_text:
                is_consumable = True
                break

        if is_consumable and not expiration_visible:
            warnings.append(
                "⚠️  Consumable item without visible expiration date - may be required"
            )
            requires_exp_date = True

        return ListingGeneration(
            title=data["title"][:80],
            description=data["description"],
            condition=data.get("condition", "NEW"),
            item_specifics=data.get("item_specifics", {}),
            warnings=warnings,
            requires_expiration_date=requires_exp_date,
        )
