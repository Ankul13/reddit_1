# import os
# import json
# import re
# import pandas as pd
# import spacy
# import nltk
# from nltk.corpus import stopwords

# # Auto-download stopwords if not already
# nltk.download("stopwords", quiet=True)
# stop_words = set(stopwords.words("english"))

# # Load SpaCy model for lemmatization
# nlp = spacy.load("en_core_web_sm", disable=["parser", "ner"])

# def clean_text(text):
#     if not text:
#         return ""
    
#     # Lowercase
#     text = text.lower()
#     # Remove URLs
#     text = re.sub(r"http\S+|www\S+|https\S+", "", text)
#     # Remove special characters and numbers
#     text = re.sub(r"[^a-z\s]", " ", text)
#     # Tokenize and remove stopwords
#     tokens = [word for word in text.split() if word not in stop_words and len(word) > 2]
#     # Lemmatize using SpaCy
#     doc = nlp(" ".join(tokens))
#     lemmatized = [token.lemma_ for token in doc]
    
#     return " ".join(lemmatized)

# # Input folder
# input_dir = "stream_data"
# data = []

# # Loop through all JSONL files in stream_data/
# for filename in os.listdir(input_dir):
#     if filename.endswith(".jsonl"):
#         input_path = os.path.join(input_dir, filename)
#         category = filename.replace(".jsonl", "")  # e.g., "electronics"
        
#         with open(input_path, "r", encoding="utf-8") as f:
#             for line in f:
#                 obj = json.loads(line)
#                 text = obj.get("title", "") + " " + obj.get("selftext", "") + obj.get("body", "")
#                 cleaned = clean_text(text)
#                 if cleaned.strip():
#                     data.append({
#                         "category": category,
#                         "id": obj.get("id", ""),
#                         "subreddit": obj.get("subreddit", ""),
#                         "original_text": text,
#                         "cleaned_text": cleaned
#                     })

# # Save everything into one integrated CSV
# df = pd.DataFrame(data)
# os.makedirs("processed_data", exist_ok=True)
# output_file = "processed_data/all_stream_data_clean.csv"
# df.to_csv(output_file, index=False, encoding="utf-8")
# print(f"✅ Integrated CSV saved at {output_file}")








# import os
# import json
# import pandas as pd
# import re

# def clean_text(text):
#     if not isinstance(text, str):
#         return ""
#     text = text.lower()
#     text = re.sub(r"http\S+|www\S+", "", text)  # remove URLs
#     text = re.sub(r"[^a-z\s]", "", text)        # remove non-alphabet chars
#     return " ".join(text.split())

# def preprocess_data(input_folder="stream_data", output_csv="processed_data/all_stream_data_clean.csv"):
#     os.makedirs("processed_data", exist_ok=True)
#     all_records = []

#     for file in os.listdir(input_folder):
#         if not file.endswith(".jsonl"):
#             continue
#         path = os.path.join(input_folder, file)
#         with open(path, "r", encoding="utf-8") as f:
#             for line in f:
#                 try:
#                     obj = json.loads(line)
#                     text = obj.get("title", "") + " " + obj.get("selftext", "") + " " + obj.get("body", "")
#                     obj["cleaned_text"] = clean_text(text)
#                     all_records.append(obj)
#                 except Exception as e:
#                     print("Error reading line:", e)

#     if not all_records:
#         print("⚠️ No data found to preprocess.")
#         return None

#     df = pd.DataFrame(all_records)
#     df.to_csv(output_csv, index=False, encoding="utf-8")
#     print(f"✅ Preprocessed {len(df)} records -> {output_csv}")
#     return df

# if __name__ == "__main__":
#     preprocess_data()





import os
import re
import pandas as pd
from nltk.corpus import stopwords
import nltk

# Download stopwords if not already
nltk.download("stopwords", quiet=True)
stop_words = set(stopwords.words("english"))

def clean_text(text):
    """Clean and normalize text."""
    if not isinstance(text, str):
        return ""
    
    # lowercase
    text = text.lower()

    # remove URLs
    text = re.sub(r"http\S+|www\S+", "", text)

    # remove non-alphabetic chars (numbers, punctuation, emojis)
    text = re.sub(r"[^a-z\s]", " ", text)

    # remove stopwords
    words = [w for w in text.split() if w not in stop_words]

    return " ".join(words)


def preprocess_data(input_path, output_file):
    """
    Preprocess data from either:
    - a single CSV file
    - or a folder containing multiple CSVs
    Saves the cleaned result into output_file
    """
    dfs = []

    if os.path.isdir(input_path):  # case 1: folder
        for file in os.listdir(input_path):
            if file.endswith(".csv"):
                df = pd.read_csv(os.path.join(input_path, file))
                dfs.append(df)

    elif os.path.isfile(input_path):  # case 2: single CSV
        df = pd.read_csv(input_path)
        dfs.append(df)

    else:
        raise ValueError(f"Invalid path: {input_path}")

    if not dfs:
        print("⚠ No CSV files found!")
        return None

    # Combine all CSVs
    df_all = pd.concat(dfs, ignore_index=True)

    # Merge text fields if exist (title, selftext, body, etc.)
    text_cols = [col for col in ["title", "selftext", "body", "cleaned_text", "text"] if col in df_all.columns]
    if text_cols:
        df_all["raw_text"] = df_all[text_cols].astype(str).agg(" ".join, axis=1)
    else:
        df_all["raw_text"] = ""

    # Clean text
    df_all["cleaned_text"] = df_all["raw_text"].apply(clean_text)

    # Save clean file
    os.makedirs(os.path.dirname(output_file), exist_ok=True)
    df_all.to_csv(output_file, index=False, encoding="utf-8")

    print(f"✅ Preprocessed {len(df_all)} records -> {output_file}")
    return df_all


if __name__ == "__main__":
    # Example test run
    preprocess_data("processed_data/test_raw.csv", "processed_data/test_clean.csv")
