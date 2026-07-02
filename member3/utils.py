"""
Utility functions for parsing, text analysis, and NLP model management.
"""
import re
import logging
from datetime import datetime
from typing import Optional, Tuple, Set
import spacy
from dateutil import parser as date_parser
from rapidfuzz import fuzz

from member3.config import SPACY_MODEL

logger = logging.getLogger(__name__)

# Cached spaCy model
_nlp_cache = None

def get_nlp() -> spacy.language.Language:
    """
    Returns a cached spaCy NLP instance. If the model is not downloaded,
    attempts to download it. If downloading fails, falls back to a blank English model
    to ensure the application never crashes in production.
    """
    global _nlp_cache
    if _nlp_cache is not None:
        return _nlp_cache

    try:
        _nlp_cache = spacy.load(SPACY_MODEL)
    except OSError:
        logger.warning(f"spaCy model '{SPACY_MODEL}' not found. Attempting to download...")
        try:
            from spacy.cli import download
            download(SPACY_MODEL)
            _nlp_cache = spacy.load(SPACY_MODEL)
        except Exception as e:
            logger.error(f"Failed to download spaCy model: {e}. Falling back to blank model.")
            _nlp_cache = spacy.blank("en")
    
    return _nlp_cache

def parse_date(date_str: Optional[str], default_present: datetime = None) -> Optional[datetime]:
    """
    Parses a string date into a datetime object.
    Supports formats like "June 2021", "2021-06-01", "06/2021".
    Treats empty, "Present", "Current", "Now", "Ongoing" as default_present.
    """
    if default_present is None:
        default_present = datetime.now()

    if not date_str:
        return default_present

    cleaned = str(date_str).strip().lower()
    if cleaned in {"present", "current", "now", "ongoing", "active", "today", ""}:
        return default_present

    # Common edge cases
    try:
        # date_parser handles most standard formats
        parsed = date_parser.parse(cleaned, fuzzy=True)
        return parsed
    except (ValueError, TypeError, OverflowError):
        # Fallback regex for YYYY or MM/YYYY if parser fails
        year_match = re.search(r"\b(19\d{2}|20\d{2})\b", cleaned)
        if year_match:
            year = int(year_match.group(1))
            # Try to find month
            month_match = re.search(r"\b(0?[1-9]|1[0-2])\b", cleaned)
            month = int(month_match.group(1)) if month_match else 1
            try:
                return datetime(year, month, 1)
            except ValueError:
                pass
        return None

def compute_similarity(str1: str, str2: str) -> float:
    """
    Computes semantic-ish string similarity using RapidFuzz.
    Returns a score between 0.0 and 1.0.
    """
    if not str1 or not str2:
        return 0.0
    return float(fuzz.token_sort_ratio(str1, str2) / 100.0)

def extract_numbers_and_metrics(text: str, regex_pattern: str) -> Set[str]:
    """
    Extracts matches for quantitative metrics and numbers from a text block.
    """
    if not text:
        return set()
    return set(re.findall(regex_pattern, text, re.IGNORECASE))

def count_words(text: str) -> int:
    """
    Returns word count for a block of text, stripping extra whitespace.
    """
    if not text:
        return 0
    return len(text.strip().split())
