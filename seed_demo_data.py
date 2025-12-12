"""
Demo Data Generator
Creates realistic sample data for showcasing the Art Promo Assistant.
"""
import random
from datetime import datetime, timedelta, timezone
from database import get_db, init_db
import json

# Realistic Reddit posts about watercolor/art
REDDIT_POSTS = [
    {
        'subreddit': 'watercolor',
        'title': 'Looking for watercolor wall art recommendations for my new apartment',
        'body': 'Just moved into a new place and the living room feels so empty! I love the soft, dreamy look of watercolors - especially landscapes and abstract pieces. Budget is around $200-400 for something original. Any artists or shops you\'d recommend?',
        'author': 'apartment_dweller_23',
        'upvotes': 87,
        'comments': 24,
    },
    {
        'subreddit': 'HomeDecorating',
        'title': 'Need help finding art that "pops" against my grey walls',
        'body': 'My living room has light grey walls and I want something colorful but not overwhelming. Been thinking watercolor might be nice because of the soft edges? Where do you guys find original artwork that isn\'t mass-produced stuff from HomeGoods?',
        'author': 'grey_wall_crisis',
        'upvotes': 156,
        'comments': 42,
    },
    {
        'subreddit': 'Art',
        'title': 'What makes watercolor so special compared to other mediums?',
        'body': 'I\'ve been getting into art collecting lately and I keep being drawn to watercolors. There\'s something about the luminosity and how the colors blend. Can someone explain the technique behind that glowing effect some watercolorists achieve?',
        'author': 'curious_collector',
        'upvotes': 234,
        'comments': 67,
    },
    {
        'subreddit': 'watercolor',
        'title': 'Commission request: Looking for artist to paint my childhood home',
        'body': 'My parents are celebrating their 40th anniversary and I want to gift them a watercolor painting of the house where we grew up. Would love to find an artist who specializes in architectural subjects with a warm, nostalgic feel. Budget flexible for the right artist!',
        'author': 'sentimental_gift_giver',
        'upvotes': 312,
        'comments': 89,
    },
    {
        'subreddit': 'InteriorDesign',
        'title': 'Art placement advice - should I do a gallery wall or one statement piece?',
        'body': 'Working with a 12ft wall in my dining room. Debating between creating a gallery wall with smaller pieces or investing in one large statement watercolor. The room has warm wood tones and natural light. What would you do?',
        'author': 'design_decisions',
        'upvotes': 198,
        'comments': 53,
    },
    {
        'subreddit': 'somethingimade',
        'title': 'First attempt at watercolor after 10 years - be gentle!',
        'body': 'Used to paint as a kid but life got in the way. Finally picked up brushes again and tried a simple landscape. It\'s not perfect but I\'m proud of it! Any tips for improving my layering technique?',
        'author': 'returning_artist',
        'upvotes': 1247,
        'comments': 156,
    },
    {
        'subreddit': 'watercolor',
        'title': 'Where to buy original watercolors online? (Not prints)',
        'body': 'I\'ve been burned by buying "original" art online that turned out to be prints. Where do you find legitimate original watercolor paintings? Willing to pay fair prices for real handmade work. Supporting independent artists is important to me.',
        'author': 'authentic_art_seeker',
        'upvotes': 445,
        'comments': 112,
    },
    {
        'subreddit': 'HomeDecorating',
        'title': 'Gift ideas for someone who loves watercolor art?',
        'body': 'My wife absolutely adores watercolor paintings - we have several around the house already. Her birthday is coming up and I want to surprise her with something special. Either a beautiful piece or maybe a commission? Ideas welcome!',
        'author': 'thoughtful_husband',
        'upvotes': 89,
        'comments': 31,
    },
    {
        'subreddit': 'Art',
        'title': 'Why do watercolors fade and how to prevent it?',
        'body': 'Bought a lovely watercolor last year and noticed it\'s already fading near the window. Is this normal? How do I protect my art investment? Also looking for artists who use archival-quality materials.',
        'author': 'preservation_minded',
        'upvotes': 567,
        'comments': 134,
    },
    {
        'subreddit': 'watercolor',
        'title': 'Abstract vs realistic - what sells better for home decor?',
        'body': 'Fellow artists, I\'m trying to build my portfolio for selling online. Do you find abstract watercolors or realistic subjects sell better for home decoration? Would love to hear from both artists and collectors!',
        'author': 'emerging_artist_2024',
        'upvotes': 234,
        'comments': 78,
    },
    {
        'subreddit': 'DIY',
        'title': 'Framing watercolors - matting tips?',
        'body': 'Just bought a beautiful original watercolor and want to frame it myself. What color mat works best? Should I use UV-protective glass? The piece has soft blues and warm oranges.',
        'author': 'diy_framer',
        'upvotes': 178,
        'comments': 45,
    },
    {
        'subreddit': 'InteriorDesign',
        'title': 'Creating a cohesive art collection - where to start?',
        'body': 'I want to start collecting art seriously but don\'t know where to begin. Should I stick to one medium like watercolor? One artist? One color palette? How did you build your collection?',
        'author': 'aspiring_collector',
        'upvotes': 423,
        'comments': 98,
    },
]

