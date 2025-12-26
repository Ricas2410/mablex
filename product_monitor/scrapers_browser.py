"""
Browser-based scrapers using Playwright to bypass anti-bot protection.
"""
import logging
import re
from decimal import Decimal
from typing import Dict, Optional
from thefuzz import fuzz

logger = logging.getLogger(__name__)


def _clean_price(price_text: str) -> Optional[Decimal]:
    """Extract numeric price from text."""
    if not price_text:
        return None
    
    # Remove currency symbols and clean
    price_text = re.sub(r'[^\d.,]', '', price_text)
    price_text = price_text.replace(',', '')
    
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
    name = re.sub(r'[^\w\s]', ' ', name)
    return name.lower()


def _calculate_match_score(name1: str, name2: str) -> int:
    """Calculate fuzzy match score between two names with improved logic."""
    clean_name1 = _clean_name(name1)
    clean_name2 = _clean_name(name2)
    
    # First try exact match
    if clean_name1.lower() == clean_name2.lower():
        return 100
    
    # Try token set ratio for better matching with partial words
    token_score = fuzz.token_set_ratio(clean_name1, clean_name2)
    
    # Try partial ratio for substrings
    partial_score = fuzz.partial_ratio(clean_name1, clean_name2)
    
    # Try ratio for overall similarity
    ratio_score = fuzz.ratio(clean_name1, clean_name2)
    
    # Take the highest score
    return max(token_score, partial_score, ratio_score)


