"""
Reddit Monitoring Module
Uses PRAW to collect relevant posts and comments from watercolor/art subreddits.
"""
import praw
from datetime import datetime, timezone
import time
import os
from typing import List, Dict, Optional
from database import insert_post, get_db, log_job_start, log_job_complete

# Configuration
SUBREDDITS = ['watercolor', 'Art', 'somethingimade', 'DIY', 'InteriorDesign', 'HomeDecorating']
SEARCH_KEYWORDS = [
    'watercolor', 'watercolour', 'wall art', 'home decor', 
    'looking for artist', 'art recommendation', 'artwork for home',
    'painting recommendation', 'commission artist', 'original art',
    'art print', 'handmade art', 'unique wall art'
]

# Rate limiting
REQUESTS_PER_MINUTE = 60  # Conservative limit (Reddit allows 100)
REQUEST_DELAY = 60 / REQUESTS_PER_MINUTE


class RedditMonitor:
    """Monitor Reddit for relevant watercolor art discussions."""
    
    def __init__(self, client_id: str = None, client_secret: str = None, 
                 user_agent: str = None):
        """Initialize Reddit API connection using PRAW."""
        self.reddit = praw.Reddit(
            client_id=client_id or os.getenv('REDDIT_CLIENT_ID'),
            client_secret=client_secret or os.getenv('REDDIT_CLIENT_SECRET'),
            user_agent=user_agent or os.getenv('REDDIT_USER_AGENT', 
                'ArtPromoAssistant/1.0 (by /u/your_username)')
        )
        self.request_count = 0
        self.last_request_time = 0
        
    def _rate_limit(self):
        """Implement rate limiting to respect Reddit's API limits."""
        current_time = time.time()
        time_since_last = current_time - self.last_request_time
        
        if time_since_last < REQUEST_DELAY:
            time.sleep(REQUEST_DELAY - time_since_last)
        
        self.last_request_time = time.time()
        self.request_count += 1
        
    def search_subreddit(self, subreddit_name: str, query: str, 
                         limit: int = 25, time_filter: str = 'week') -> List[Dict]:
        """Search a subreddit for posts matching the query."""
        results = []
        
        try:
            self._rate_limit()
            subreddit = self.reddit.subreddit(subreddit_name)
            
            for submission in subreddit.search(query, limit=limit, 
                                                time_filter=time_filter):
                self._rate_limit()
                
                post_data = self._extract_submission_data(submission, subreddit_name)
                results.append(post_data)
                
                # Also collect top-level comments for context
                submission.comments.replace_more(limit=0)  # Skip "load more" comments
                for comment in submission.comments[:10]:  # Top 10 comments
                    self._rate_limit()
                    comment_data = self._extract_comment_data(
                        comment, submission, subreddit_name
                    )
                    results.append(comment_data)
                    
        except Exception as e:
            print(f"Error searching r/{subreddit_name} for '{query}': {e}")
            
        return results
    
    def get_hot_posts(self, subreddit_name: str, limit: int = 25) -> List[Dict]:
        """Get hot posts from a subreddit."""
        results = []
        
        try:
            self._rate_limit()
            subreddit = self.reddit.subreddit(subreddit_name)
            
            for submission in subreddit.hot(limit=limit):
                self._rate_limit()
                post_data = self._extract_submission_data(submission, subreddit_name)
                results.append(post_data)
                
        except Exception as e:
            print(f"Error getting hot posts from r/{subreddit_name}: {e}")
            
        return results
    
    def get_new_posts(self, subreddit_name: str, limit: int = 25) -> List[Dict]:
        """Get new posts from a subreddit."""
        results = []
        
        try:
            self._rate_limit()
            subreddit = self.reddit.subreddit(subreddit_name)
            
            for submission in subreddit.new(limit=limit):
                self._rate_limit()
                post_data = self._extract_submission_data(submission, subreddit_name)
                results.append(post_data)
                
        except Exception as e:
            print(f"Error getting new posts from r/{subreddit_name}: {e}")
            
        return results
    
    def _extract_submission_data(self, submission, subreddit_name: str) -> Dict:
        """Extract relevant data from a Reddit submission."""
        created_utc = datetime.fromtimestamp(submission.created_utc, tz=timezone.utc)
        
        return {
            'platform': 'reddit',
            'platform_id': submission.id,
            'content_type': 'post',
            'title': submission.title,
            'body': submission.selftext or submission.title,
            'url': f"https://reddit.com{submission.permalink}",
            'author': str(submission.author) if submission.author else '[deleted]',
            'upvotes': submission.score,
            'comments_count': submission.num_comments,
            'platform_created_at': created_utc,
            'metadata': {
                'subreddit': subreddit_name,
                'upvote_ratio': submission.upvote_ratio,
                'is_self': submission.is_self,
                'link_flair_text': submission.link_flair_text,
                'over_18': submission.over_18,
                'spoiler': submission.spoiler,
                'stickied': submission.stickied,
            }
        }
    
    def _extract_comment_data(self, comment, submission, subreddit_name: str) -> Dict:
        """Extract relevant data from a Reddit comment."""
        created_utc = datetime.fromtimestamp(comment.created_utc, tz=timezone.utc)
        
        return {
            'platform': 'reddit',
            'platform_id': comment.id,
            'content_type': 'comment',
            'title': submission.title,  # Parent post title for context
            'body': comment.body,
            'url': f"https://reddit.com{comment.permalink}",
            'author': str(comment.author) if comment.author else '[deleted]',
            'upvotes': comment.score,
            'comments_count': len(comment.replies) if hasattr(comment.replies, '__len__') else 0,
            'platform_created_at': created_utc,
            'metadata': {
                'subreddit': subreddit_name,
                'parent_id': submission.id,
                'parent_title': submission.title,
                'is_submitter': comment.is_submitter,
                'depth': comment.depth if hasattr(comment, 'depth') else 0,
            }
        }
    
    def run_full_collection(self) -> int:
        """Run a complete collection cycle across all subreddits and keywords."""
        job_id = log_job_start('reddit_monitor')
        total_collected = 0
        
        try:
            # Search each subreddit with each keyword
            for subreddit in SUBREDDITS:
                print(f"Monitoring r/{subreddit}...")
                
                # Get hot and new posts
                for post in self.get_hot_posts(subreddit, limit=15):
                    if self._is_relevant(post):
                        post_id = insert_post(**post)
                        if post_id:
                            total_collected += 1
                
                for post in self.get_new_posts(subreddit, limit=15):
                    if self._is_relevant(post):
                        post_id = insert_post(**post)
                        if post_id:
                            total_collected += 1
                
                # Search with keywords
                for keyword in SEARCH_KEYWORDS[:5]:  # Limit keywords to reduce API calls
                    print(f"  Searching for '{keyword}'...")
                    for post in self.search_subreddit(subreddit, keyword, limit=10):
                        post_id = insert_post(**post)
                        if post_id:
                            total_collected += 1
            
            print(f"Reddit collection complete. {total_collected} items collected.")
            log_job_complete(job_id, total_collected)
            
        except Exception as e:
            print(f"Reddit collection failed: {e}")
            log_job_complete(job_id, total_collected, str(e))
            
        return total_collected
    
    def _is_relevant(self, post: Dict) -> bool:
        """Quick relevance check before storing."""
        text = f"{post.get('title', '')} {post.get('body', '')}".lower()
        
        # Check for any keyword presence
        keywords = ['watercolor', 'watercolour', 'art', 'paint', 'wall', 
                   'decor', 'artist', 'artwork', 'commission']
        return any(kw in text for kw in keywords)