REDDIT_COMMENTS = [
    {
        'body': 'I\'ve been looking for the same thing! Following this thread for recommendations.',
        'upvotes': 23,
    },
    {
        'body': 'Check out local art fairs - you can find amazing watercolorists who aren\'t on Etsy yet.',
        'upvotes': 67,
    },
    {
        'body': 'The layering technique is key for that luminous effect. Each layer needs to dry completely.',
        'upvotes': 89,
    },
    {
        'body': 'I commissioned a piece last year and it was the best decision. So much more meaningful than store-bought.',
        'upvotes': 45,
    },
    {
        'body': 'Watercolor on cold-press paper has such a beautiful texture. Worth the investment!',
        'upvotes': 34,
    },
    {
        'body': 'Supporting small artists directly is the way to go. Better prices and you know where your money goes.',
        'upvotes': 112,
    },
    {
        'body': 'Would love to see more vibrant watercolors with bold colors. So tired of the pale stuff everywhere.',
        'upvotes': 78,
    },
    {
        'body': 'The best watercolorists use a wet-on-wet technique for that dreamy blending effect.',
        'upvotes': 56,
    },
]

PINTEREST_PINS = [
    {
        'title': 'Stunning Ocean Sunset Watercolor - Perfect for Beach House',
        'description': 'Beautiful gradient watercolor capturing golden hour over the ocean. Vibrant oranges and deep blues create a stunning focal point for any coastal-themed room.',
        'saves': 1234,
        'comments': 45,
    },
    {
        'title': 'Abstract Watercolor in Coral and Teal - Modern Home Decor',
        'description': 'Contemporary abstract watercolor with flowing coral pinks and teal accents. Perfect for adding a pop of color to minimalist interiors.',
        'saves': 2341,
        'comments': 89,
    },
    {
        'title': 'Botanical Watercolor Series - Kitchen Art Ideas',
        'description': 'Delicate herb and flower watercolors perfect for kitchen or dining room. Soft greens and natural tones bring the outdoors in.',
        'saves': 987,
        'comments': 34,
    },
    {
        'title': 'Mountain Landscape Watercolor - Cabin Decor Inspiration',
        'description': 'Misty mountain scene with layered washes creating depth and atmosphere. Peaceful and calming - ideal for bedroom or study.',
        'saves': 1567,
        'comments': 67,
    },
    {
        'title': 'Watercolor Gallery Wall Ideas - Mix and Match Tips',
        'description': 'How to create a cohesive gallery wall using different watercolor pieces. Color coordination and frame selection guide.',
        'saves': 3456,
        'comments': 123,
    },
    {
        'title': 'Original Watercolor vs Print - How to Tell the Difference',
        'description': 'Guide to identifying genuine watercolor paintings from reproductions. What to look for when buying art online.',
        'saves': 2123,
        'comments': 78,
    },
]

