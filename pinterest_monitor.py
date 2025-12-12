"""
Pinterest Monitoring Module
Collects pins and boards related to watercolor art and home decor.
Note: Pinterest API v5 requires business account approval.
This module provides a framework that can be activated once approved.
"""
import os
import requests
from datetime import datetime, timezone
from typing import List, Dict, Optional
from database import insert_post, log_job_start, log_job_complete

# Pinterest API v5 endpoints
BASE_URL = "https://api.pinterest.com/v5"

# Search terms for Pinterest
SEARCH_TERMS = [
    'watercolor wall art', 'watercolor home decor', 'original watercolor painting',
    'watercolor art print', 'abstract watercolor', 'landscape watercolor',
    'watercolor artist', 'watercolor interior design'
]


class PinterestMonitor:
    """Monitor Pinterest for relevant watercolor art content."""
    
    def __init__(self, access_token: str = None):
        """Initialize Pinterest API connection."""
        self.access_token = access_token or os.getenv('PINTEREST_ACCESS_TOKEN')
        self.headers = {
            'Authorization': f'Bearer {self.access_token}',
            'Content-Type': 'application/json'
        }
        
    def _make_request(self, endpoint: str, params: dict = None) -> Optional[Dict]:
        """Make a request to Pinterest API."""
        try:
            response = requests.get(
                f"{BASE_URL}/{endpoint}",
                headers=self.headers,
                params=params
            )
            response.raise_for_status()
            return response.json()
        except requests.exceptions.HTTPError as e:
            print(f"Pinterest API error: {e}")
            return None
        except Exception as e:
            print(f"Pinterest request failed: {e}")
            return None
    
    def search_pins(self, query: str, limit: int = 25) -> List[Dict]:
        """Search for pins matching query."""
        results = []
        
        response = self._make_request('search/pins', {
            'query': query,
            'page_size': min(limit, 100)
        })
        
        if response and 'items' in response:
            for pin in response['items']:
                pin_data = self._extract_pin_data(pin)
                results.append(pin_data)
                
        return results
    
    def get_board_pins(self, board_id: str, limit: int = 25) -> List[Dict]:
        """Get pins from a specific board."""
        results = []
        
        response = self._make_request(f'boards/{board_id}/pins', {
            'page_size': min(limit, 100)
        })
        
        if response and 'items' in response:
            for pin in response['items']:
                pin_data = self._extract_pin_data(pin)
                results.append(pin_data)
                
        return results
    
    def _extract_pin_data(self, pin: Dict) -> Dict:
        """Extract relevant data from a Pinterest pin."""
        created_at = pin.get('created_at')
        if created_at:
            created_at = datetime.fromisoformat(created_at.replace('Z', '+00:00'))
        
        return {
            'platform': 'pinterest',
            'platform_id': pin.get('id'),
            'content_type': 'pin',
            'title': pin.get('title', ''),
            'body': pin.get('description', pin.get('title', '')),
            'url': f"https://pinterest.com/pin/{pin.get('id')}/",
            'author': pin.get('board_owner', {}).get('username'),
            'upvotes': pin.get('save_count', 0),
            'comments_count': pin.get('comment_count', 0),
            'platform_created_at': created_at,
            'metadata': {
                'board_id': pin.get('board_id'),
                'board_name': pin.get('board_name'),
                'dominant_color': pin.get('dominant_color'),
                'link': pin.get('link'),  # External link if any
                'media_type': pin.get('media', {}).get('media_type'),
                'alt_text': pin.get('alt_text'),
            }
        }
    
    def run_full_collection(self) -> int:
        """Run complete collection cycle for Pinterest."""
        job_id = log_job_start('pinterest_monitor')
        total_collected = 0
        
        try:
            for term in SEARCH_TERMS:
                print(f"Pinterest: Searching '{term}'...")
                pins = self.search_pins(term, limit=20)
                
                for pin in pins:
                    post_id = insert_post(**pin)
                    if post_id:
                        total_collected += 1
            
            print(f"Pinterest collection complete. {total_collected} pins collected.")
            log_job_complete(job_id, total_collected)
            
        except Exception as e:
            print(f"Pinterest collection failed: {e}")
            log_job_complete(job_id, total_collected, str(e))
            
        return total_collected


class PinterestMockMonitor:
    """
    Mock Pinterest monitor for development/testing.
    Use this while waiting for Pinterest API approval.
    """
    
    def search_pins(self, query: str, limit: int = 25) -> List[Dict]:
        """Return mock pin data for testing."""
        return [{
            'platform': 'pinterest',
            'platform_id': f'mock_pin_{i}',
            'content_type': 'pin',
            'title': f'Beautiful Watercolor {query} #{i}',
            'body': f'Stunning watercolor artwork perfect for home decor. {query}',
            'url': f'https://pinterest.com/pin/mock_{i}/',
            'author': 'mock_user',
            'upvotes': 100 + i * 10,
            'comments_count': 5 + i,
            'platform_created_at': datetime.now(timezone.utc),
            'metadata': {'mock': True}
        } for i in range(min(limit, 5))]
    
    def run_full_collection(self) -> int:
        """Run mock collection."""
        print("Running Pinterest mock collection (API not configured)")
        return 0


def get_pinterest_monitor():
    """Factory function to get appropriate Pinterest monitor."""
    if os.getenv('PINTEREST_ACCESS_TOKEN'):
        return PinterestMonitor()
    else:
        print("Pinterest API not configured, using mock monitor")
        return PinterestMockMonitor()


if __name__ == "__main__":
    print("Testing Pinterest monitor...")
    monitor = get_pinterest_monitor()
    results = monitor.search_pins('watercolor wall art', limit=3)
    print(f"Found {len(results)} results")
    for r in results[:2]:
        print(f"  - {r['title'][:50]}...")
