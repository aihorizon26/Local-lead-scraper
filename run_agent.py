import argparse
from loguru import logger
import sys

from agent.core import LeadScraperAgent

def main():
    parser = argparse.ArgumentParser(description="Run the local business lead scraper agent")
    parser.add_argument("--manual", action="store_true", help="Run the agent manually immediately")
    args = parser.parse_args()

    if args.manual:
        logger.info("Starting manual agent run...")
        try:
            agent = LeadScraperAgent()
            agent.run()
            logger.info("Manual run completed successfully.")
        except Exception as e:
            logger.error(f"Agent run failed: {e}")
            sys.exit(1)
    else:
        logger.info("Agent started without manual flag. Please use scheduler.py to run on a schedule, or pass --manual to run now.")

if __name__ == "__main__":
    main()
