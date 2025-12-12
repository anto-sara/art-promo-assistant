"""
Response Generation Engine
Generates contextual response suggestions that capture the artist's authentic voice.
"""
import os
import json
from typing import Dict, Optional
from database import get_db, get_setting

# Artist Voice Profile
ARTIST_PROFILE = """
ARTIST: Joe Fleishman
STYLE: Vibrant, layered watercolor artwork primarily for home decoration
UNIQUE TECHNIQUE: Multi-layer approach creating depth and luminosity
WEBSITE: joefleishmanart.com

VOICE CHARACTERISTICS:
- Warm and approachable
- Genuinely interested in helping people find art they love
- Passionate about watercolor as a medium
- Humble about own work while confident in craft
- Educational without being condescending
- Respects community norms and platform etiquette

TOPICS TO NATURALLY MENTION WHEN RELEVANT:
- The layering technique that creates depth
- How watercolors bring warmth to living spaces
- The joy of creating custom pieces
- Connection between art and personal spaces

NEVER:
- Be pushy or salesy
- Spam links unprompted
- Make generic marketing statements
- Ignore the actual question being asked
- Self-promote in spaces that discourage it
"""

# Platform-specific guidelines
PLATFORM_GUIDELINES = {
    'reddit': """
REDDIT ETIQUETTE:
- Reddit strongly discourages self-promotion
- Be a genuine community member first
- Only mention own work if directly relevant AND asked
- Focus on being helpful, not promotional
- If sharing work, use "I'm a watercolor artist" not "check out my shop"
- Engage with the question authentically
- Never drop links unless specifically requested
- Read the subreddit rules before engaging
""",
    'pinterest': """
PINTEREST ETIQUETTE:
- Visual platform - descriptions should evoke imagery
- Can be more promotional since it's a discovery platform
- Include relevant hashtags naturally
- Focus on the aesthetic and emotional appeal
- Mention website only in profile, not every comment
""",
    'etsy': """
ETSY ETIQUETTE:
- Professional marketplace context
- Can discuss pricing and availability openly
- Focus on craftsmanship and unique value
- Be helpful to fellow sellers, not competitive
- Engage authentically with buyers' needs
"""
}


def build_response_prompt(post: Dict, platform: str = 'reddit') -> str:
    """Build a complete prompt for response generation."""
    
    # Get artist settings
    artist_name = get_setting('artist_name', 'Joe Fleishman')
    artist_bio = get_setting('artist_bio', '')
    
    prompt = f"""You are helping {artist_name}, a watercolor artist, craft a response to the following conversation. Your goal is to write a response that is helpful, authentic, and respects platform norms.

{ARTIST_PROFILE}

{PLATFORM_GUIDELINES.get(platform, PLATFORM_GUIDELINES['reddit'])}

---

CONVERSATION CONTEXT:
Platform: {platform}
Title: {post.get('title', 'N/A')}
Content: {post.get('body', '')}
Author: {post.get('author', 'Unknown')}
Engagement: {post.get('upvotes', 0)} upvotes, {post.get('comments_count', 0)} comments

---

TASK:
Write a response that:
1. Directly addresses what the person is asking or discussing
2. Is genuinely helpful (not just promotional)
3. Uses {artist_name}'s warm, approachable voice
4. Stays under 100 words
5. Only mentions being an artist if naturally relevant
6. Does NOT include any links unless explicitly requested
7. Feels like a real person contributing to the conversation

Remember: The goal is to be a helpful community member first. If this conversation isn't appropriate for any mention of being an artist, just be helpful.

RESPONSE:"""
    
    return prompt


def generate_response_local(prompt: str) -> Optional[str]:
    """Generate response using local LLM (Ollama with Llama 3.2)."""
    import requests
    
    try:
        response = requests.post(
            'http://localhost:11434/api/generate',
            json={
                'model': 'llama3.2',
                'prompt': prompt,
                'stream': False,
                'options': {
                    'temperature': 0.7,
                    'top_p': 0.9,
                    'num_predict': 150,
                }
            },
            timeout=60
        )
        response.raise_for_status()
        return response.json().get('response', '').strip()
    except Exception as e:
        print(f"Local LLM error: {e}")
        return None


def generate_response_anthropic(prompt: str) -> Optional[str]:
    """Generate response using Claude API (for development/quality)."""
    import anthropic
    
    api_key = os.getenv('ANTHROPIC_API_KEY')
    if not api_key:
        return None
    
    try:
        client = anthropic.Anthropic(api_key=api_key)
        response = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=200,
            messages=[{"role": "user", "content": prompt}]
        )
        return response.content[0].text.strip()
    except Exception as e:
        print(f"Anthropic API error: {e}")
        return None


def generate_response_openai(prompt: str) -> Optional[str]:
    """Generate response using OpenAI API (alternative)."""
    import openai
    
    api_key = os.getenv('OPENAI_API_KEY')
    if not api_key:
        return None
    
    try:
        client = openai.OpenAI(api_key=api_key)
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=200,
            temperature=0.7
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        print(f"OpenAI API error: {e}")
        return None


