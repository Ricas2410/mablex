import requests
import time
import json
import re
from bs4 import BeautifulSoup
from thefuzz import fuzz
from decimal import Decimal
from typing import Dict, Optional, List
import logging

logger = logging.getLogger(__name__)


class BaseScraper:
    """Base class for all supplier scrapers."""

    def __init__(self, delay: float = 1.0, timeout: int = 8):
        self.delay = delay
        self.timeout = timeout  # Reduced from default 10 to 8 seconds
        self.session = requests.Session()
        # More realistic browser headers to avoid 403 blocks
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
            'Accept-Language': 'en-US,en;q=0.9',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'Sec-Fetch-Dest': 'document',
            'Sec-Fetch-Mode': 'navigate',
            'Sec-Fetch-Site': 'none',
            'Sec-Fetch-User': '?1',
            'Cache-Control': 'max-age=0',
            'sec-ch-ua': '"Not_A Brand";v="8", "Chromium";v="120", "Google Chrome";v="120"',
            'sec-ch-ua-mobile': '?0',
            'sec-ch-ua-platform': '"Windows"',
        })

    def _rate_limit(self):
        """Apply rate limiting between requests."""
        if self.delay > 0:
            time.sleep(self.delay)
    
    def _clean_price(self, price_text: str) -> Optional[Decimal]:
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
    
    def _clean_name(self, name: str) -> str:
        """Clean product name for better matching."""
        if not name:
            return ''
        
        # Remove extra whitespace and special characters
        name = ' '.join(name.split())
        name = re.sub(r'[^\w\s]', ' ', name)
        return name.lower()
    
    def _calculate_match_score(self, name1: str, name2: str) -> int:
        """Calculate fuzzy match score between two names."""
        clean_name1 = self._clean_name(name1)
        clean_name2 = self._clean_name(name2)
        
        # Use token set ratio for better matching with partial words
        return fuzz.token_set_ratio(clean_name1, clean_name2)