ETSY_LISTINGS = [
    {
        'title': 'Original Watercolor Painting - Abstract Ocean Waves 11x14',
        'description': 'Hand-painted original watercolor on 140lb cold-press paper. Vibrant blues and teals with gold leaf accents. Ready to frame.',
        'price': 185.00,
        'favorites': 234,
        'views': 1567,
        'shop': 'CoastalArtStudio',
    },
    {
        'title': 'Custom Watercolor House Portrait - Commission',
        'description': 'Capture your home in beautiful watercolor. Perfect anniversary, housewarming, or realtor closing gift. 4-6 week turnaround.',
        'price': 275.00,
        'favorites': 567,
        'views': 3421,
        'shop': 'HomePortraitArt',
    },
    {
        'title': 'Watercolor Art Print Set - Botanical Collection (Set of 3)',
        'description': 'High-quality giclée prints on archival matte paper. Delicate fern and eucalyptus designs. Multiple sizes available.',
        'price': 45.00,
        'favorites': 1234,
        'views': 8765,
        'shop': 'NaturePrintsCo',
    },
    {
        'title': 'Large Abstract Watercolor - Sunset Gradient 24x36',
        'description': 'Statement piece featuring warm sunset colors - coral, amber, and deep purple. Original painting, not a print.',
        'price': 425.00,
        'favorites': 345,
        'views': 2134,
        'shop': 'AbstractWatercolorArt',
    },
    {
        'title': 'Watercolor Landscape - Misty Forest Morning 16x20',
        'description': 'Peaceful forest scene with soft morning light. Multiple layers create depth and luminosity. Archival pigments.',
        'price': 225.00,
        'favorites': 189,
        'views': 1876,
        'shop': 'NatureWatercolors',
    },
    {
        'title': 'Pet Portrait Watercolor - Custom Dog/Cat Painting',
        'description': 'Whimsical watercolor portrait of your beloved pet. Send photo, receive art! Makes perfect memorial gift.',
        'price': 150.00,
        'favorites': 876,
        'views': 5432,
        'shop': 'PetPortraitStudio',
    },
]


def seed_posts():
    """Generate demo posts from all platforms."""
    with get_db() as conn:
        post_ids = []
        
        # Reddit posts
        for i, post in enumerate(REDDIT_POSTS):
            days_ago = random.randint(0, 14)
            hours_ago = random.randint(0, 23)
            created = datetime.now(timezone.utc) - timedelta(days=days_ago, hours=hours_ago)
            
            cursor = conn.execute("""
                INSERT INTO posts (platform, platform_id, content_type, title, body, url, author,
                    upvotes, comments_count, metadata, platform_created_at, collected_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            """, (
                'reddit',
                f'reddit_post_{i}',
                'post',
                post['title'],
                post['body'],
                f"https://reddit.com/r/{post['subreddit']}/comments/demo{i}",
                post['author'],
                post['upvotes'],
                post['comments'],
                json.dumps({'subreddit': post['subreddit']}),
                created.isoformat()
            ))
            post_ids.append(cursor.lastrowid)
        
        # Reddit comments
        for i, comment in enumerate(REDDIT_COMMENTS):
            days_ago = random.randint(0, 7)
            created = datetime.now(timezone.utc) - timedelta(days=days_ago)
            
            cursor = conn.execute("""
                INSERT INTO posts (platform, platform_id, content_type, title, body, url, author,
                    upvotes, comments_count, metadata, platform_created_at, collected_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            """, (
                'reddit',
                f'reddit_comment_{i}',
                'comment',
                'Reply in watercolor thread',
                comment['body'],
                f"https://reddit.com/r/watercolor/comments/demo/comment{i}",
                f'commenter_{random.randint(100,999)}',
                comment['upvotes'],
                0,
                json.dumps({'subreddit': 'watercolor', 'parent_id': f'post_{random.randint(0,5)}'}),
                created.isoformat()
            ))
            post_ids.append(cursor.lastrowid)
        
        # Pinterest pins
        for i, pin in enumerate(PINTEREST_PINS):
            days_ago = random.randint(0, 30)
            created = datetime.now(timezone.utc) - timedelta(days=days_ago)
            
            cursor = conn.execute("""
                INSERT INTO posts (platform, platform_id, content_type, title, body, url, author,
                    upvotes, comments_count, metadata, platform_created_at, collected_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            """, (
                'pinterest',
                f'pinterest_pin_{i}',
                'pin',
                pin['title'],
                pin['description'],
                f"https://pinterest.com/pin/demo{i}",
                f'pinner_{random.randint(100,999)}',
                pin['saves'],
                pin['comments'],
                json.dumps({'board': 'Home Decor Ideas'}),
                created.isoformat()
            ))
            post_ids.append(cursor.lastrowid)
        
        # Etsy listings
        for i, listing in enumerate(ETSY_LISTINGS):
            days_ago = random.randint(0, 60)
            created = datetime.now(timezone.utc) - timedelta(days=days_ago)
            
            cursor = conn.execute("""
                INSERT INTO posts (platform, platform_id, content_type, title, body, url, author,
                    upvotes, comments_count, metadata, platform_created_at, collected_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            """, (
                'etsy',
                f'etsy_listing_{i}',
                'listing',
                listing['title'],
                listing['description'],
                f"https://etsy.com/listing/demo{i}",
                listing['shop'],
                listing['favorites'],
                listing['views'],
                json.dumps({'price': listing['price'], 'currency': 'USD'}),
                created.isoformat()
            ))
            post_ids.append(cursor.lastrowid)
        
        conn.commit()
        return post_ids


