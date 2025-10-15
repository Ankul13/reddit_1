# import os
# import json
# import time
# import threading
# import praw
# from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

# # -----------------------------
# # Load Reddit API credentials
# # -----------------------------
# with open("config.json", "r") as f:
#     cfg = json.load(f)

# reddit = praw.Reddit(
#     client_id=cfg["client_id"],
#     client_secret=cfg["client_secret"],
#     user_agent=cfg["user_agent"]
# )

# # -----------------------------
# # Define product categories
# # -----------------------------
# categories = {
#     "electronics": ["smartphone","laptop","headphones","camera","tablet","tv","smartwatch"],
#     "vehicles": ["car","tesla","bike","motorcycle","ev","scooter"],
#     "gaming": ["playstation","xbox","nintendo","gamingpc","gpu","console"],
#     "home_appliances": ["fridge","washing machine","vacuum","microwave","air conditioner"],
#     "fashion": ["shoes","clothes","watches","bags","jewelry"],
#     "software": ["windows","ios","android","apps","saas","cloud"],
#     "food": ["coffee","beer","snacks","cooking gadgets"]
# }

# os.makedirs("output", exist_ok=True)
# os.makedirs("stream_data", exist_ok=True)
# os.makedirs("historical_data", exist_ok=True)

# # -----------------------------
# # Collect subreddits by category
# # -----------------------------
# found = {}
# subreddit_to_category = {}

# print("🔍 Collecting subreddits by category...")
# for cat, keywords in categories.items():
#     subs = set()
#     for kw in keywords:
#         try:
#             for sr in reddit.subreddits.search(kw, limit=20):
#                 name = sr.display_name.lower()
#                 subs.add(name)
#                 if name not in subreddit_to_category:
#                     subreddit_to_category[name] = cat
#         except Exception as e:
#             print(f"Error while searching {kw}: {e}")
#             time.sleep(2)
#     found[cat] = sorted(list(subs))

# with open("output/product_categories_subreddits.json", "w", encoding="utf-8") as f:
#     json.dump(found, f, indent=2)

# with open("output/subreddit_to_category.json", "w", encoding="utf-8") as f:
#     json.dump(subreddit_to_category, f, indent=2)

# print("✅ Saved subreddit lists in output/")

# # -----------------------------
# # Sentiment Analyzer
# # -----------------------------
# analyzer = SentimentIntensityAnalyzer()

# def add_sentiment(text):
#     return analyzer.polarity_scores(text or "")

# # -----------------------------
# # Historical Fetch Mode
# # -----------------------------
# def fetch_historical(limit_per_sub=200):
#     print("📥 Fetching historical data...")
#     for cat, subs in found.items():
#         for sr in subs:
#             try:
#                 data = []
#                 for submission in reddit.subreddit(sr).new(limit=limit_per_sub):
#                     text = (submission.title or "") + "\n" + (submission.selftext or "")
#                     sent = add_sentiment(text)
#                     record = {
#                         "kind": "submission",
#                         "id": submission.id,
#                         "subreddit": sr,
#                         "category": cat,
#                         "title": submission.title,
#                         "selftext": submission.selftext,
#                         "created_utc": submission.created_utc,
#                         "score": submission.score,
#                         "num_comments": submission.num_comments,
#                         "sentiment": sent,
#                         "url": submission.url
#                     }
#                     data.append(record)
#                 if data:
#                     path = f"historical_data/{cat}__{sr}.jsonl"
#                     with open(path, "w", encoding="utf-8") as f:
#                         for d in data:
#                             f.write(json.dumps(d, ensure_ascii=False) + "\n")
#                     print(f"  ✅ Saved {len(data)} posts from r/{sr} -> {path}")
#             except Exception as e:
#                 print("Error fetching from", sr, e)

# # -----------------------------
# # Real-Time Streaming
# # -----------------------------
# def safe_write(path, obj):
#     with open(path, "a", encoding="utf-8") as f:
#         f.write(json.dumps(obj, ensure_ascii=False) + "\n")

