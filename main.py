import os
import csv
import sys
from dotenv import load_dotenv
from celery import Celery
from scraper import scrape_ebay
from analizer import build_analysis_graph
from visualizer import create_dashboard

load_dotenv(verbose=True)

# Celery configuration
app = Celery('ebay_monitor', broker='redis://localhost:6379/0', backend='redis://localhost:6379/0')

# Ensure events are sent so the monitor can see them
app.conf.worker_send_task_events = True
app.conf.task_send_sent_event = True

@app.task(name="ebay_monitor.run_market_monitor")
def run_market_monitor(search_query):
    """
    Orchestrates the scraping, analysis, and visualization pipeline.
    """
    print(f"=== Starting Market Monitor for: {search_query} ===")
    
    # 1. Scrape Data
    scraped_data = scrape_ebay(search_query)
    if not scraped_data:
        print("=== Monitor: No data found. Aborting. ===")
        return
    
    # 2. Analyze Data (using LangGraph)
    print("=== Monitor: Starting Analysis... ===")
    analysis_graph = build_analysis_graph()
    result = analysis_graph.invoke({
        "search_query": search_query, 
        "scraped_data": scraped_data, 
        "analysis": ""
    })
    analysis_text = result.get("analysis", "Analysis failed.")
    
    print("\n=== Gemini Analysis Summary ===\n")
    print(analysis_text[:500] + "..." if len(analysis_text) > 500 else analysis_text)
    print("\n===============================\n")

    # 3. Save Data to CSV
    filename = f"ebay_data_{search_query.replace(' ', '_')}.csv"
    try:
        with open(filename, 'w', newline='', encoding='utf-8-sig') as f:
            writer = csv.DictWriter(f, fieldnames=["Product Name", "Price"])
            writer.writeheader()
            writer.writerows(scraped_data)
        print(f"=== Monitor: Data saved to {filename} ===")
    except Exception as e:
        print(f"=== Monitor: Failed to save CSV: {e} ===")

    # 4. Visualize Data
    print("=== Monitor: Generating Dashboard... ===")
    create_dashboard(scraped_data, search_query, analysis_text)
    
    return {"status": "success", "count": len(scraped_data)}

if __name__ == "__main__":
    # Check for API Key
    if not os.environ.get("GOOGLE_API_KEY"):
        print("WARNING: GOOGLE_API_KEY not found. AI analysis will fail.")

    search_term = "gaming laptop"
    
    # Check if we want to run in eager mode (local test) or dispatch to worker
    if len(sys.argv) > 1 and sys.argv[1] == "--local":
        print("Running in LOCAL (Eager) mode...")
        app.conf.task_always_eager = True
        app.conf.task_store_eager_result = True
        run_market_monitor.delay(search_term)
    else:
        print("Dispatching task to Celery Worker...")
        # Ensure we are NOT eager
        app.conf.task_always_eager = False
        task = run_market_monitor.delay(search_term)
        print(f"Task dispatched! ID: {task.id}")
        print("Make sure you have a worker running: celery -A main worker -E --loglevel=info")
        print("And the monitor running: python monitor.py")