def seed_sentiment_scores(post_ids):
    """Generate sentiment scores for all posts."""
    with get_db() as conn:
        for post_id in post_ids:
            # Generate realistic sentiment distributions
            sentiment_type = random.choices(
                ['positive', 'neutral', 'negative'],
                weights=[0.55, 0.35, 0.10]
            )[0]
            
            if sentiment_type == 'positive':
                positive = random.uniform(0.6, 0.95)
                negative = random.uniform(0.02, 0.15)
                neutral = 1 - positive - negative
            elif sentiment_type == 'neutral':
                neutral = random.uniform(0.5, 0.75)
                positive = random.uniform(0.15, 0.35)
                negative = 1 - neutral - positive
            else:
                negative = random.uniform(0.5, 0.8)
                positive = random.uniform(0.05, 0.2)
                neutral = 1 - negative - positive
            
            conn.execute("""
                INSERT INTO sentiment_scores (post_id, positive, negative, neutral, 
                    sentiment_label, confidence)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (post_id, positive, negative, neutral, sentiment_type, 
                  max(positive, negative, neutral)))
        
        conn.commit()


def seed_relevance_scores(post_ids):
    """Generate relevance scores for all posts."""
    with get_db() as conn:
        high_priority_count = 0
        
        for post_id in post_ids:
            # Get post data for scoring
            post = conn.execute("SELECT * FROM posts WHERE id = ?", (post_id,)).fetchone()
            
            # Generate component scores based on content
            text = f"{post['title']} {post['body']}".lower()
            
            # Keyword score - higher for posts with relevant terms
            keyword_base = 40
            if 'watercolor' in text or 'watercolour' in text:
                keyword_base += 25
            if 'looking for' in text or 'recommend' in text:
                keyword_base += 15
            if 'commission' in text or 'custom' in text:
                keyword_base += 10
            keyword_score = min(100, keyword_base + random.randint(-10, 20))
            
            # Intent score - higher for purchase-related posts
            intent_base = 30
            if 'buy' in text or 'looking for' in text or 'need' in text:
                intent_base += 30
            if 'commission' in text or 'budget' in text:
                intent_base += 25
            if 'gift' in text:
                intent_base += 15
            intent_score = min(100, intent_base + random.randint(-10, 20))
            
            # Engagement score based on metrics
            upvotes = post['upvotes'] or 0
            engagement_score = min(100, (upvotes / 50) * 30 + random.randint(20, 50))
            
            # Recency score
            recency_score = random.randint(40, 100)
            
            # Calculate total
            total_score = (
                keyword_score * 0.30 +
                intent_score * 0.35 +
                engagement_score * 0.20 +
                recency_score * 0.15
            )
            
            is_high_priority = total_score >= 65  # Slightly lower threshold for demo
            if is_high_priority:
                high_priority_count += 1
            
            breakdown = {
                'keyword': {'score': keyword_score, 'weight': 0.30, 'weighted': keyword_score * 0.30},
                'intent': {'score': intent_score, 'weight': 0.35, 'weighted': intent_score * 0.35},
                'engagement': {'score': engagement_score, 'weight': 0.20, 'weighted': engagement_score * 0.20},
                'recency': {'score': recency_score, 'weight': 0.15, 'weighted': recency_score * 0.15},
            }
            
            conn.execute("""
                INSERT INTO relevance_scores (post_id, keyword_score, intent_score, 
                    engagement_score, recency_score, total_score, is_high_priority, score_breakdown)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (post_id, keyword_score, intent_score, engagement_score, recency_score,
                  total_score, is_high_priority, json.dumps(breakdown)))
            
            # Mark as analyzed
            conn.execute("UPDATE posts SET analyzed = TRUE WHERE id = ?", (post_id,))
        
        conn.commit()
        return high_priority_count