# def stream_submissions(category, subs):
#     sr_string = "+".join(subs)
#     subreddit = reddit.subreddit(sr_string)
#     print(f"[{category}] Streaming submissions from {len(subs)} subreddits...")
#     for submission in subreddit.stream.submissions(skip_existing=True):
#         try:
#             text = (submission.title or "") + "\n" + (submission.selftext or "")
#             sent = add_sentiment(text)
#             record = {
#                 "kind": "submission",
#                 "id": submission.id,
#                 "subreddit": submission.subreddit.display_name.lower(),
#                 "category": category,
#                 "title": submission.title,
#                 "selftext": submission.selftext,
#                 "author": str(submission.author) if submission.author else None,
#                 "created_utc": submission.created_utc,
#                 "score": submission.score,
#                 "num_comments": submission.num_comments,
#                 "sentiment": sent,
#                 "url": submission.url
#             }
#             safe_write(f"stream_data/{category}.jsonl", record)
#         except Exception as e:
#             print("Error in submission:", e)

# def stream_comments(category, subs):
#     sr_string = "+".join(subs)
#     subreddit = reddit.subreddit(sr_string)
#     print(f"[{category}] Streaming comments from {len(subs)} subreddits...")
#     for comment in subreddit.stream.comments(skip_existing=True):
#         try:
#             text = comment.body or ""
#             sent = add_sentiment(text)
#             record = {
#                 "kind": "comment",
#                 "id": comment.id,
#                 "subreddit": comment.subreddit.display_name.lower(),
#                 "category": category,
#                 "body": comment.body,
#                 "author": str(comment.author) if comment.author else None,
#                 "created_utc": comment.created_utc,
#                 "score": comment.score,
#                 "parent_id": comment.parent_id,
#                 "link_id": comment.link_id,
#                 "sentiment": sent
#             }
#             safe_write(f"stream_data/{category}.jsonl", record)
#         except Exception as e:
#             print("Error in comment:", e)

# def start_streaming():
#     threads = []
#     for category, subs in found.items():
#         if not subs:
#             continue
#         t1 = threading.Thread(target=stream_submissions, args=(category, subs), daemon=True)
#         t2 = threading.Thread(target=stream_comments, args=(category, subs), daemon=True)
#         t1.start()
#         t2.start()
#         threads.extend([t1, t2])

#     print("🚀 Streaming started! Data will appear in stream_data/ folder.")
#     try:
#         while True:
#             time.sleep(10)
#     except KeyboardInterrupt:
#         print("🛑 Stopped streaming.")

# # -----------------------------
# # Main Menu
# # -----------------------------
# if __name__ == "__main__":
#     print("\nChoose a mode:")
#     print("1. Historical fetch (immediate dataset)")
#     print("2. Real-time streaming (continuous)")
#     choice = input("Enter 1 or 2: ").strip()

#     if choice == "1":
#         fetch_historical(limit_per_sub=200)   # fetch 200 posts per subreddit
#     elif choice == "2":
#         start_streaming()
#     else:
#         print("Invalid choice. Exiting.")









# import os
# import json
# import time
# import threading
# import praw
# from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
# from datetime import datetime

# # -----------------------------
# # Load Reddit API credentials
# # -----------------------------
# with open("config.json", "r") as f:
#     cfg = json.load(f)

# reddit = praw.Reddit(
#     client_id=cfg["client_id"],
#     client_secret=cfg["client_secret"],
#     user_agent=cfg["user_agent"]
# )

# # -----------------------------
# # Define product categories
# # -----------------------------
# categories = {
#     "electronics": ["smartphone","laptop","headphones","camera","tablet","tv","smartwatch"],
#     "vehicles": ["car","tesla","bike","motorcycle","ev","scooter"],
#     "gaming": ["playstation","xbox","nintendo","gamingpc","gpu","console"],
#     "home_appliances": ["fridge","washing machine","vacuum","microwave","air conditioner"],
#     "fashion": ["shoes","clothes","watches","bags","jewelry"],
#     "software": ["windows","ios","android","apps","saas","cloud"],
#     "food": ["coffee","beer","snacks","cooking gadgets"]
# }