def scrape_jumia_browser(product_name: str, threshold: int = 90) -> Dict:
    """
    Scrape Jumia using Playwright browser automation with enhanced anti-detection.
    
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
    logger.info(f"Starting Jumia browser scrape for: {product_name}")
    
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        logger.error("Playwright not installed. Run: playwright install chromium")
        return {
            'found': False,
            'matched_name': None,
            'price': None,
            'in_stock': None,
            'stock_text': '',
            'match_score': 0,
            'url': None,
            'error': 'Playwright not installed',
        }
    
    BASE_URL = "https://www.jumia.com.gh"
    
    try:
        with sync_playwright() as p:
            logger.info("Launching Playwright browser...")
            try:
                # Launch browser with stealth settings to avoid detection
                browser = p.chromium.launch(
                    headless=True,
                    args=[
                        '--disable-blink-features=AutomationControlled',
                        '--disable-dev-shm-usage',
                        '--no-sandbox',
                        '--disable-setuid-sandbox',
                        '--disable-web-security',
                        '--disable-features=IsolateOrigins,site-per-process'
                    ]
                )
            except Exception as e:
                logger.error(f"Failed to launch Playwright browser: {e}", exc_info=True)
                # Try to install browsers
                logger.info("Attempting to install Playwright browsers...")
                import subprocess
                try:
                    subprocess.run(['playwright', 'install', 'chromium'], check=True, capture_output=True)
                    logger.info("Playwright browsers installed successfully")
                    # Try launching again
                    browser = p.chromium.launch(
                        headless=True,
                        args=[
                            '--disable-blink-features=AutomationControlled',
                            '--disable-dev-shm-usage',
                            '--no-sandbox'
                        ]
                    )
                except subprocess.CalledProcessError as install_error:
                    logger.error(f"Failed to install Playwright browsers: {install_error}")
                    return {
                        'found': False,
                        'matched_name': None,
                        'price': None,
                        'in_stock': None,
                        'stock_text': '',
                        'match_score': 0,
                        'url': None,
                        'error': f'Browser launch failed: {str(e)}',
                    }
                except Exception as retry_error:
                    logger.error(f"Still failed to launch after installation: {retry_error}")
                    return {
                        'found': False,
                        'matched_name': None,
                        'price': None,
                        'in_stock': None,
                        'stock_text': '',
                        'match_score': 0,
                        'url': None,
                        'error': f'Browser launch failed: {str(retry_error)}',
                    }
            
            # Enhanced context with realistic settings
            context = browser.new_context(
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                viewport={'width': 1920, 'height': 1080},
                locale='en-GH',
                timezone_id='Africa/Accra',
                geolocation={'longitude': -0.1870, 'latitude': 5.6037},
                permissions=['geolocation'],
                extra_http_headers={
                    'Accept-Language': 'en-GH,en;q=0.9',
                    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8',
                    'Referer': BASE_URL,
                    'DNT': '1'
                }
            )
            page = context.new_page()
            
            # Add stealth scripts to avoid bot detection
            page.add_init_script("""
                Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
                Object.defineProperty(navigator, 'plugins', {get: () => [1, 2, 3, 4, 5]});
                Object.defineProperty(navigator, 'languages', {get: () => ['en-GH', 'en']});
                window.chrome = {runtime: {}};
            """)
            
            # Visit homepage first to establish session and get cookies
            logger.info(f"Visiting homepage to establish session...")
            try:
                page.goto(BASE_URL, wait_until='domcontentloaded', timeout=15000)
                # Random delay to mimic human behavior
                import random
                page.wait_for_timeout(random.randint(1000, 2000))
            except Exception as e:
                logger.warning(f"Homepage visit failed, continuing: {e}")
            
            # Try exact match search first (with quotes)
            exact_search_url = f"{BASE_URL}/catalog/?q=\"{product_name.replace(' ', '+')}\""
            logger.info(f"Trying exact match search: {exact_search_url}")
            try:
                page.goto(exact_search_url, wait_until='domcontentloaded', timeout=20000)
                page.wait_for_timeout(random.randint(500, 1500))
            except Exception as e:
                logger.warning(f"Exact search failed: {e}")
            
            # Check if we found products with exact match
            try:
                page.wait_for_selector('article.prd', timeout=5000)
                logger.info("Exact match found products, proceeding...")
            except:
                # If no results with exact match, try regular search
                logger.info("No exact match results, trying regular search...")
                search_url = f"{BASE_URL}/catalog/?q={product_name.replace(' ', '+')}"
                logger.info(f"Navigating to: {search_url}")
                try:
                    page.goto(search_url, wait_until='domcontentloaded', timeout=20000)
                    page.wait_for_timeout(random.randint(500, 1500))
                except Exception as e:
                    logger.error(f"Regular search failed: {e}")
                    browser.close()
                    return {
                        'found': False,
                        'matched_name': None,
                        'price': None,
                        'in_stock': None,
                        'stock_text': '',
                        'match_score': 0,
                        'url': None,
                        'error': f'Search navigation failed: {str(e)}'
                    }
            
            # Wait for products to load
            page.wait_for_selector('article.prd', timeout=10000)
            logger.info("Products loaded, extracting data...")
            
            # Get all product cards
            products = []
            product_cards = page.query_selector_all('article.prd')
            logger.info(f"Found {len(product_cards)} product cards")
            
            for card in product_cards:
                try:
                    # Extract product info
                    name_elem = card.query_selector('h3.name')
                    if not name_elem:
                        continue
                    
                    name = name_elem.inner_text().strip()
                    
                    # Get price
                    price_elem = card.query_selector('div.prc')
                    price = _clean_price(price_elem.inner_text() if price_elem else '0')
                    
                    # Check stock status
                    stock_elem = card.query_selector('div.stk')
                    stock_text = stock_elem.inner_text().strip() if stock_elem else ''
                    in_stock = not stock_elem or 'out of stock' not in stock_text.lower()
                    
                    if not stock_text:
                        stock_text = 'In Stock' if in_stock else 'Out of Stock'
                    
                    # Get product URL
                    link_elem = card.query_selector('a.core')
                    url = BASE_URL + link_elem.get_attribute('href') if link_elem else ''
                    
                    # Calculate match score
                    match_score = _calculate_match_score(product_name, name)
                    
                    products.append({
                        'name': name,
                        'price': price,
                        'in_stock': in_stock,
                        'stock_text': stock_text,
                        'match_score': match_score,
                        'url': url,
                    })
                except Exception as e:
                    logger.warning(f"Error parsing Jumia product card: {e}")
                    continue
            
            browser.close()
            logger.info(f"Successfully extracted {len(products)} products")
            
            # Find best match
            best_match = None
            best_score = 0
            
            for product in products:
                if product['match_score'] > best_score:
                    best_match = product
                    best_score = product['match_score']
            
            if best_match and best_score >= threshold:
                return {
                    'found': True,
                    'matched_name': best_match['name'],
                    'price': best_match['price'],
                    'in_stock': best_match['in_stock'],
                    'stock_text': best_match.get('stock_text', ''),
                    'match_score': best_score,
                    'url': best_match['url'],
                }
            else:
                return {
                    'found': False,
                    'matched_name': None,
                    'price': None,
                    'in_stock': None,
                    'stock_text': '',
                    'match_score': best_score,
                    'url': None,
                }
                
    except Exception as e:
        logger.error(f"Jumia browser scrape failed: {e}")
        return {
            'found': False,
            'matched_name': None,
            'price': None,
            'in_stock': None,
            'stock_text': '',
            'match_score': 0,
            'url': None,
            'error': str(e),
        }


def scrape_temu_browser(product_name: str, threshold: int = 90) -> Dict:
    """
    Scrape Temu using Playwright browser automation.
    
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
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        logger.error("Playwright not installed")
        return {
            'found': False,
            'matched_name': None,
            'price': None,
            'in_stock': None,
            'stock_text': '',
            'match_score': 0,
            'url': None,
            'error': 'Playwright not installed',
        }
    
    BASE_URL = "https://www.temu.com"
    
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                viewport={'width': 1920, 'height': 1080}
            )
            page = context.new_page()
            
            # Navigate to search page
            search_url = f"{BASE_URL}/search_result.html?search_key={product_name.replace(' ', '+')}"
            page.goto(search_url, wait_until='networkidle', timeout=30000)
            
            # Wait for products to load
            try:
                page.wait_for_selector('[data-testid="product-card"]', timeout=10000)
            except:
                # Try alternative selector
                page.wait_for_selector('.product-card', timeout=5000)
            
            # Get all product cards
            products = []
            product_cards = page.query_selector_all('[data-testid="product-card"], .product-card')
            
            for card in product_cards:
                try:
                    # Extract product info - try multiple selectors
                    name = ''
                    for selector in ['.product-title', '[data-testid="product-title"]', 'h3', '.name']:
                        name_elem = card.query_selector(selector)
                        if name_elem:
                            name = name_elem.inner_text().strip()
                            break
                    
                    if not name:
                        continue
                    
                    # Get price
                    price = None
                    for selector in ['.price', '[data-testid="price"]', '.current-price']:
                        price_elem = card.query_selector(selector)
                        if price_elem:
                            price = _clean_price(price_elem.inner_text())
                            break
                    
                    # Assume in stock unless marked otherwise
                    in_stock = True
                    stock_text = 'In Stock'
                    
                    # Get product URL
                    url = ''
                    link_elem = card.query_selector('a')
                    if link_elem:
                        href = link_elem.get_attribute('href')
                        url = BASE_URL + href if href and not href.startswith('http') else href or ''
                    
                    # Calculate match score
                    match_score = _calculate_match_score(product_name, name)
                    
                    products.append({
                        'name': name,
                        'price': price,
                        'in_stock': in_stock,
                        'stock_text': stock_text,
                        'match_score': match_score,
                        'url': url,
                    })
                except Exception as e:
                    logger.warning(f"Error parsing Temu product card: {e}")
                    continue
            
            browser.close()
            
            # Find best match
            best_match = None
            best_score = 0
            
            for product in products:
                if product['match_score'] > best_score:
                    best_match = product
                    best_score = product['match_score']
            
            if best_match and best_score >= threshold:
                return {
                    'found': True,
                    'matched_name': best_match['name'],
                    'price': best_match['price'],
                    'in_stock': best_match['in_stock'],
                    'stock_text': best_match.get('stock_text', ''),
                    'match_score': best_score,
                    'url': best_match['url'],
                }
            else:
                return {
                    'found': False,
                    'matched_name': None,
                    'price': None,
                    'in_stock': None,
                    'stock_text': '',
                    'match_score': best_score,
                    'url': None,
                }
                
    except Exception as e:
        logger.error(f"Temu browser scrape failed: {e}")
        return {
            'found': False,
            'matched_name': None,
            'price': None,
            'in_stock': None,
            'stock_text': '',
            'match_score': 0,
            'url': None,
            'error': str(e),
        }
