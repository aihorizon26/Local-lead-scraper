import yaml
from apscheduler.schedulers.blocking import BlockingScheduler
from loguru import logger
import sys

from agent.core import LeadScraperAgent

def run_daily_scrape():
    try:
        agent = LeadScraperAgent()
        agent.run()
    except Exception as e:
        logger.error(f"Scheduled agent run failed: {e}")

def main():
    try:
        with open("config.yaml", 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)
    except Exception as e:
        logger.error(f"Could not load config.yaml: {e}")
        sys.exit(1)
        
    schedule_time = config.get('run', {}).get('schedule_time', '07:00')
    schedule_tz = config.get('run', {}).get('schedule_timezone', 'Africa/Lagos')
    
    try:
        hour, minute = map(int, schedule_time.split(':'))
    except:
        hour, minute = 7, 0
        logger.warning(f"Invalid schedule_time {schedule_time}, defaulting to 07:00")
        
    logger.info(f"Starting scheduler. Next run scheduled at {hour:02d}:{minute:02d} {schedule_tz}")
    
    scheduler = BlockingScheduler(timezone=schedule_tz)
    scheduler.add_job(run_daily_scrape, 'cron', hour=hour, minute=minute)
    
    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        pass

if __name__ == "__main__":
    main()