# os.makedirs("output", exist_ok=True)
# os.makedirs("stream_data", exist_ok=True)
# os.makedirs("historical_data", exist_ok=True)

# # -----------------------------
# # Collect subreddits by category
# # -----------------------------
# found = {}
# subreddit_to_category = {}

# print("🔍 Collecting subreddits by category...")
# for cat, keywords in categories.items():
#     subs = set()
#     for kw in keywords:
#         try:
#             for sr in reddit.subreddits.search(kw, limit=20):
#                 name = sr.display_name.lower()
#                 subs.add(name)
#                 if name not in subreddit_to_category:
#                     subreddit_to_category[name] = cat
#         except Exception as e:
#             print(f"Error while searching {kw}: {e}")
#             time.sleep(2)
#     found[cat] = sorted(list(subs))

# with open("output/product_categories_subreddits.json", "w", encoding="utf-8") as f:
#     json.dump(found, f, indent=2)

# with open("output/subreddit_to_category.json", "w", encoding="utf-8") as f:
#     json.dump(subreddit_to_category, f, indent=2)

# print("✅ Saved subreddit lists in output/")

# # -----------------------------
# # Sentiment Analyzer
# # -----------------------------
# analyzer = SentimentIntensityAnalyzer()

# def add_sentiment(text):
#     return analyzer.polarity_scores(text or "")

# # -----------------------------
# # Historical Fetch Mode
# # -----------------------------
# def fetch_historical(limit_per_sub=200):
#     print("📥 Fetching historical data...")
#     for cat, subs in found.items():
#         for sr in subs:
#             try:
#                 data = []
#                 for submission in reddit.subreddit(sr).new(limit=limit_per_sub):
#                     text = (submission.title or "") + "\n" + (submission.selftext or "")
#                     sent = add_sentiment(text)
#                     record = {
#                         "kind": "submission",
#                         "id": submission.id,
#                         "subreddit": sr,
#                         "category": cat,
#                         "title": submission.title,
#                         "selftext": submission.selftext,
#                         "created_utc": submission.created_utc,
#                         "score": submission.score,
#                         "num_comments": submission.num_comments,
#                         "sentiment": sent,
#                         "url": submission.url
#                     }
#                     data.append(record)
#                 if data:
#                     path = f"historical_data/{cat}__{sr}.jsonl"
#                     with open(path, "w", encoding="utf-8") as f:
#                         for d in data:
#                             f.write(json.dumps(d, ensure_ascii=False) + "\n")
#                     print(f"  ✅ Saved {len(data)} posts from r/{sr} -> {path}")
#             except Exception as e:
#                 print("Error fetching from", sr, e)

# # -----------------------------
# # Real-Time Streaming (Safe Stop)
# # -----------------------------
# def safe_write(path, obj):
#     with open(path, "a", encoding="utf-8") as f:
#         f.write(json.dumps(obj, ensure_ascii=False) + "\n")

# def stream_submissions(category, subs, limit=50, duration=60):
#     sr_string = "+".join(subs)
#     subreddit = reddit.subreddit(sr_string)
#     print(f"[{category}] Streaming submissions (limit={limit}, duration={duration}s)...")

#     count = 0
#     start_time = time.time()

#     for submission in subreddit.stream.submissions(skip_existing=True):
#         if count >= limit or (time.time() - start_time) > duration:
#             break
#         try:
#             text = (submission.title or "") + "\n" + (submission.selftext or "")
#             sent = add_sentiment(text)
#             record = {
#                 "kind": "submission",
#                 "id": submission.id,
#                 "subreddit": submission.subreddit.display_name.lower(),
#                 "category": category,
#                 "title": submission.title,
#                 "selftext": submission.selftext,
#                 "author": str(submission.author) if submission.author else None,
#                 "created_utc": submission.created_utc,
#                 "score": submission.score,
#                 "num_comments": submission.num_comments,
#                 "sentiment": sent,
#                 "url": submission.url
#             }
#             safe_write(f"stream_data/{category}.jsonl", record)
#             count += 1
#             print(f"📥 {category} submission {count}/{limit}")
#         except Exception as e:
#             print("Error in submission:", e)

