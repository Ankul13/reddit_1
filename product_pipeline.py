# product_pipeline.py
from _future_ import annotations
import os
import json
import pandas as pd

from product_search import search_product  # your existing search util
from preprocess import preprocess_data     # your existing preprocessor
from sentiment_pipeline import run_sentiment  # your existing sentiment+emotion step
from pros_cons_filter import pros_cons_from_advanced_csv

PROCESSED_DIR = "processed_data"
os.makedirs(PROCESSED_DIR, exist_ok=True)

def run_full_pipeline(product_name: str, limit: int = 300):
    print(f"\n🚀 Running pipeline for: {product_name}\n")

    # 1) Fetch Reddit posts
    print("📥 Fetching Reddit data...")
    df = search_product(product_name, limit=limit)
    if df is None or df.empty:
        print("❌ No data found!")
        return None

    raw_file = os.path.join(PROCESSED_DIR, f"{product_name}_raw.csv")
    df.to_csv(raw_file, index=False)
    print(f"✅ Saved raw data → {raw_file}")

    # 2) Preprocess
    print("🧹 Preprocessing data...")
    clean_file = os.path.join(PROCESSED_DIR, f"{product_name}_clean.csv")
    df_clean = preprocess_data(raw_file, clean_file)
    if df_clean is None or (hasattr(df_clean, "empty") and df_clean.empty):
        print("❌ Preprocessing failed")
        return None
    print(f"✅ Clean data → {clean_file}")

    # 3) Sentiment + emotion
    print("💡 Running sentiment + emotion analysis...")
    advanced_file = os.path.join(PROCESSED_DIR, f"{product_name}_advanced.csv")
    # If run_sentiment returns a DataFrame, save it. If it writes to CSV, that's fine too.
    out = run_sentiment(clean_file, advanced_file)
    if isinstance(out, pd.DataFrame):
        out.to_csv(advanced_file, index=False)
    print(f"✅ Sentiment + emotion results → {advanced_file}")

    # 4) Pros & cons extraction (LLM)
    print("📊 Extracting pros and cons (LLM)...")
    pros_cons = pros_cons_from_advanced_csv(product_name, advanced_file)
    pros, cons = pros_cons.get("pros", []), pros_cons.get("cons", [])

    # Save summary JSON
    summary_path = os.path.join(PROCESSED_DIR, f"{product_name}_pros_cons.json")
    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump({"product": product_name, "pros": pros, "cons": cons}, f, ensure_ascii=False, indent=2)
    print(f"✅ Pros/Cons summary → {summary_path}")

    # Pretty print
    print("\n=== RESULTS SUMMARY ===")
    print(f"Product: {product_name}")
    print("\n✅ Pros:")
    for p in pros: 
        print(" +", p)
    print("\n❌ Cons:")
    for c in cons: 
        print(" -", c)
    print("\n📂 All results stored in processed_data/")

    return {
        "product": product_name,
        "raw_file": raw_file,
        "clean_file": clean_file,
        "advanced_file": advanced_file,
        "summary_file": summary_path,
        "pros": pros,
        "cons": cons,
    }

if __name__ == "_main_":
    product = input("🔎 Enter a product to analyze: ").strip()
    run_full_pipeline(product)