"""
Sentiment Analysis Module
Uses cardiffnlp/twitter-roberta-base-sentiment-latest for local inference.
"""
import re
from typing import Dict, List, Tuple
from database import get_db, get_unanalyzed_posts

# Model loading (lazy)
_model = None
_tokenizer = None
MODEL_NAME = "cardiffnlp/twitter-roberta-base-sentiment-latest"


def load_model():
    """Lazily load the sentiment model."""
    global _model, _tokenizer
    
    if _model is None:
        print(f"Loading sentiment model: {MODEL_NAME}...")
        from transformers import AutoModelForSequenceClassification, AutoTokenizer
        
        _tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
        _model = AutoModelForSequenceClassification.from_pretrained(MODEL_NAME)
        print("Model loaded successfully.")
    
    return _model, _tokenizer


def preprocess_text(text: str) -> str:
    """Clean and normalize text for sentiment analysis."""
    if not text:
        return ""
    
    # Remove URLs
    text = re.sub(r'http\S+|www\.\S+', '', text)
    
    # Remove Reddit-specific formatting
    text = re.sub(r'/r/\w+', '', text)  # Subreddit mentions
    text = re.sub(r'/u/\w+', '', text)  # User mentions
    text = re.sub(r'\[.*?\]\(.*?\)', '', text)  # Markdown links
    
    # Normalize whitespace
    text = re.sub(r'\s+', ' ', text)
    
    # Handle common emoji representations
    emoji_map = {
        ':)': 'happy', ':(': 'sad', ':D': 'very happy',
        '<3': 'love', ':P': 'playful'
    }
    for emoji, word in emoji_map.items():
        text = text.replace(emoji, f' {word} ')
    
    # Truncate to model max length (512 tokens roughly = ~2000 chars)
    text = text[:2000]
    
    return text.strip()


def analyze_sentiment(text: str) -> Dict[str, float]:
    """Analyze sentiment of a single text."""
    import torch
    
    model, tokenizer = load_model()
    
    # Preprocess
    clean_text = preprocess_text(text)
    if not clean_text:
        return {'positive': 0.33, 'negative': 0.33, 'neutral': 0.34}
    
    # Tokenize
    inputs = tokenizer(clean_text, return_tensors="pt", truncation=True, 
                       max_length=512, padding=True)
    
    # Inference
    with torch.no_grad():
        outputs = model(**inputs)
        scores = torch.softmax(outputs.logits, dim=1)[0]
    
    # Model outputs: [negative, neutral, positive]
    return {
        'negative': float(scores[0]),
        'neutral': float(scores[1]),
        'positive': float(scores[2])
    }


def get_sentiment_label(scores: Dict[str, float]) -> Tuple[str, float]:
    """Get the dominant sentiment label and confidence."""
    label = max(scores, key=scores.get)
    confidence = scores[label]
    return label, confidence


def analyze_and_store(post_id: int, text: str) -> Dict:
    """Analyze sentiment and store in database."""
    scores = analyze_sentiment(text)
    label, confidence = get_sentiment_label(scores)
    
    with get_db() as conn:
        conn.execute("""
            INSERT INTO sentiment_scores 
            (post_id, positive, negative, neutral, sentiment_label, confidence)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (post_id, scores['positive'], scores['negative'], 
              scores['neutral'], label, confidence))
        conn.commit()
    
    return {
        'post_id': post_id,
        'scores': scores,
        'label': label,
        'confidence': confidence
    }


def batch_analyze(posts: List[Dict], batch_size: int = 16) -> List[Dict]:
    """Analyze sentiment for multiple posts efficiently."""
    import torch
    
    model, tokenizer = load_model()
    results = []
    
    for i in range(0, len(posts), batch_size):
        batch = posts[i:i + batch_size]
        texts = [preprocess_text(f"{p.get('title', '')} {p.get('body', '')}") 
                 for p in batch]
        
        # Filter empty texts
        valid_indices = [j for j, t in enumerate(texts) if t]
        valid_texts = [texts[j] for j in valid_indices]
        
        if not valid_texts:
            continue
        
        # Tokenize batch
        inputs = tokenizer(valid_texts, return_tensors="pt", truncation=True,
                          max_length=512, padding=True)
        
        # Inference
        with torch.no_grad():
            outputs = model(**inputs)
            all_scores = torch.softmax(outputs.logits, dim=1)
        
        # Process results
        for idx, j in enumerate(valid_indices):
            post = batch[j]
            scores = {
                'negative': float(all_scores[idx][0]),
                'neutral': float(all_scores[idx][1]),
                'positive': float(all_scores[idx][2])
            }
            label, confidence = get_sentiment_label(scores)
            
            # Store in database
            with get_db() as conn:
                conn.execute("""
                    INSERT OR REPLACE INTO sentiment_scores 
                    (post_id, positive, negative, neutral, sentiment_label, confidence)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (post['id'], scores['positive'], scores['negative'],
                      scores['neutral'], label, confidence))
                conn.commit()
            
            results.append({
                'post_id': post['id'],
                'scores': scores,
                'label': label,
                'confidence': confidence
            })
    
    return results


def run_sentiment_analysis() -> int:
    """Process all unanalyzed posts."""
    from database import log_job_start, log_job_complete
    
    job_id = log_job_start('sentiment_analysis')
    
    try:
        posts = get_unanalyzed_posts(limit=100)
        print(f"Analyzing sentiment for {len(posts)} posts...")
        
        results = batch_analyze(posts)
        
        print(f"Sentiment analysis complete. {len(results)} posts analyzed.")
        log_job_complete(job_id, len(results))
        return len(results)
        
    except Exception as e:
        print(f"Sentiment analysis failed: {e}")
        log_job_complete(job_id, 0, str(e))
        return 0


if __name__ == "__main__":
    # Test
    test_texts = [
        "I absolutely love this watercolor painting! The colors are stunning.",
        "This art is terrible, complete waste of money.",
        "Looking for recommendations for wall art in my living room."
    ]
    
    print("Testing sentiment analysis...")
    for text in test_texts:
        scores = analyze_sentiment(text)
        label, conf = get_sentiment_label(scores)
        print(f"\nText: {text[:50]}...")
        print(f"Sentiment: {label} ({conf:.2%})")
        print(f"Scores: {scores}")