# def stream_comments(category, subs, limit=50, duration=60):
#     sr_string = "+".join(subs)
#     subreddit = reddit.subreddit(sr_string)
#     print(f"[{category}] Streaming comments (limit={limit}, duration={duration}s)...")

#     count = 0
#     start_time = time.time()

#     for comment in subreddit.stream.comments(skip_existing=True):
#         if count >= limit or (time.time() - start_time) > duration:
#             break
#         try:
#             text = comment.body or ""
#             sent = add_sentiment(text)
#             record = {
#                 "kind": "comment",
#                 "id": comment.id,
#                 "subreddit": comment.subreddit.display_name.lower(),
#                 "category": category,
#                 "body": comment.body,
#                 "author": str(comment.author) if comment.author else None,
#                 "created_utc": comment.created_utc,
#                 "score": comment.score,
#                 "parent_id": comment.parent_id,
#                 "link_id": comment.link_id,
#                 "sentiment": sent
#             }
#             safe_write(f"stream_data/{category}.jsonl", record)
#             count += 1
#             print(f"💬 {category} comment {count}/{limit}")
#         except Exception as e:
#             print("Error in comment:", e)

# def start_streaming(limit=50, duration=60):
#     threads = []
#     for category, subs in found.items():
#         if not subs:
#             continue
#         t1 = threading.Thread(target=stream_submissions, args=(category, subs, limit, duration), daemon=True)
#         t2 = threading.Thread(target=stream_comments, args=(category, subs, limit, duration), daemon=True)
#         t1.start()
#         t2.start()
#         threads.extend([t1, t2])

#     for t in threads:
#         t.join()  # Wait until all threads finish
#     print("🛑 Streaming finished (all categories reached limit or timeout).")

# # -----------------------------
# # Main Menu
# # -----------------------------
# if __name__ == "__main__":
#     print("\nChoose a mode:")
#     print("1. Historical fetch (immediate dataset)")
#     print("2. Real-time streaming (controlled)")
#     choice = input("Enter 1 or 2: ").strip()

#     if choice == "1":
#         fetch_historical(limit_per_sub=200)   # fetch 200 posts per subreddit
#     elif choice == "2":
#         limit = int(input("Max items per category (default=50): ") or 50)
#         duration = int(input("Max duration in seconds (default=60): ") or 60)
#         start_streaming(limit=limit, duration=duration)
#     else:
#         print("Invalid choice. Exiting.")





import os
import json
import time
import threading
import datetime
import praw
from collections import Counter
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

# -----------------------------
# Load Reddit API credentials
# -----------------------------
with open("config.json", "r") as f:
    cfg = json.load(f)

reddit = praw.Reddit(
    client_id=cfg["client_id"],
    client_secret=cfg["client_secret"],
    user_agent=cfg["user_agent"]
)