class JumiaScraper(BaseScraper):
    """Scraper for Jumia Ghana."""
    
    BASE_URL = "https://www.jumia.com.gh"
    
    def search(self, product_name: str, threshold: int = 90) -> Dict:
        """
        Search for a product on Jumia.
        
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
            # First visit homepage to get cookies (with shorter timeout)
            self._rate_limit()
            try:
                self.session.get(self.BASE_URL, timeout=self.timeout)
            except:
                pass  # Continue even if homepage fails

            # Search URL
            search_url = f"{self.BASE_URL}/catalog/?q={requests.utils.quote(product_name)}"

            # Add referer header for search request
            headers = {'Referer': self.BASE_URL}

            self._rate_limit()
            response = self.session.get(search_url, timeout=self.timeout, headers=headers)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Find search results
            products = []
            product_cards = soup.find_all('article', class_='prd')
            
            for card in product_cards:
                try:
                    # Extract product info
                    name_elem = card.find('h3', class_='name')
                    if not name_elem:
                        continue
                    
                    name = name_elem.get_text(strip=True)
                    price_elem = card.find('div', class_='prc')
                    price = self._clean_price(price_elem.get_text() if price_elem else '0')
                    
                    # Check if in stock and get stock text
                    stock_elem = card.find('div', class_='stk')
                    stock_text = stock_elem.get_text(strip=True) if stock_elem else ''
                    in_stock = not stock_elem or 'out of stock' not in stock_text.lower()
                    
                    # Preserve stock text like "few units left", "X units left"
                    if not stock_text:
                        stock_text = 'In Stock' if in_stock else 'Out of Stock'
                    
                    # Get product URL
                    link_elem = card.find('a', class_='core')
                    url = self.BASE_URL + link_elem.get('href', '') if link_elem else ''
                    
                    # Calculate match score
                    match_score = self._calculate_match_score(product_name, name)
                    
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
                
        except requests.RequestException as e:
            logger.error(f"Jumia search request failed: {e}")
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
        except Exception as e:
            logger.error(f"Jumia search failed: {e}")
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


class TemuScraper(BaseScraper):
    """Scraper for Temu."""
    
    BASE_URL = "https://www.temu.com"
    
    def search(self, product_name: str, threshold: int = 90) -> Dict:
        """
        Search for a product on Temu.
        
        Returns:
            {
                'found': bool,
                'matched_name': str,
                'price': Decimal,
                'in_stock': bool,
                'match_score': int,
                'url': str,
            }
        """
        try:
            # Search URL
            search_url = f"{self.BASE_URL}/search_result.html?search_key={requests.utils.quote(product_name)}"

            self._rate_limit()
            response = self.session.get(search_url, timeout=self.timeout)
            response.raise_for_status()
            
            # Try to find JSON data in the page
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Look for NEXT_DATA script (common pattern in React apps)
            next_data_script = soup.find('script', {'id': '__NEXT_DATA__'})
            
            if next_data_script:
                try:
                    json_data = json.loads(next_data_script.string)
                    products = self._parse_temu_json(json_data, product_name)
                except json.JSONDecodeError:
                    logger.warning("Failed to parse Temu JSON data")
                    products = []
            else:
                # Fallback to HTML parsing
                products = self._parse_temu_html(soup, product_name)
            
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
                    'match_score': best_score,
                    'url': best_match['url'],
                }
            else:
                return {
                    'found': False,
                    'matched_name': None,
                    'price': None,
                    'in_stock': None,
                    'match_score': best_score,
                    'url': None,
                }
                
        except requests.RequestException as e:
            logger.error(f"Temu search request failed: {e}")
            return {
                'found': False,
                'matched_name': None,
                'price': None,
                'in_stock': None,
                'match_score': 0,
                'url': None,
                'error': str(e),
            }
        except Exception as e:
            logger.error(f"Temu search failed: {e}")
            return {
                'found': False,
                'matched_name': None,
                'price': None,
                'in_stock': None,
                'match_score': 0,
                'url': None,
                'error': str(e),
            }
    
    def _parse_temu_json(self, json_data: Dict, search_name: str) -> List[Dict]:
        """Parse product data from Temu's JSON."""
        products = []
        
        try:
            # Navigate through the JSON structure to find products
            # This structure may change based on Temu's implementation
            props = json_data.get('props', {})
            page_props = props.get('pageProps', {})
            
            # Try different possible locations for product data
            product_data = None
            if 'initialData' in page_props:
                product_data = page_props['initialData'].get('goods', [])
            elif 'searchResult' in page_props:
                product_data = page_props['searchResult'].get('goods', [])
            
            if not product_data:
                return products
            
            for item in product_data:
                try:
                    name = item.get('goodsName', '')
                    price_text = item.get('price', '')
                    price = self._clean_price(price_text)
                    
                    # Temu usually shows items as in stock unless explicitly marked
                    in_stock = not item.get('soldOut', False)
                    
                    # Calculate match score
                    match_score = self._calculate_match_score(search_name, name)
                    
                    # Construct URL
                    goods_id = item.get('goodsId', '')
                    url = f"{self.BASE_URL}/g/{goods_id}.html" if goods_id else ''
                    
                    products.append({
                        'name': name,
                        'price': price,
                        'in_stock': in_stock,
                        'match_score': match_score,
                        'url': url,
                    })
                except Exception as e:
                    logger.warning(f"Error parsing Temu product item: {e}")
                    continue
                    
        except Exception as e:
            logger.error(f"Error parsing Temu JSON: {e}")
        
        return products
    
    def _parse_temu_html(self, soup: BeautifulSoup, search_name: str) -> List[Dict]:
        """Fallback HTML parsing for Temu."""
        products = []
        
        try:
            # Look for product cards
            product_cards = soup.find_all('div', {'data-testid': 'product-card'})
            
            for card in product_cards:
                try:
                    # Extract product info
                    name_elem = card.find('div', class_='product-title')
                    if not name_elem:
                        continue
                    
                    name = name_elem.get_text(strip=True)
                    
                    # Find price
                    price_elem = card.find('span', class_='price')
                    price = self._clean_price(price_elem.get_text() if price_elem else '0')
                    
                    # Check stock
                    stock_elem = card.find('span', class_='out-of-stock')
                    in_stock = not stock_elem
                    
                    # Get URL
                    link_elem = card.find('a')
                    url = self.BASE_URL + link_elem.get('href', '') if link_elem else ''
                    
                    # Calculate match score
                    match_score = self._calculate_match_score(search_name, name)
                    
                    products.append({
                        'name': name,
                        'price': price,
                        'in_stock': in_stock,
                        'match_score': match_score,
                        'url': url,
                    })
                except Exception as e:
                    logger.warning(f"Error parsing Temu product card: {e}")
                    continue
                    
        except Exception as e:
            logger.error(f"Error parsing Temu HTML: {e}")
        
        return products


def scrape_jumia(product_name: str, threshold: int = 90) -> Dict:
    """Convenience function to scrape Jumia."""
    scraper = JumiaScraper()
    return scraper.search(product_name, threshold)


def scrape_temu(product_name: str, threshold: int = 90) -> Dict:
    """Convenience function to scrape Temu."""
    scraper = TemuScraper()
    return scraper.search(product_name, threshold)
