# 🎨 AI Art Promotion Assistant

A locally-hosted AI system to help watercolor artist Joe Fleishman discover and engage with potential customers across Reddit, Pinterest, and Etsy in an ethical, authentic manner.

## Features

- **Multi-Platform Monitoring**: Collects relevant posts from Reddit, Pinterest, and Etsy
- **Sentiment Analysis**: Local AI-powered sentiment detection using RoBERTa
- **Relevance Scoring**: Weighted algorithm prioritizing high-intent conversations
- **Response Generation**: AI suggestions that capture the artist's authentic voice
- **Human-in-the-Loop**: Artist approves all engagement before posting
- **Web Dashboard**: Clean interface for managing opportunities
- **Zero Cloud Costs**: Runs entirely on local hardware

## System Requirements

- Python 3.11+
- 8GB RAM minimum
- Dual-core processor
- ~3GB disk space (for ML models)
- Internet connection (for API calls only)

## Quick Start

### 1. Clone and Install

```bash
# Navigate to project directory
cd art-promo-assistant

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Configure API Credentials

```bash
# Copy template
cp .env.template .env

# Edit with your credentials
nano .env  # or use your preferred editor
```

**Required**: Reddit API credentials (free)
**Optional**: Pinterest, Etsy, Anthropic/OpenAI APIs

### 3. Get Reddit API Credentials

1. Go to https://www.reddit.com/prefs/apps
2. Click "create another app..."
3. Select "script" type
4. Fill in name and description
5. Use `http://localhost:8080` for redirect URI
6. Copy Client ID (under app name) and Secret

### 4. Initialize Database

```bash
python database.py
```

### 5. (Recommended) Install Local LLM

For free, private response generation:

```bash
# Install Ollama from https://ollama.ai/
# Then pull the model:
ollama pull llama3.2
```

### 6. Start the Dashboard

```bash
python app.py
```

Open http://localhost:5000 in your browser.

## Usage

### Dashboard Overview

The main dashboard shows high-priority conversations sorted by relevance score. Each card displays:
- Platform indicator (Reddit/Pinterest/Etsy)
- Post title and excerpt
- Sentiment visualization (green/gray/red bar)
- AI-generated response suggestion
- Link to original conversation

### Managing Responses

1. Click a post to view details
2. Review the AI-suggested response
3. Edit if needed
4. Click "Approve" to mark for posting
5. Copy to clipboard and manually post (human-in-the-loop)

### Running Monitoring Jobs

Jobs run automatically on schedule, but can be triggered manually:

- **Settings Page**: Click job buttons to run immediately
- **Command Line**: `python scheduler.py --run-now`

### Scheduled Jobs

| Job | Interval | Purpose |
|-----|----------|---------|
| Reddit Monitor | 2 hours | Collect new posts/comments |
| Pinterest Monitor | 2 hours | Collect relevant pins |
| Etsy Monitor | 7 days | Marketplace intelligence |
| Analysis Pipeline | 2h 15m | Sentiment + relevance scoring |
| Response Generation | 2h 30m | AI suggestions for high-priority |

## Project Structure

```
art-promo-assistant/
├── app.py                  # Flask web application
├── database.py             # SQLite connection and utilities
├── schema.sql              # Database schema
├── reddit_monitor.py       # Reddit data collection
├── pinterest_monitor.py    # Pinterest data collection
├── etsy_monitor.py         # Etsy marketplace data
├── sentiment_analysis.py   # RoBERTa sentiment model
├── relevance_scoring.py    # Weighted scoring algorithm
├── response_generator.py   # LLM prompt engineering
├── scheduler.py            # APScheduler job management
├── requirements.txt        # Python dependencies
├── .env.template           # Environment variable template
└── templates/              # Jinja2 HTML templates
    ├── base.html
    ├── dashboard.html
    ├── post_detail.html
    ├── analytics.html
    └── settings.html
```

## Configuration

### Relevance Scoring Weights

Edit `relevance_scoring.py` to adjust:

```python
WEIGHTS = {
    'keyword': 0.30,    # Art-related keywords
    'intent': 0.35,     # Purchase intent signals
    'engagement': 0.20, # Upvotes, comments
    'recency': 0.15,    # Time decay
}
```

### High Priority Threshold

Default: 70/100. Adjust in Settings page or:

```python
HIGH_PRIORITY_THRESHOLD = 70
```

### Artist Voice Profile

Edit `response_generator.py` to customize:
- Artist bio and unique selling points
- Voice characteristics
- Platform-specific etiquette guidelines

## API Rate Limits

All platforms use free tiers:

| Platform | Limit | Our Usage |
|----------|-------|-----------|
| Reddit | 100 req/min | ~60 req/min |
| Pinterest | Generous | Minimal |
| Etsy | Standard | Weekly only |

## Ethical Guidelines

This system is designed for authentic engagement:

1. **Human Approval**: All responses require manual approval
2. **No Spam**: Respects platform community norms
3. **Authentic Voice**: Suggestions match artist's real personality
4. **Value First**: Focus on being helpful, not promotional
5. **Official APIs Only**: No scraping or TOS violations

## Troubleshooting

### "No high-priority posts"
- Run monitoring jobs first (Settings → Run Reddit Monitor)
- Check API credentials in `.env`
- Lower the high-priority threshold temporarily

### Sentiment model slow to load
- First run downloads ~500MB model
- Subsequent runs use cached model
- Consider SSD storage for faster loading

### Response generation fails
- Install Ollama and run `ollama pull llama3.2`
- Or add Anthropic/OpenAI API key to `.env`
- Check `ollama serve` is running

### Database errors
- Run `python database.py` to reinitialize
- Check write permissions on project directory

## Performance Benchmarks

On reference hardware (8GB RAM, dual-core):

| Operation | Duration |
|-----------|----------|
| Full monitoring cycle | < 5 minutes |
| Sentiment (100 posts) | < 1 minute |
| Dashboard load | < 2 seconds |
| Memory usage | ~1.5 GB peak |

## License

Private use for Joe Fleishman Art. Not for redistribution.

## Support

For questions about setup or customization, contact the developer.
