-- ============================================================================
-- AI Art Promotion Assistant - Database Schema
-- SQLite Database for storing platform content, analysis, and response suggestions
-- ============================================================================

-- Platform content from Reddit, Pinterest, Etsy
CREATE TABLE IF NOT EXISTS posts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    platform TEXT NOT NULL CHECK(platform IN ('reddit', 'pinterest', 'etsy')),
    platform_id TEXT NOT NULL,  -- Platform's unique identifier for this content
    content_type TEXT NOT NULL CHECK(content_type IN ('post', 'comment', 'pin', 'listing', 'review')),
    
    -- Content fields
    title TEXT,
    body TEXT NOT NULL,
    url TEXT NOT NULL,
    author TEXT,
    
    -- Engagement metrics
    upvotes INTEGER DEFAULT 0,
    comments_count INTEGER DEFAULT 0,
    shares INTEGER DEFAULT 0,
    saves INTEGER DEFAULT 0,
    
    -- Platform-specific metadata (JSON)
    metadata TEXT,  -- Store subreddit, board name, price, etc.
    
    -- Timestamps
    platform_created_at DATETIME,
    collected_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    -- Processing status
    analyzed BOOLEAN DEFAULT FALSE,
    response_generated BOOLEAN DEFAULT FALSE,
    
    UNIQUE(platform, platform_id)
);

-- Sentiment analysis results
CREATE TABLE IF NOT EXISTS sentiment_scores (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    post_id INTEGER NOT NULL,
    
    -- Sentiment scores (0.0 to 1.0)
    positive REAL NOT NULL,
    negative REAL NOT NULL,
    neutral REAL NOT NULL,
    
    -- Derived sentiment label
    sentiment_label TEXT CHECK(sentiment_label IN ('positive', 'negative', 'neutral')),
    confidence REAL,  -- Confidence in the prediction
    
    analyzed_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    model_version TEXT DEFAULT 'cardiffnlp/twitter-roberta-base-sentiment-latest',
    
    FOREIGN KEY (post_id) REFERENCES posts(id) ON DELETE CASCADE
);

-- Relevance scoring with component breakdown
CREATE TABLE IF NOT EXISTS relevance_scores (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    post_id INTEGER NOT NULL,
    
    -- Component scores (0-100)
    keyword_score REAL NOT NULL,       -- Art-related keyword density
    intent_score REAL NOT NULL,        -- Purchase intent signals
    engagement_score REAL NOT NULL,    -- Upvotes, comments normalized
    recency_score REAL NOT NULL,       -- Time decay factor
    
    -- Weighted composite score
    total_score REAL NOT NULL,
    
    -- Priority flag
    is_high_priority BOOLEAN DEFAULT FALSE,  -- TRUE if score >= 70
    
    -- Score breakdown (JSON for flexibility)
    score_breakdown TEXT,  -- Detailed breakdown of what contributed to score
    
    scored_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (post_id) REFERENCES posts(id) ON DELETE CASCADE
);

-- AI-generated response suggestions
CREATE TABLE IF NOT EXISTS response_suggestions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    post_id INTEGER NOT NULL,
    
    -- Generated content
    suggested_response TEXT NOT NULL,
    prompt_used TEXT,  -- Store the prompt for debugging/iteration
    
    -- Response metadata
    model_used TEXT,  -- 'llama-3.2-8b', 'claude-3', 'gpt-4', etc.
    generation_params TEXT,  -- JSON: temperature, max_tokens, etc.
    
    -- Human review status
    status TEXT DEFAULT 'pending' CHECK(status IN ('pending', 'approved', 'rejected', 'edited', 'posted')),
    edited_response TEXT,  -- If artist modified the suggestion
    review_notes TEXT,
    reviewed_at DATETIME,
    
    generated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (post_id) REFERENCES posts(id) ON DELETE CASCADE
);

