"""
Task Scheduler Module
Uses APScheduler to run monitoring jobs at configured intervals.
"""
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger
from datetime import datetime
import atexit

scheduler = BackgroundScheduler()


def reddit_monitoring_job():
    """Scheduled Reddit monitoring task."""
    print(f"[{datetime.now()}] Running Reddit monitoring...")
    from reddit_monitor import RedditMonitor
    try:
        monitor = RedditMonitor()
        monitor.run_full_collection()
    except Exception as e:
        print(f"Reddit monitoring failed: {e}")


def pinterest_monitoring_job():
    """Scheduled Pinterest monitoring task."""
    print(f"[{datetime.now()}] Running Pinterest monitoring...")
    from pinterest_monitor import get_pinterest_monitor
    try:
        monitor = get_pinterest_monitor()
        monitor.run_full_collection()
    except Exception as e:
        print(f"Pinterest monitoring failed: {e}")


def etsy_monitoring_job():
    """Scheduled Etsy monitoring task (weekly)."""
    print(f"[{datetime.now()}] Running Etsy monitoring...")
    from etsy_monitor import get_etsy_monitor
    try:
        monitor = get_etsy_monitor()
        monitor.run_full_collection()
    except Exception as e:
        print(f"Etsy monitoring failed: {e}")


def analysis_job():
    """Scheduled analysis pipeline."""
    print(f"[{datetime.now()}] Running analysis pipeline...")
    try:
        from sentiment_analysis import run_sentiment_analysis
        from relevance_scoring import run_relevance_scoring
        
        run_sentiment_analysis()
        run_relevance_scoring()
    except Exception as e:
        print(f"Analysis pipeline failed: {e}")


def response_generation_job():
    """Scheduled response generation."""
    print(f"[{datetime.now()}] Running response generation...")
    try:
        from response_generator import run_response_generation
        run_response_generation()
    except Exception as e:
        print(f"Response generation failed: {e}")


def update_analytics_job():
    """Update analytics aggregations."""
    print(f"[{datetime.now()}] Updating analytics...")
    from database import get_db
    from datetime import date
    
    try:
        with get_db() as conn:
            today = date.today().isoformat()
            
            for platform in ['reddit', 'pinterest', 'etsy']:
                # Aggregate today's stats
                stats = conn.execute("""
                    SELECT 
                        COUNT(*) as posts_collected,
                        SUM(CASE WHEN r.is_high_priority THEN 1 ELSE 0 END) as high_priority,
                        AVG(r.total_score) as avg_relevance,
                        AVG(s.positive) as avg_positive,
                        AVG(s.negative) as avg_negative,
                        SUM(p.upvotes) as total_upvotes,
                        SUM(p.comments_count) as total_comments
                    FROM posts p
                    LEFT JOIN relevance_scores r ON p.id = r.post_id
                    LEFT JOIN sentiment_scores s ON p.id = s.post_id
                    WHERE p.platform = ?
                    AND DATE(p.collected_at) = ?
                """, (platform, today)).fetchone()
                
                conn.execute("""
                    INSERT OR REPLACE INTO platform_analytics
                    (platform, date_bucket, posts_collected, high_priority_count,
                     avg_relevance_score, avg_sentiment_positive, avg_sentiment_negative,
                     total_upvotes, total_comments)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    platform, today,
                    stats['posts_collected'] or 0,
                    stats['high_priority'] or 0,
                    stats['avg_relevance'],
                    stats['avg_positive'],
                    stats['avg_negative'],
                    stats['total_upvotes'] or 0,
                    stats['total_comments'] or 0
                ))
            
            conn.commit()
        print("Analytics updated successfully")
    except Exception as e:
        print(f"Analytics update failed: {e}")


def setup_scheduler():
    """Configure and start the scheduler."""
    # Social monitoring every 2 hours
    scheduler.add_job(
        reddit_monitoring_job,
        IntervalTrigger(hours=2),
        id='reddit_monitor',
        name='Reddit Monitoring',
        replace_existing=True
    )
    
    scheduler.add_job(
        pinterest_monitoring_job,
        IntervalTrigger(hours=2),
        id='pinterest_monitor',
        name='Pinterest Monitoring',
        replace_existing=True
    )
    
    # Etsy weekly (every 7 days)
    scheduler.add_job(
        etsy_monitoring_job,
        IntervalTrigger(days=7),
        id='etsy_monitor',
        name='Etsy Monitoring',
        replace_existing=True
    )
    
    # Analysis every 2 hours (after monitoring)
    scheduler.add_job(
        analysis_job,
        IntervalTrigger(hours=2, minutes=15),
        id='analysis',
        name='Analysis Pipeline',
        replace_existing=True
    )
    
    # Response generation every 2 hours (after analysis)
    scheduler.add_job(
        response_generation_job,
        IntervalTrigger(hours=2, minutes=30),
        id='response_gen',
        name='Response Generation',
        replace_existing=True
    )
    
    # Analytics daily
    scheduler.add_job(
        update_analytics_job,
        IntervalTrigger(hours=24),
        id='analytics',
        name='Analytics Update',
        replace_existing=True
    )
    
    scheduler.start()
    atexit.register(lambda: scheduler.shutdown())
    
    print("Scheduler started with jobs:")
    for job in scheduler.get_jobs():
        print(f"  - {job.name}: {job.trigger}")


def run_all_jobs_now():
    """Run all jobs immediately (for testing/initial setup)."""
    print("Running all jobs now...")
    reddit_monitoring_job()
    pinterest_monitoring_job()
    analysis_job()
    response_generation_job()
    update_analytics_job()
    print("All jobs complete.")


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == '--run-now':
        run_all_jobs_now()
    else:
        setup_scheduler()
        print("\nScheduler running. Press Ctrl+C to stop.")
        try:
            while True:
                import time
                time.sleep(60)
        except KeyboardInterrupt:
            print("\nShutting down...")
