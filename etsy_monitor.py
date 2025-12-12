"""
Etsy Marketplace Intelligence Module
Collects competitor pricing, popular listings, and buyer reviews.
"""
import os
import requests
from datetime import datetime, timezone
from typing import List, Dict, Optional
from database import insert_post, log_job_start, log_job_complete

BASE_URL = "https://openapi.etsy.com/v3"

SEARCH_TERMS = [
    'watercolor original painting', 'watercolor art print', 
    'watercolor wall art', 'abstract watercolor', 'landscape watercolor'
]


class EtsyMonitor:
    """Monitor Etsy for marketplace intelligence."""
    
    def __init__(self, api_key: str = None):
        self.api_key = api_key or os.getenv('ETSY_API_KEY')
        self.headers = {'x-api-key': self.api_key}
        
    def _make_request(self, endpoint: str, params: dict = None) -> Optional[Dict]:
        try:
            response = requests.get(
                f"{BASE_URL}/{endpoint}",
                headers=self.headers,
                params=params
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            print(f"Etsy API error: {e}")
            return None
    
    def search_listings(self, query: str, limit: int = 25, 
                       sort_on: str = 'score') -> List[Dict]:
        """Search active listings."""
        results = []
        
        response = self._make_request('application/listings/active', {
            'keywords': query,
            'limit': min(limit, 100),
            'sort_on': sort_on,
            'includes': 'Images,Shop'
        })
        
        if response and 'results' in response:
            for listing in response['results']:
                listing_data = self._extract_listing_data(listing)
                results.append(listing_data)
                
        return results
    
    def _extract_listing_data(self, listing: Dict) -> Dict:
        created_ts = listing.get('created_timestamp')
        created_at = datetime.fromtimestamp(created_ts, tz=timezone.utc) if created_ts else None
        
        price = listing.get('price', {})
        price_amount = price.get('amount', 0) / price.get('divisor', 100) if price else 0
        
        return {
            'platform': 'etsy',
            'platform_id': str(listing.get('listing_id')),
            'content_type': 'listing',
            'title': listing.get('title', ''),
            'body': listing.get('description', ''),
            'url': listing.get('url', ''),
            'author': listing.get('shop', {}).get('shop_name'),
            'upvotes': listing.get('num_favorers', 0),
            'comments_count': listing.get('views', 0),
            'platform_created_at': created_at,
            'metadata': {
                'price': price_amount,
                'currency': price.get('currency_code', 'USD'),
                'quantity': listing.get('quantity'),
                'taxonomy_path': listing.get('taxonomy_path'),
                'tags': listing.get('tags', []),
                'materials': listing.get('materials', []),
                'shop_id': listing.get('shop_id'),
                'is_digital': listing.get('is_digital', False),
            }
        }
    
    def get_listing_reviews(self, listing_id: str, limit: int = 10) -> List[Dict]:
        """Get reviews for a specific listing."""
        results = []
        
        response = self._make_request(
            f'application/listings/{listing_id}/reviews',
            {'limit': limit}
        )
        
        if response and 'results' in response:
            for review in response['results']:
                review_data = {
                    'platform': 'etsy',
                    'platform_id': f"review_{review.get('review_id')}",
                    'content_type': 'review',
                    'title': f"Review for listing {listing_id}",
                    'body': review.get('review', ''),
                    'url': f"https://www.etsy.com/listing/{listing_id}",
                    'author': review.get('buyer_user_id'),
                    'upvotes': review.get('rating', 0),
                    'comments_count': 0,
                    'platform_created_at': datetime.fromtimestamp(
                        review.get('created_timestamp', 0), tz=timezone.utc
                    ),
                    'metadata': {
                        'rating': review.get('rating'),
                        'listing_id': listing_id,
                    }
                }
                results.append(review_data)
                
        return results
    
    def run_full_collection(self) -> int:
        """Run weekly Etsy collection cycle."""
        job_id = log_job_start('etsy_monitor')
        total_collected = 0
        
        try:
            for term in SEARCH_TERMS:
                print(f"Etsy: Searching '{term}'...")
                listings = self.search_listings(term, limit=20)
                
                for listing in listings:
                    post_id = insert_post(**listing)
                    if post_id:
                        total_collected += 1
            
            print(f"Etsy collection complete. {total_collected} listings collected.")
            log_job_complete(job_id, total_collected)
            
        except Exception as e:
            print(f"Etsy collection failed: {e}")
            log_job_complete(job_id, total_collected, str(e))
            
        return total_collected


class EtsyMockMonitor:
    """Mock Etsy monitor for development."""
    
    def search_listings(self, query: str, limit: int = 25) -> List[Dict]:
        return [{
            'platform': 'etsy',
            'platform_id': f'mock_listing_{i}',
            'content_type': 'listing',
            'title': f'Original Watercolor {query} #{i}',
            'body': f'Hand-painted watercolor artwork. {query}',
            'url': f'https://etsy.com/listing/mock_{i}',
            'author': 'mock_shop',
            'upvotes': 50 + i * 5,
            'comments_count': 200 + i * 20,
            'platform_created_at': datetime.now(timezone.utc),
            'metadata': {
                'price': 150 + i * 50,
                'currency': 'USD',
                'mock': True
            }
        } for i in range(min(limit, 5))]
    
    def run_full_collection(self) -> int:
        print("Running Etsy mock collection (API not configured)")
        return 0


def get_etsy_monitor():
    if os.getenv('ETSY_API_KEY'):
        return EtsyMonitor()
    else:
        print("Etsy API not configured, using mock monitor")
        return EtsyMockMonitor()


if __name__ == "__main__":
    print("Testing Etsy monitor...")
    monitor = get_etsy_monitor()
    results = monitor.search_listings('watercolor art', limit=3)
    print(f"Found {len(results)} results")
