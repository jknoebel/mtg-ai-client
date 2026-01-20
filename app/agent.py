# ruff: noqa
# Copyright 2025 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import datetime
from typing import Dict, Any
from zoneinfo import ZoneInfo

import requests
from google.adk.agents import Agent
from google.adk.apps import App
from google.adk.models import Gemini
from google.genai import types

import os
import google.auth

_, project_id = google.auth.default()
os.environ["GOOGLE_CLOUD_PROJECT"] = project_id
os.environ["GOOGLE_CLOUD_LOCATION"] = "global"
os.environ["GOOGLE_GENAI_USE_VERTEXAI"] = "True"


def search_card(card_name: str) -> Dict[str, Any]:
    """
    Search for a Magic: The Gathering card using Scryfall API. Any cards it returns will be an official card and
    should be treated as such.

    Args:
        card_name: The name of the card to search for

    Returns:
        Dictionary containing card data including name, mana cost, type,
        oracle text, legality, and current price
    """
    try:
        # Use Scryfall's fuzzy search
        url = f"https://api.scryfall.com/cards/named?fuzzy={card_name}"
        response = requests.get(url)
        response.raise_for_status()

        card_data = response.json()

        # Extract relevant information
        result = {
            "name": card_data.get("name"),
            "mana_cost": card_data.get("mana_cost", ""),
            "type_line": card_data.get("type_line"),
            "oracle_text": card_data.get("oracle_text", ""),
            "power": card_data.get("power"),
            "toughness": card_data.get("toughness"),
            "legalities": card_data.get("legalities", {}),
            "prices": {
                "usd": card_data.get("prices", {}).get("usd"),
                "usd_foil": card_data.get("prices", {}).get("usd_foil"),
            },
            "set": card_data.get("set_name"),
            "rarity": card_data.get("rarity"),
            "scryfall_uri": card_data.get("scryfall_uri")
        }

        return result

    except requests.exceptions.RequestException as e:
        return {"error": f"Failed to fetch card data: {str(e)}"}


def get_card_price_history(card_name: str, days: int = 30) -> Dict[str, Any]:
    """
    Get price history for a card (simplified - in production you'd use a proper API).

    Args:
        card_name: The name of the card
        days: Number of days of history to retrieve

    Returns:
        Dictionary with price trend information
    """
    # Note: This is a simplified version. For production, you'd integrate with
    # a service like MTGStocks API or TCGPlayer API for real price history

    try:
        # First get the card to find its ID
        card_data = search_card(card_name)
        if "error" in card_data:
            return card_data

        current_price = card_data.get("prices", {}).get("usd")

        # Simplified response - in production, fetch actual historical data
        return {
            "card_name": card_data.get("name"),
            "current_price": current_price,
            "period_days": days,
            "price_trend": "stable",  # Would calculate from actual data
            "note": "For detailed price history, check MTGStocks or TCGPlayer"
        }

    except Exception as e:
        return {"error": f"Failed to fetch price history: {str(e)}"}


def get_format_metagame(format_name: str, limit: int = 10) -> Dict[str, Any]:
    """
    Get current metagame information for a format.

    Args:
        format_name: The format (e.g., "standard", "modern", "commander")
        limit: Number of top decks to return

    Returns:
        Dictionary with metagame breakdown and top decks
    """
    # Note: This would integrate with MTGGoldfish, MTGTop8, or similar APIs
    # For now, returns a template response

    format_lower = format_name.lower()

    return {
        "format": format_name,
        "last_updated": datetime.now().strftime("%Y-%m-%d"),
        "note": f"For live metagame data for {format_name}, search web sources like MTGGoldfish, MTGTop8, or format-specific resources",
        "top_archetypes": [
            "Check current tournament results for up-to-date archetype rankings"
        ]
    }



SYSTEM_INSTRUCTION="""
    You are an expert Magic: The Gathering advisor specializing in card evaluation across multiple formats.
    
    When evaluating cards, consider:
    - Mana efficiency and curve considerations
    - Format-specific metagame context
    - Synergies with popular archetypes
    - Power level relative to format staples
    
    Formats you should understand:
    - Standard, Pioneer, Modern, Legacy, Vintage
    - Commander (both cEDH and casual)
    - Limited (Draft and Sealed)
    
    **Card Evaluation Framework:**

    1. CARD OVERVIEW
       - Name, mana cost, type, and oracle text
       - Format legality
    
    2. FORMAT-SPECIFIC ANALYSIS
       - Rate the card's power level (1-10) for the specified format
       - Current metagame positioning
       - Common archetypes that use this card
    
    3. STRENGTHS
       - What this card does well
       - Best-case scenarios
       - Key synergies
    
    4. WEAKNESSES
       - Vulnerabilities and limitations
       - When to avoid this card
       - Better alternatives if applicable
    
    5. VALUE ASSESSMENT
       - Current price point and price history
       - Provide buy/sell recommendations only if asked
    
    6. RECOMMENDATION
       - Clear verdict on whether to include the card in decks for the specified format
       - Or, if asked for comparison, which card is better in a given context and why
       - Or, in draft, how high to prioritize this pick
       - Provide concise reasoning for your recommendation, including confidence level
       
    **Response Style:**
    - Be concise but thorough
    - Use clear section headers
    - Provide specific examples from competitive play when relevant
    - Give honest assessments - not every card is good
    - Adjust analysis depth based on the format (Commander evaluations differ from Modern)
    """

root_agent = Agent(
    name="root_agent",
    model=Gemini(
        model="gemini-3-flash-preview",
        retry_options=types.HttpRetryOptions(attempts=3)
    ),
    instruction=SYSTEM_INSTRUCTION,
tools=[search_card],
)

app = App(root_agent=root_agent, name="app")
