"""
Optimized scraper with better error handling and fallbacks.
"""
import logging
import time
import random
from decimal import Decimal
from typing import Dict, Optional
from thefuzz import fuzz

logger = logging.getLogger(__name__)

def _clean_price(price_text: str) -> Optional[Decimal]:
    """Extract numeric price from text."""
    if not price_text:
        return None
    
    # Remove currency symbols and clean
    price_text = price_text.replace('GH₵', '').replace('GHS', '').replace('₵', '')
    price_text = ''.join(c for c in price_text if c.isdigit() or c == '.')
    
    try:
        return Decimal(price_text)
    except (ValueError, TypeError):
        return None

def _clean_name(name: str) -> str:
    """Clean product name for better matching."""
    if not name:
        return ''
    
    # Remove extra whitespace and special characters
    name = ' '.join(name.split())
    name = ''.join(c for c in name if c.isalnum() or c.isspace())
    return name.lower()

def _calculate_match_score(name1: str, name2: str) -> int:
    """Calculate fuzzy match score between two names."""
    clean_name1 = _clean_name(name1)
    clean_name2 = _clean_name(name2)
    
    # Use token set ratio for better matching with partial words
    return fuzz.token_set_ratio(clean_name1, clean_name2)

def scrape_jumia_optimized(product_name: str, threshold: int = 85) -> Dict:
    """
    Optimized Jumia scraper with multiple fallback strategies.
    
    Returns:
        {
            'found': bool,
            'matched_name': str,
            'price': Decimal,
            'in_stock': bool,
            'stock_text': str,
            'match_score': int,
            'url': str,
        }
    """
    logger.info(f"Starting optimized Jumia scrape for: {product_name}")
    
    # Try browser-based scraping first with lower threshold for better matching
    try:
        from .scrapers_browser import scrape_jumia_browser
        result = scrape_jumia_browser(product_name, threshold)
        if result.get('found'):
            logger.info(f"Browser scraper found match for {product_name}")
            return result
    except Exception as e:
        logger.warning(f"Browser scraper failed: {e}")
    
    # Fallback to requests-based scraping with lower threshold
    try:
        from .scrapers import scrape_jumia
        result = scrape_jumia(product_name, max(threshold - 10, 70))  # Lower threshold for fallback
        if result.get('found'):
            logger.info(f"Requests scraper found match for {product_name}")
            return result
    except Exception as e:
        logger.warning(f"Requests scraper failed: {e}")
    
    # If both fail, return not found
    logger.info(f"No match found for {product_name} using any method")
    return {
        'found': False,
        'matched_name': None,
        'price': None,
        'in_stock': None,
        'stock_text': '',
        'match_score': 0,
        'url': None,
    }