def seed_responses():
    """Generate response suggestions for high-priority posts."""
    responses = [
        "Congratulations on the new space! For original watercolors in that range, I'd suggest checking out local art fairs and open studio events. You can often find emerging artists with beautiful work at accessible prices. Look for pieces with multiple layers - they tend to have more depth and really glow when natural light hits them!",
        "That's such a thoughtful gift idea! A watercolor house portrait would be incredibly meaningful. When looking for an artist, ask to see their previous architectural work and make sure they can capture the warmth and character of older homes. The best ones use a layering technique that really brings buildings to life.",
        "The luminosity in watercolor comes from the paper showing through transparent layers - it's almost like the painting is lit from within. Artists who master wet-on-wet technique can create those beautiful, dreamy blends while still maintaining vibrancy. It's what makes watercolor so unique!",
        "Gallery walls can be stunning, but with a 12ft wall and those warm wood tones, I'd lean toward one statement piece that can really anchor the room. A larger watercolor with warm oranges and soft blues would complement your natural light beautifully. Something with visible brushwork adds texture too!",
        "Supporting independent artists directly is the best way to go! Art Storefronts and artists' personal websites often have better prices than Etsy because there are fewer fees. Plus you're building a relationship with the artist - many will do custom work once they know your taste.",
        "UV-protective glass is definitely worth it for watercolors since the pigments can be light-sensitive. For matting, I'd go with a warm white or cream to complement those oranges and blues. Leave at least 2 inches of mat around the piece - it helps the colors breathe and gives proper framing depth.",
        "Starting a collection is exciting! I'd recommend beginning with pieces you genuinely love rather than trying to be too strategic. That said, focusing on one medium like watercolor helps create cohesion. Visit galleries, follow artists on Instagram, and trust your gut when something speaks to you.",
        "Welcome back to painting! The layering technique takes practice but it's so rewarding. Try letting each layer dry completely before adding the next - a hair dryer helps! And don't be afraid to leave some areas of white paper showing through. That's where watercolor magic happens.",
    ]
    
    with get_db() as conn:
        # Get high-priority posts
        high_priority = conn.execute("""
            SELECT p.id FROM posts p
            JOIN relevance_scores r ON p.id = r.post_id
            WHERE r.is_high_priority = TRUE
        """).fetchall()
        
        for i, row in enumerate(high_priority):
            response = responses[i % len(responses)]
            
            conn.execute("""
                INSERT INTO response_suggestions (post_id, suggested_response, model_used, status)
                VALUES (?, ?, ?, ?)
            """, (
                row['id'],
                response,
                'demo-generated',
                random.choice(['pending', 'pending', 'pending', 'approved', 'edited'])
            ))
            
            conn.execute("UPDATE posts SET response_generated = TRUE WHERE id = ?", (row['id'],))
        
        conn.commit()
        return len(high_priority)


