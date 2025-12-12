"""
Relevance Scoring Module
Calculates composite relevance scores for prioritizing conversations.
"""
import re
import json
from datetime import datetime, timezone, timedelta
from typing import Dict, List
from database import get_db

# Keywords with weights
ART_KEYWORDS = {
    'watercolor': 3.0, 'watercolour': 3.0, 'water color': 3.0,
    'painting': 2.0, 'artwork': 2.0, 'art print': 2.5,
    'wall art': 2.5, 'home decor': 2.0, 'original art': 2.5,
    'artist': 1.5, 'handmade': 1.5, 'hand painted': 2.0,
    'commission': 2.5, 'custom art': 2.5,
}

# Purchase intent signals (high priority)
INTENT_PHRASES = {
    'looking for': 3.0, 'need recommendations': 3.0, 'recommend': 2.5,
    'where can i find': 3.0, 'where to buy': 3.0, 'want to buy': 3.0,
    'searching for': 2.5, 'help me find': 2.5, 'suggestions for': 2.5,
    'decorating my': 2.0, 'new home': 2.0, 'living room': 1.5,
    'bedroom': 1.5, 'office': 1.5, 'gift': 2.0, 'present': 2.0,
    'support small': 2.5, 'support local': 2.5, 'shop small': 2.5,
    'budget': 1.5, 'price range': 1.5, 'how much': 1.5,
}

# Scoring weights
WEIGHTS = {
    'keyword': 0.30,
    'intent': 0.35,
    'engagement': 0.20,
    'recency': 0.15,
}

HIGH_PRIORITY_THRESHOLD = 70


def calculate_keyword_score(text: str) -> tuple[float, List[str]]:
    """Calculate keyword density score (0-100)."""
    text_lower = text.lower()
    found_keywords = []
    total_weight = 0
    
    for keyword, weight in ART_KEYWORDS.items():
        count = text_lower.count(keyword)
        if count > 0:
            found_keywords.append(keyword)
            total_weight += weight * min(count, 3)  # Cap repetition bonus
    
    # Normalize to 0-100 (max reasonable score ~15)
    score = min(100, (total_weight / 15) * 100)
    return score, found_keywords


def calculate_intent_score(text: str) -> tuple[float, List[str]]:
    """Calculate purchase intent score (0-100)."""
    text_lower = text.lower()
    found_intents = []
    total_weight = 0
    
    for phrase, weight in INTENT_PHRASES.items():
        if phrase in text_lower:
            found_intents.append(phrase)
            total_weight += weight
    
    # Normalize to 0-100 (max reasonable score ~10)
    score = min(100, (total_weight / 10) * 100)
    return score, found_intents


def calculate_engagement_score(upvotes: int, comments: int, 
                               platform: str) -> float:
    """Calculate engagement score based on platform metrics (0-100)."""
    # Platform-specific normalization
    if platform == 'reddit':
        # Reddit: upvotes are more common
        upvote_factor = min(upvotes / 100, 1.0) * 50
        comment_factor = min(comments / 20, 1.0) * 50
    elif platform == 'pinterest':
        # Pinterest: saves matter more
        upvote_factor = min(upvotes / 50, 1.0) * 60
        comment_factor = min(comments / 10, 1.0) * 40
    else:  # etsy
        # Etsy: favorites and views
        upvote_factor = min(upvotes / 30, 1.0) * 40
        comment_factor = min(comments / 500, 1.0) * 60  # comments = views
    
    return upvote_factor + comment_factor


def calculate_recency_score(created_at: datetime) -> float:
    """Calculate recency score with time decay (0-100)."""
    if not created_at:
        return 50  # Neutral for unknown dates
    
    # Handle timezone
    if created_at.tzinfo is None:
        created_at = created_at.replace(tzinfo=timezone.utc)
    
    now = datetime.now(timezone.utc)
    age = now - created_at
    
    # Scoring tiers
    if age < timedelta(hours=6):
        return 100
    elif age < timedelta(hours=24):
        return 90
    elif age < timedelta(days=3):
        return 75
    elif age < timedelta(days=7):
        return 50
    elif age < timedelta(days=14):
        return 30
    else:
        return 10


