# pros_cons_filter.py
from _future_ import annotations
from typing import List, Dict, Any
import ast
import pandas as pd

from llm_pros_cons import extract_pros_cons, batch_aggregate

def pros_cons_for_comment(product: str, comment: str, sentiment: str, emotions: List[str]) -> Dict[str, List[str]]:
    return extract_pros_cons(product, comment, sentiment, emotions)

def pros_cons_for_batch(product: str, batch: List[Dict[str, Any]]) -> Dict[str, List[str]]:
    """
    batch: list of {"comment": str, "sentiment": str, "emotions": [str]}
    Returns: {"pros": [...], "cons": [...]}
    """
    return batch_aggregate(product, batch)

def _parse_emotions_cell(val) -> List[str]:
    """
    Handle emotions stored as list or as string like "['joy','anger']".
    """
    if isinstance(val, list):
        return [str(x) for x in val]
    if isinstance(val, str):
        try:
            parsed = ast.literal_eval(val)
            if isinstance(parsed, list):
                return [str(x) for x in parsed]
        except Exception:
            pass
        return [val] if val else []
    return []

def pros_cons_from_advanced_csv(product: str, advanced_csv_path: str) -> Dict[str, List[str]]:
    """
    Build the batch from the CSV produced after sentiment+emotion.
    Tries to auto-detect column names for text/sentiment/emotions.
    """
    df = pd.read_csv(advanced_csv_path)

    # Choose a text column
    text_col_candidates = ["cleaned_text", "text", "body", "comment"]
    text_col = next((c for c in text_col_candidates if c in df.columns), None)
    if text_col is None:
        raise ValueError(f"No text column found. Tried: {text_col_candidates}")

    # Choose a sentiment column
    sent_col_candidates = ["sentiment", "sentiment_label", "sent_label"]
    sent_col = next((c for c in sent_col_candidates if c in df.columns), None)
    if sent_col is None:
        # default to 'mixed' if not present
        df["_sentiment_"] = "mixed"
        sent_col = "_sentiment_"

    # Choose an emotions column
    emo_col_candidates = ["emotions", "emotion_labels"]
    emo_col = next((c for c in emo_col_candidates if c in df.columns), None)
    if emo_col is None:
        df["_emotions_"] = [[] for _ in range(len(df))]
        emo_col = "_emotions_"

    batch = []
    for _, row in df.iterrows():
        comment = str(row[text_col]) if pd.notna(row[text_col]) else ""
        if not comment.strip():
            continue
        sentiment = str(row[sent_col]) if pd.notna(row[sent_col]) else "mixed"
        emotions = _parse_emotions_cell(row[emo_col])
        batch.append({"comment": comment, "sentiment": sentiment, "emotions": emotions})

    return pros_cons_for_batch(product, batch)