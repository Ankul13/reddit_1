# product_search.py
import os
import json
import praw
import pandas as pd
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
from transformers import pipeline
import torch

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
# Sentiment + Emotion Models
# -----------------------------
device = 0 if torch.cuda.is_available() else -1

print("🔍 Loading models...")
emo_model_id = "joeddav/distilbert-base-uncased-go-emotions-student"
emo_classifier = pipeline("text-classification", model=emo_model_id, return_all_scores=True, device=device)

roberta_model_id = "distilbert-base-uncased-finetuned-sst-2-english"
roberta_classifier = pipeline("sentiment-analysis", model=roberta_model_id, device=device)

analyzer = SentimentIntensityAnalyzer()

# -----------------------------
# Search Reddit for a product
# -----------------------------
def search_product(product_name, limit=300):
    print(f"\n🔎 Searching Reddit for: {product_name} ...")
    posts = []
    for submission in reddit.subreddit("all").search(product_name, limit=limit):
        text = (submission.title or "") + " " + (submission.selftext or "")
        sent = analyzer.polarity_scores(text)

        posts.append({
            "id": submission.id,
            "title": submission.title,
            "text": submission.selftext,
            "url": submission.url,
            "score": submission.score,
            "num_comments": submission.num_comments,
            "sentiment_vader": sent,
            "created_utc": submission.created_utc
        })

    df = pd.DataFrame(posts)
    if df.empty:
        print("⚠️ No data found for this product.")
        return None

    # Run advanced sentiment + emotion analysis
    print("🚀 Running deep sentiment/emotion analysis...")
    emotions, sentiments = [], []
    for text in df["title"].astype(str):
        text = text[:512]  # avoid long text
        try:
            emo_scores = emo_classifier(text)[0]
            emo_dict = {item["label"]: item["score"] for item in emo_scores}
            sentiment = roberta_classifier(text)[0]
            sent_dict = {sentiment["label"]: sentiment["score"]}
        except Exception:
            emo_dict, sent_dict = {}, {}
        emotions.append(emo_dict)
        sentiments.append(sent_dict)

    df["emotions"], df["sentiment"] = emotions, sentiments
    return df

# -----------------------------
# Extract Pros & Cons
# -----------------------------
def extract_pros_cons(df, top_n=10):
    if df is None or df.empty:
        return [], []

    pros = df[df["sentiment"].astype(str).str.contains("POSITIVE", na=False)]["title"].head(top_n).tolist()
    cons = df[df["sentiment"].astype(str).str.contains("NEGATIVE", na=False)]["title"].head(top_n).tolist()
    return pros, cons

# -----------------------------
# Main run
# -----------------------------
if __name__ == "__main__":
    product = input("Enter product name to analyze: ").strip()
    df = search_product(product, limit=200)
    if df is not None:
        pros, cons = extract_pros_cons(df)
        print("\n✅ Analysis Complete!")
        print(f"\n📊 Total mentions collected: {len(df)}")

        print("\n✅ Pros (Top Feedback):")
        for p in pros: print("  +", p)

        print("\n❌ Cons (Top Complaints):")
        for c in cons: print("  -", c)

        os.makedirs("processed_data", exist_ok=True)
        out_path = f"processed_data/{product.replace(' ','_')}_analysis.csv"
        df.to_csv(out_path, index=False, encoding="utf-8")
        print(f"\n💾 Saved full analysis to {out_path}")