def seed_analytics():
    """Generate historical analytics data."""
    with get_db() as conn:
        # Generate 30 days of analytics
        for days_ago in range(30, -1, -1):
            date = (datetime.now() - timedelta(days=days_ago)).date().isoformat()
            
            for platform in ['reddit', 'pinterest', 'etsy']:
                # Vary by platform
                if platform == 'reddit':
                    posts = random.randint(15, 45)
                    high_priority = random.randint(3, 12)
                elif platform == 'pinterest':
                    posts = random.randint(8, 25)
                    high_priority = random.randint(2, 8)
                else:
                    posts = random.randint(3, 10)
                    high_priority = random.randint(1, 4)
                
                conn.execute("""
                    INSERT OR REPLACE INTO platform_analytics 
                    (platform, date_bucket, posts_collected, high_priority_count,
                     avg_relevance_score, avg_sentiment_positive, avg_sentiment_negative,
                     total_upvotes, total_comments)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    platform, date, posts, high_priority,
                    random.uniform(45, 75),
                    random.uniform(0.5, 0.7),
                    random.uniform(0.05, 0.15),
                    random.randint(200, 2000),
                    random.randint(50, 500)
                ))
        
        conn.commit()


def seed_keywords():
    """Generate keyword trend data."""
    keywords = [
        'watercolor', 'wall art', 'home decor', 'original art', 'commission',
        'abstract', 'landscape', 'botanical', 'gift', 'custom', 'painting',
        'bedroom', 'living room', 'gallery wall', 'artist', 'handmade'
    ]
    
    with get_db() as conn:
        for days_ago in range(14, -1, -1):
            date = (datetime.now() - timedelta(days=days_ago)).date().isoformat()
            
            for keyword in keywords:
                if random.random() > 0.3:  # 70% chance keyword appears each day
                    conn.execute("""
                        INSERT OR REPLACE INTO keyword_trends 
                        (keyword, platform, occurrence_count, avg_engagement, date_bucket)
                        VALUES (?, ?, ?, ?, ?)
                    """, (
                        keyword,
                        random.choice(['reddit', 'pinterest', 'etsy']),
                        random.randint(1, 25),
                        random.uniform(50, 500),
                        date
                    ))
        
        conn.commit()


def seed_job_runs():
    """Generate job run history."""
    job_types = ['reddit_monitor', 'pinterest_monitor', 'etsy_monitor', 
                 'sentiment_analysis', 'relevance_scoring', 'response_generation']
    
    with get_db() as conn:
        for days_ago in range(7, -1, -1):
            for job_type in job_types:
                if job_type == 'etsy_monitor' and days_ago % 7 != 0:
                    continue  # Etsy runs weekly
                
                started = datetime.now() - timedelta(days=days_ago, hours=random.randint(0, 23))
                duration = random.uniform(15, 180)
                
                conn.execute("""
                    INSERT INTO job_runs (job_type, started_at, completed_at, status, 
                        items_processed, duration_seconds)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    job_type,
                    started.isoformat(),
                    (started + timedelta(seconds=duration)).isoformat(),
                    random.choices(['completed', 'failed'], weights=[0.95, 0.05])[0],
                    random.randint(10, 100),
                    duration
                ))
        
        conn.commit()


def main():
    """Run all seeding functions."""
    print("🎨 Seeding demo data for Art Promo Assistant...\n")
    
    # Initialize database
    print("📦 Initializing database...")
    init_db()
    
    # Clear existing data
    print("🧹 Clearing existing data...")
    with get_db() as conn:
        conn.execute("DELETE FROM response_suggestions")
        conn.execute("DELETE FROM relevance_scores")
        conn.execute("DELETE FROM sentiment_scores")
        conn.execute("DELETE FROM posts")
        conn.execute("DELETE FROM platform_analytics")
        conn.execute("DELETE FROM keyword_trends")
        conn.execute("DELETE FROM job_runs")
        conn.commit()
    
    # Seed data
    print("📝 Creating posts...")
    post_ids = seed_posts()
    print(f"   Created {len(post_ids)} posts")
    
    print("😊 Generating sentiment scores...")
    seed_sentiment_scores(post_ids)
    
    print("📊 Calculating relevance scores...")
    high_priority = seed_relevance_scores(post_ids)
    print(f"   {high_priority} high-priority conversations identified")
    
    print("💬 Generating response suggestions...")
    responses = seed_responses()
    print(f"   Created {responses} response suggestions")
    
    print("📈 Generating analytics history...")
    seed_analytics()
    
    print("🔑 Generating keyword trends...")
    seed_keywords()
    
    print("⏰ Generating job history...")
    seed_job_runs()
    
    print("\n✅ Demo data seeding complete!")
    print("   Run 'python app.py' to start the dashboard")


if __name__ == "__main__":
    main()