def create_reddit_credentials_template():
    """Create a template .env file for Reddit credentials."""
    template = """# Reddit API Credentials
# Create an app at https://www.reddit.com/prefs/apps
# Choose "script" type for personal use

REDDIT_CLIENT_ID=your_client_id_here
REDDIT_CLIENT_SECRET=your_client_secret_here
REDDIT_USER_AGENT=ArtPromoAssistant/1.0 (by /u/your_reddit_username)
"""
    with open('.env.template', 'w') as f:
        f.write(template)
    print("Created .env.template - fill in your credentials and rename to .env")


if __name__ == "__main__":
    # Quick test
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == '--setup':
        create_reddit_credentials_template()
    else:
        print("Testing Reddit monitor...")
        print("Make sure REDDIT_CLIENT_ID, REDDIT_CLIENT_SECRET are set in environment")
        
        try:
            monitor = RedditMonitor()
            # Test with read-only access
            print(f"Connected to Reddit API: {monitor.reddit.read_only}")
            
            # Quick test search
            results = monitor.search_subreddit('watercolor', 'watercolor art', limit=3)
            print(f"Found {len(results)} results")
            for r in results[:2]:
                print(f"  - {r['title'][:50]}...")
                
        except Exception as e:
            print(f"Error: {e}")
            print("\nRun with --setup to create credentials template")
