"""
Flask Dashboard Application
Web interface for viewing and managing the AI promotion assistant.
"""
from flask import Flask, render_template, request, jsonify, redirect, url_for
from datetime import datetime, timedelta
import json
from database import get_db, get_high_priority_posts, get_setting, set_setting, init_db

app = Flask(__name__)
app.secret_key = 'art-promo-assistant-secret-key'


@app.route('/')
def dashboard():
    """Main dashboard showing high-priority conversations."""
    platform = request.args.get('platform')
    sentiment = request.args.get('sentiment')
    
    posts = get_high_priority_posts(limit=50, platform=platform, sentiment=sentiment)
    
    # Get filter options
    with get_db() as conn:
        platforms = [r['platform'] for r in conn.execute(
            "SELECT DISTINCT platform FROM posts"
        ).fetchall()]
    
    return render_template('dashboard.html',
                          posts=posts,
                          platforms=platforms,
                          current_platform=platform,
                          current_sentiment=sentiment)


@app.route('/post/<int:post_id>')
def post_detail(post_id):
    """Detailed view of a single post with response management."""
    with get_db() as conn:
        post = conn.execute("""
            SELECT p.*, s.positive, s.negative, s.neutral, s.sentiment_label,
                   r.total_score, r.score_breakdown,
                   resp.id as response_id, resp.suggested_response, 
                   resp.status, resp.edited_response
            FROM posts p
            LEFT JOIN sentiment_scores s ON p.id = s.post_id
            LEFT JOIN relevance_scores r ON p.id = r.post_id
            LEFT JOIN response_suggestions resp ON p.id = resp.post_id
            WHERE p.id = ?
        """, (post_id,)).fetchone()
        
        if not post:
            return "Post not found", 404
            
        post = dict(zip(post.keys(), post))
        if post.get('score_breakdown'):
            post['score_breakdown'] = json.loads(post['score_breakdown'])
        if post.get('metadata'):
            post['metadata'] = json.loads(post['metadata'])
    
    return render_template('post_detail.html', post=post)


@app.route('/response/<int:response_id>/approve', methods=['POST'])
def approve_response(response_id):
    """Approve a response suggestion."""
    with get_db() as conn:
        conn.execute("""
            UPDATE response_suggestions 
            SET status = 'approved', reviewed_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (response_id,))
        conn.commit()
    return jsonify({'status': 'success'})


@app.route('/response/<int:response_id>/reject', methods=['POST'])
def reject_response(response_id):
    """Reject a response suggestion."""
    with get_db() as conn:
        conn.execute("""
            UPDATE response_suggestions 
            SET status = 'rejected', reviewed_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (response_id,))
        conn.commit()
    return jsonify({'status': 'success'})


@app.route('/response/<int:response_id>/edit', methods=['POST'])
def edit_response(response_id):
    """Save an edited response."""
    edited_text = request.json.get('edited_response')
    with get_db() as conn:
        conn.execute("""
            UPDATE response_suggestions 
            SET status = 'edited', edited_response = ?, reviewed_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (edited_text, response_id))
        conn.commit()
    return jsonify({'status': 'success'})


@app.route('/analytics')
def analytics():
    """Analytics dashboard showing trends and performance."""
    days = int(request.args.get('days', 30))
    
    with get_db() as conn:
        # Platform performance over time
        platform_stats = conn.execute("""
            SELECT platform, date_bucket, posts_collected, high_priority_count,
                   avg_relevance_score, avg_sentiment_positive
            FROM platform_analytics
            WHERE date_bucket >= date('now', ?)
            ORDER BY date_bucket
        """, (f'-{days} days',)).fetchall()
        
        # Top keywords
        keywords = conn.execute("""
            SELECT keyword, SUM(occurrence_count) as total, 
                   AVG(avg_engagement) as avg_eng
            FROM keyword_trends
            WHERE date_bucket >= date('now', ?)
            GROUP BY keyword
            ORDER BY total DESC
            LIMIT 20
        """, (f'-{days} days',)).fetchall()
        
        # Sentiment distribution
        sentiment_dist = conn.execute("""
            SELECT sentiment_label, COUNT(*) as count
            FROM sentiment_scores
            GROUP BY sentiment_label
        """).fetchall()
        
        # Response stats
        response_stats = conn.execute("""
            SELECT status, COUNT(*) as count
            FROM response_suggestions
            GROUP BY status
        """).fetchall()
        
        # Recent job runs
        job_runs = conn.execute("""
            SELECT * FROM job_runs
            ORDER BY started_at DESC
            LIMIT 20
        """).fetchall()
    
    return render_template('analytics.html',
                          platform_stats=[dict(r) for r in platform_stats],
                          keywords=[dict(r) for r in keywords],
                          sentiment_dist=[dict(r) for r in sentiment_dist],
                          response_stats=[dict(r) for r in response_stats],
                          job_runs=[dict(r) for r in job_runs],
                          days=days)


@app.route('/settings', methods=['GET', 'POST'])
def settings():
    """Settings management page."""
    if request.method == 'POST':
        for key in ['artist_name', 'artist_bio', 'website_url', 'voice_tone',
                   'response_max_words', 'high_priority_threshold']:
            if key in request.form:
                set_setting(key, request.form[key])
        return redirect(url_for('settings'))
    
    settings_dict = {}
    with get_db() as conn:
        rows = conn.execute("SELECT key, value FROM settings").fetchall()
        settings_dict = {r['key']: r['value'] for r in rows}
    
    return render_template('settings.html', settings=settings_dict)


@app.route('/api/stats')
def api_stats():
    """API endpoint for dashboard stats."""
    with get_db() as conn:
        stats = {
            'total_posts': conn.execute("SELECT COUNT(*) FROM posts").fetchone()[0],
            'high_priority': conn.execute(
                "SELECT COUNT(*) FROM relevance_scores WHERE is_high_priority = TRUE"
            ).fetchone()[0],
            'pending_responses': conn.execute(
                "SELECT COUNT(*) FROM response_suggestions WHERE status = 'pending'"
            ).fetchone()[0],
            'approved_responses': conn.execute(
                "SELECT COUNT(*) FROM response_suggestions WHERE status = 'approved'"
            ).fetchone()[0],
        }
    return jsonify(stats)


@app.route('/api/run-job/<job_name>', methods=['POST'])
def run_job(job_name):
    """Manually trigger a job."""
    from scheduler import (reddit_monitoring_job, pinterest_monitoring_job,
                          etsy_monitoring_job, analysis_job, 
                          response_generation_job)
    
    jobs = {
        'reddit': reddit_monitoring_job,
        'pinterest': pinterest_monitoring_job,
        'etsy': etsy_monitoring_job,
        'analysis': analysis_job,
        'responses': response_generation_job,
    }
    
    if job_name in jobs:
        try:
            jobs[job_name]()
            return jsonify({'status': 'success', 'message': f'{job_name} job completed'})
        except Exception as e:
            return jsonify({'status': 'error', 'message': str(e)}), 500
    
    return jsonify({'status': 'error', 'message': 'Unknown job'}), 400


@app.route('/api/seed-demo', methods=['POST'])
def seed_demo():
    """Load demo data for showcasing the application."""
    try:
        from seed_demo_data import main as seed_main
        seed_main()
        return jsonify({'status': 'success', 'message': '🎨 Demo data loaded successfully! Redirecting to dashboard...'})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500


if __name__ == '__main__':
    init_db()
    app.run(debug=True, host='127.0.0.1', port=5000)