-- Trending keywords analytics
CREATE TABLE IF NOT EXISTS keyword_trends (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    keyword TEXT NOT NULL,
    platform TEXT NOT NULL,
    
    occurrence_count INTEGER DEFAULT 1,
    avg_engagement REAL,
    
    -- Time bucket for aggregation
    date_bucket DATE NOT NULL,  -- Aggregate by day
    
    UNIQUE(keyword, platform, date_bucket)
);

-- Platform performance metrics over time
CREATE TABLE IF NOT EXISTS platform_analytics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    platform TEXT NOT NULL,
    date_bucket DATE NOT NULL,
    
    -- Counts
    posts_collected INTEGER DEFAULT 0,
    high_priority_count INTEGER DEFAULT 0,
    responses_generated INTEGER DEFAULT 0,
    responses_posted INTEGER DEFAULT 0,
    
    -- Averages
    avg_relevance_score REAL,
    avg_sentiment_positive REAL,
    avg_sentiment_negative REAL,
    
    -- Engagement totals
    total_upvotes INTEGER DEFAULT 0,
    total_comments INTEGER DEFAULT 0,
    
    UNIQUE(platform, date_bucket)
);

-- API rate limit tracking
CREATE TABLE IF NOT EXISTS api_usage (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    platform TEXT NOT NULL,
    endpoint TEXT,
    
    requests_made INTEGER DEFAULT 0,
    requests_limit INTEGER,
    
    window_start DATETIME NOT NULL,
    window_end DATETIME NOT NULL,
    
    last_request_at DATETIME
);

-- Scheduling and job tracking
CREATE TABLE IF NOT EXISTS job_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    job_type TEXT NOT NULL,  -- 'reddit_monitor', 'pinterest_monitor', 'etsy_monitor', 'analysis', 'response_gen'
    
    started_at DATETIME NOT NULL,
    completed_at DATETIME,
    
    status TEXT DEFAULT 'running' CHECK(status IN ('running', 'completed', 'failed')),
    items_processed INTEGER DEFAULT 0,
    error_message TEXT,
    
    -- Performance metrics
    duration_seconds REAL
);

-- Artist voice profile and settings
CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Initialize default settings
INSERT OR IGNORE INTO settings (key, value) VALUES
    ('artist_name', 'Joe Fleishman'),
    ('artist_bio', 'Watercolor artist creating vibrant, layered artwork for home decoration. Known for unique layering technique that creates depth and luminosity.'),
    ('website_url', 'https://joefleishmanart.com'),
    ('voice_tone', 'warm, approachable, genuinely helpful'),
    ('response_max_words', '100'),
    ('high_priority_threshold', '70'),
    ('monitoring_interval_hours', '2'),
    ('etsy_monitoring_interval_days', '7');

-- Indexes for performance
CREATE INDEX IF NOT EXISTS idx_posts_platform ON posts(platform);
CREATE INDEX IF NOT EXISTS idx_posts_analyzed ON posts(analyzed);
CREATE INDEX IF NOT EXISTS idx_posts_collected_at ON posts(collected_at);
CREATE INDEX IF NOT EXISTS idx_sentiment_post_id ON sentiment_scores(post_id);
CREATE INDEX IF NOT EXISTS idx_relevance_post_id ON relevance_scores(post_id);
CREATE INDEX IF NOT EXISTS idx_relevance_high_priority ON relevance_scores(is_high_priority);
CREATE INDEX IF NOT EXISTS idx_relevance_total_score ON relevance_scores(total_score DESC);
CREATE INDEX IF NOT EXISTS idx_responses_post_id ON response_suggestions(post_id);
CREATE INDEX IF NOT EXISTS idx_responses_status ON response_suggestions(status);
CREATE INDEX IF NOT EXISTS idx_keyword_trends_date ON keyword_trends(date_bucket);
CREATE INDEX IF NOT EXISTS idx_platform_analytics_date ON platform_analytics(date_bucket);