# -----------------------------
# Define product categories
# -----------------------------
categories = {
    
    "smartphones": ["iPhone", "Samsung Galaxy", "OnePlus", "Google Pixel"],
    "laptops": ["MacBook", "Dell XPS", "Lenovo ThinkPad", "HP Spectre"],
    "gaming": ["PlayStation", "Xbox", "Nintendo Switch", "Gaming PC"],
    "wearables": ["Apple Watch", "Fitbit", "Garmin", "Samsung Galaxy Watch"],
    "audio": ["AirPods", "Sony WH1000XM5", "Bose QC45", "JBL speakers"],
    "home_appliances": ["Dyson Vacuum", "iRobot Roomba", "LG Refrigerator", "Whirlpool Washing Machine"],
    "cameras": ["Canon EOS", "Nikon D850", "Sony Alpha", "GoPro"],
    "automobiles": ["Tesla Model 3", "Ford F150", "Toyota Corolla", "BMW X5"],
    "software": ["Microsoft Office", "Adobe Photoshop", "Slack", "Zoom"],
    "internet_services": ["Netflix", "Spotify", "Amazon Prime", "Disney+"],
    "food_drinks": ["Coca-Cola", "Pepsi", "Starbucks", "Red Bull"],
    "cosmetics": ["L’Oreal", "Maybelline", "MAC", "Sephora"],
    "fashion": ["Nike", "Adidas", "Zara", "H&M"],
    "banking_finance": ["PayPal", "Stripe", "JP Morgan", "Revolut"],
    "cloud_services": ["AWS", "Google Cloud", "Microsoft Azure", "Oracle Cloud"],


}

os.makedirs("output", exist_ok=True)
os.makedirs("stream_data", exist_ok=True)
os.makedirs("historical_data", exist_ok=True)
os.makedirs("processed_data", exist_ok=True)

# -----------------------------
# Collect subreddits by category
# -----------------------------
found = {}
subreddit_to_category = {}

print("🔍 Collecting subreddits by category...")
for cat, keywords in categories.items():
    subs = set()
    for kw in keywords:
        try:
            for sr in reddit.subreddits.search(kw, limit=10):
                name = sr.display_name.lower()
                subs.add(name)
                if name not in subreddit_to_category:
                    subreddit_to_category[name] = cat
        except Exception as e:
            print(f"Error while searching {kw}: {e}")
            time.sleep(2)
    found[cat] = sorted(list(subs))

with open("output/product_categories_subreddits.json", "w", encoding="utf-8") as f:
    json.dump(found, f, indent=2)

with open("output/subreddit_to_category.json", "w", encoding="utf-8") as f:
    json.dump(subreddit_to_category, f, indent=2)

print("✅ Saved subreddit lists in output/")

# -----------------------------
# Sentiment Analyzer
# -----------------------------
analyzer = SentimentIntensityAnalyzer()

def add_sentiment(text):
    return analyzer.polarity_scores(text or "")

# -----------------------------
# Historical Fetch Mode
# -----------------------------
def fetch_historical(limit_per_sub=200):
    print("📥 Fetching historical data...")
    for cat, subs in found.items():
        for sr in subs:
            try:
                data = []
                for submission in reddit.subreddit(sr).new(limit=limit_per_sub):
                    text = (submission.title or "") + "\n" + (submission.selftext or "")
                    sent = add_sentiment(text)
                    record = {
                        "kind": "submission",
                        "id": submission.id,
                        "subreddit": sr,
                        "category": cat,
                        "title": submission.title,
                        "selftext": submission.selftext,
                        "created_utc": submission.created_utc,
                        "score": submission.score,
                        "num_comments": submission.num_comments,
                        "sentiment": sent,
                        "url": submission.url
                    }
                    data.append(record)
                if data:
                    path = f"historical_data/{cat}__{sr}.jsonl"
                    with open(path, "w", encoding="utf-8") as f:
                        for d in data:
                            f.write(json.dumps(d, ensure_ascii=False) + "\n")
                    print(f"  ✅ Saved {len(data)} posts from r/{sr} -> {path}")
            except Exception as e:
                print("Error fetching from", sr, e)

# -----------------------------
# Real-Time Streaming (Safe Stop)
# -----------------------------
def safe_write(path, obj):
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(obj, ensure_ascii=False) + "\n")

