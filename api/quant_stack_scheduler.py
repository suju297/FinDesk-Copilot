import schedule
import time
from quant_stackexchange_scraper import scrape_quant_stackexchange

# Function to schedule the scraping task
def scheduled_scraper():
    print("Starting scheduled scraping...")
    scrape_quant_stackexchange(num_pages=5, output_file='quant_stackexchange_data.csv')

# Schedule the scraping to run every day at a specific time, e.g., 02:00 AM
schedule.every().day.at("02:00").do(scheduled_scraper)

print("Scheduler is running... Press Ctrl+C to stop.")

# Run the schedule indefinitely
while True:
    schedule.run_pending()
    time.sleep(60)  # Check every minute for scheduled tasks