def calculate_relevance_score(post: Dict) -> Dict:
    """Calculate full relevance score with breakdown."""
    text = f"{post.get('title', '')} {post.get('body', '')}"
    platform = post.get('platform', 'reddit')
    
    # Component scores
    keyword_score, found_keywords = calculate_keyword_score(text)
    intent_score, found_intents = calculate_intent_score(text)
    engagement_score = calculate_engagement_score(
        post.get('upvotes', 0),
        post.get('comments_count', 0),
        platform
    )
    
    # Parse created_at
    created_at = post.get('platform_created_at')
    if isinstance(created_at, str):
        try:
            created_at = datetime.fromisoformat(created_at.replace('Z', '+00:00'))
        except:
            created_at = None
    recency_score = calculate_recency_score(created_at)
    
    # Weighted composite
    total_score = (
        keyword_score * WEIGHTS['keyword'] +
        intent_score * WEIGHTS['intent'] +
        engagement_score * WEIGHTS['engagement'] +
        recency_score * WEIGHTS['recency']
    )
    
    # Score breakdown for transparency
    breakdown = {
        'keyword': {
            'score': round(keyword_score, 2),
            'weight': WEIGHTS['keyword'],
            'weighted': round(keyword_score * WEIGHTS['keyword'], 2),
            'found': found_keywords
        },
        'intent': {
            'score': round(intent_score, 2),
            'weight': WEIGHTS['intent'],
            'weighted': round(intent_score * WEIGHTS['intent'], 2),
            'found': found_intents
        },
        'engagement': {
            'score': round(engagement_score, 2),
            'weight': WEIGHTS['engagement'],
            'weighted': round(engagement_score * WEIGHTS['engagement'], 2),
        },
        'recency': {
            'score': round(recency_score, 2),
            'weight': WEIGHTS['recency'],
            'weighted': round(recency_score * WEIGHTS['recency'], 2),
        }
    }
    
    return {
        'total_score': round(total_score, 2),
        'is_high_priority': total_score >= HIGH_PRIORITY_THRESHOLD,
        'keyword_score': round(keyword_score, 2),
        'intent_score': round(intent_score, 2),
        'engagement_score': round(engagement_score, 2),
        'recency_score': round(recency_score, 2),
        'breakdown': breakdown
    }


def score_and_store(post_id: int, post: Dict) -> Dict:
    """Calculate and store relevance score."""
    scores = calculate_relevance_score(post)
    
    with get_db() as conn:
        conn.execute("""
            INSERT OR REPLACE INTO relevance_scores
            (post_id, keyword_score, intent_score, engagement_score, 
             recency_score, total_score, is_high_priority, score_breakdown)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            post_id, scores['keyword_score'], scores['intent_score'],
            scores['engagement_score'], scores['recency_score'],
            scores['total_score'], scores['is_high_priority'],
            json.dumps(scores['breakdown'])
        ))
        
        # Mark post as analyzed
        conn.execute("UPDATE posts SET analyzed = TRUE WHERE id = ?", (post_id,))
        conn.commit()
    
    return scores


def run_relevance_scoring() -> int:
    """Score all unanalyzed posts."""
    from database import get_unanalyzed_posts, log_job_start, log_job_complete
    
    job_id = log_job_start('relevance_scoring')
    
    try:
        posts = get_unanalyzed_posts(limit=100)
        print(f"Scoring relevance for {len(posts)} posts...")
        
        high_priority_count = 0
        for post in posts:
            scores = score_and_store(post['id'], post)
            if scores['is_high_priority']:
                high_priority_count += 1
        
        print(f"Relevance scoring complete. {high_priority_count} high-priority posts found.")
        log_job_complete(job_id, len(posts))
        return len(posts)
        
    except Exception as e:
        print(f"Relevance scoring failed: {e}")
        log_job_complete(job_id, 0, str(e))
        return 0


if __name__ == "__main__":
    # Test
    test_post = {
        'title': 'Looking for watercolor wall art recommendations',
        'body': 'Decorating my new living room and want original watercolor paintings. Budget around $300. Any artists to recommend?',
        'platform': 'reddit',
        'upvotes': 45,
        'comments_count': 12,
        'platform_created_at': datetime.now(timezone.utc) - timedelta(hours=5)
    }
    
    scores = calculate_relevance_score(test_post)
    print(f"Total Score: {scores['total_score']}/100")
    print(f"High Priority: {scores['is_high_priority']}")
    print(f"\nBreakdown:")
    for component, data in scores['breakdown'].items():
        print(f"  {component}: {data['weighted']:.1f} (raw: {data['score']:.1f})")
        if 'found' in data and data['found']:
            print(f"    Found: {', '.join(data['found'][:5])}")