def stream_submissions(category, subs, limit=50, duration=60):
    sr_string = "+".join(subs)
    subreddit = reddit.subreddit(sr_string)
    print(f"[{category}] Streaming submissions (limit={limit}, duration={duration}s)...")

    count = 0
    start_time = time.time()

    for submission in subreddit.stream.submissions(skip_existing=True):
        if count >= limit or (time.time() - start_time) > duration:
            break
        try:
            text = (submission.title or "") + "\n" + (submission.selftext or "")
            sent = add_sentiment(text)
            record = {
                "kind": "submission",
                "id": submission.id,
                "subreddit": submission.subreddit.display_name.lower(),
                "category": category,
                "title": submission.title,
                "selftext": submission.selftext,
                "author": str(submission.author) if submission.author else None,
                "created_utc": submission.created_utc,
                "score": submission.score,
                "num_comments": submission.num_comments,
                "sentiment": sent,
                "url": submission.url
            }
            safe_write(f"stream_data/{category}.jsonl", record)
            count += 1
            print(f"📥 {category} submission {count}/{limit}")
        except Exception as e:
            print("Error in submission:", e)

def stream_comments(category, subs, limit=50, duration=60):
    sr_string = "+".join(subs)
    subreddit = reddit.subreddit(sr_string)
    print(f"[{category}] Streaming comments (limit={limit}, duration={duration}s)...")

    count = 0
    start_time = time.time()

    for comment in subreddit.stream.comments(skip_existing=True):
        if count >= limit or (time.time() - start_time) > duration:
            break
        try:
            text = comment.body or ""
            sent = add_sentiment(text)
            record = {
                "kind": "comment",
                "id": comment.id,
                "subreddit": comment.subreddit.display_name.lower(),
                "category": category,
                "body": comment.body,
                "author": str(comment.author) if comment.author else None,
                "created_utc": comment.created_utc,
                "score": comment.score,
                "parent_id": comment.parent_id,
                "link_id": comment.link_id,
                "sentiment": sent
            }
            safe_write(f"stream_data/{category}.jsonl", record)
            count += 1
            print(f"💬 {category} comment {count}/{limit}")
        except Exception as e:
            print("Error in comment:", e)

def start_streaming(limit=50, duration=60):
    threads = []
    for category, subs in found.items():
        if not subs:
            continue
        t1 = threading.Thread(target=stream_submissions, args=(category, subs, limit, duration), daemon=True)
        t2 = threading.Thread(target=stream_comments, args=(category, subs, limit, duration), daemon=True)
        t1.start()
        t2.start()
        threads.extend([t1, t2])

    for t in threads:
        t.join()
    print("🛑 Streaming finished (all categories reached limit or timeout).")

# -----------------------------
# Product Analysis Mode
# -----------------------------
def analyze_product(product, limit=100):
    print(f"\n🔎 Analyzing product: {product} ...")
    results = []
    for submission in reddit.subreddit("all").search(product, sort="new", limit=limit):
        text = (submission.title or "") + " " + (submission.selftext or "")
        sentiment = analyzer.polarity_scores(text)
        results.append({"title": submission.title, "sentiment": sentiment})

    # Split into Pros/Cons
    pros, cons = [], []
    for r in results:
        if r["sentiment"]["compound"] > 0.2:
            pros.append(r["title"])
        elif r["sentiment"]["compound"] < -0.2:
            cons.append(r["title"])

    print("\n✅ Pros (Positive Mentions):")
    for p in pros[:5]:
        print(" +", p)

    print("\n⚠️ Cons (Negative Mentions):")
    for c in cons[:5]:
        print(" -", c)

# -----------------------------
# Main Menu
# -----------------------------
if __name__ == "__main__":
    print("\nChoose a mode:")
    print("1. Historical fetch (categories)")
    print("2. Real-time streaming (categories)")
    print("3. Product analysis (any keyword)")

    choice = input("Enter 1, 2, or 3: ").strip()

    if choice == "1":
        fetch_historical(limit_per_sub=200)
    elif choice == "2":
        limit = int(input("Max items per category (default=50): ") or 50)
        duration = int(input("Max duration in seconds (default=60): ") or 60)
        start_streaming(limit=limit, duration=duration)
    elif choice == "3":
        product = input("Enter product name (e.g. iPhone 17): ")
        analyze_product(product, limit=200)
    else:
        print("Invalid choice. Exiting.")