def generate_response(post: Dict, platform: str = 'reddit') -> Optional[Dict]:
    """Generate a response using available LLM."""
    prompt = build_response_prompt(post, platform)
    
    # Try local first, then cloud APIs
    response = None
    model_used = None
    
    # 1. Try local Ollama
    response = generate_response_local(prompt)
    if response:
        model_used = 'llama3.2-local'
    
    # 2. Try Anthropic
    if not response:
        response = generate_response_anthropic(prompt)
        if response:
            model_used = 'claude-3.5-sonnet'
    
    # 3. Try OpenAI
    if not response:
        response = generate_response_openai(prompt)
        if response:
            model_used = 'gpt-4o-mini'
    
    if not response:
        return None
    
    return {
        'response': response,
        'model_used': model_used,
        'prompt': prompt,
    }


def generate_and_store(post_id: int, post: Dict) -> Optional[Dict]:
    """Generate response and store in database."""
    platform = post.get('platform', 'reddit')
    result = generate_response(post, platform)
    
    if not result:
        return None
    
    with get_db() as conn:
        conn.execute("""
            INSERT INTO response_suggestions
            (post_id, suggested_response, prompt_used, model_used, status)
            VALUES (?, ?, ?, ?, 'pending')
        """, (post_id, result['response'], result['prompt'], result['model_used']))
        
        conn.execute("UPDATE posts SET response_generated = TRUE WHERE id = ?", 
                    (post_id,))
        conn.commit()
    
    return result


def run_response_generation() -> int:
    """Generate responses for high-priority posts without responses."""
    from database import log_job_start, log_job_complete
    
    job_id = log_job_start('response_generation')
    
    try:
        # Get high-priority posts without responses
        with get_db() as conn:
            rows = conn.execute("""
                SELECT p.* FROM posts p
                JOIN relevance_scores r ON p.id = r.post_id
                WHERE r.is_high_priority = TRUE
                AND p.response_generated = FALSE
                ORDER BY r.total_score DESC
                LIMIT 20
            """).fetchall()
            posts = [dict(zip(row.keys(), row)) for row in rows]
        
        print(f"Generating responses for {len(posts)} high-priority posts...")
        
        generated = 0
        for post in posts:
            result = generate_and_store(post['id'], post)
            if result:
                generated += 1
                print(f"  Generated response for post {post['id']} using {result['model_used']}")
        
        print(f"Response generation complete. {generated} responses generated.")
        log_job_complete(job_id, generated)
        return generated
        
    except Exception as e:
        print(f"Response generation failed: {e}")
        log_job_complete(job_id, 0, str(e))
        return 0


# Example prompt output for documentation
EXAMPLE_PROMPT = """
============================================================
EXAMPLE PROMPT FOR RESPONSE GENERATION
============================================================

You are helping Joe Fleishman, a watercolor artist, craft a response to the following conversation. Your goal is to write a response that is helpful, authentic, and respects platform norms.

ARTIST: Joe Fleishman
STYLE: Vibrant, layered watercolor artwork primarily for home decoration
UNIQUE TECHNIQUE: Multi-layer approach creating depth and luminosity
WEBSITE: joefleishmanart.com

VOICE CHARACTERISTICS:
- Warm and approachable
- Genuinely interested in helping people find art they love
- Passionate about watercolor as a medium
- Humble about own work while confident in craft
- Educational without being condescending
- Respects community norms and platform etiquette

REDDIT ETIQUETTE:
- Reddit strongly discourages self-promotion
- Be a genuine community member first
- Only mention own work if directly relevant AND asked
- Focus on being helpful, not promotional
- Never drop links unless specifically requested

---

CONVERSATION CONTEXT:
Platform: reddit
Subreddit: r/HomeDecorating
Title: Looking for wall art recommendations - watercolor style?
Content: Just moved into a new apartment and the living room walls are so bare! I love the soft, dreamy look of watercolors. Any recommendations for where to find original watercolor pieces that won't break the bank? Budget is around $200-400.
Author: home_decor_newbie
Engagement: 23 upvotes, 8 comments

---

TASK:
Write a response that:
1. Directly addresses what the person is asking or discussing
2. Is genuinely helpful (not just promotional)
3. Uses Joe Fleishman's warm, approachable voice
4. Stays under 100 words
5. Only mentions being an artist if naturally relevant
6. Does NOT include any links unless explicitly requested
7. Feels like a real person contributing to the conversation

RESPONSE:

---

EXAMPLE GENERATED RESPONSE:

"Congratulations on the new place! For original watercolors in that range, I'd suggest checking out local art fairs and open studio events - you can often find emerging artists with beautiful work at accessible prices. Etsy has some great options too if you search for 'original watercolor' and filter by price. Look for pieces with multiple layers - they tend to have more depth and really glow when natural light hits them. What colors are you drawn to? That might help narrow down the search!"

============================================================
"""


if __name__ == "__main__":
    print(EXAMPLE_PROMPT)
    
    # Test with sample post
    test_post = {
        'title': 'Need help finding watercolor art for my office',
        'body': 'Looking for something calming and abstract. Budget flexible.',
        'platform': 'reddit',
        'author': 'test_user',
        'upvotes': 15,
        'comments_count': 3,
    }
    
    print("\nGenerating test response...")
    result = generate_response(test_post, 'reddit')
    if result:
        print(f"\nModel: {result['model_used']}")
        print(f"Response:\n{result['response']}")
    else:
        print("No LLM available. Set up Ollama or API keys.")
