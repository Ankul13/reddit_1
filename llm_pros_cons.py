# llm_pros_cons.py
# Lightweight pros/cons extractor using a 7B instruct LLM in 4-bit (fits 8GB VRAM)

from _future_ import annotations
import json
from typing import List, Dict, Any
import torch

from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig, pipeline
from sentence_transformers import SentenceTransformer, util

# ====== Choose one 7B model ======
# Great default: fast + accurate for extraction
MODEL_ID = "mistralai/Mistral-7B-Instruct-v0.3"
# Alternatives you can swap:
# MODEL_ID = "Qwen/Qwen2.5-7B-Instruct"              # strong multilingual
# MODEL_ID = "meta-llama/Meta-Llama-3.1-8B-Instruct" # slightly bigger, still ok in 4-bit

# ====== Quantization config (fits on 8GB 1650 Ti) ======
bnb_config = BitsAndBytesConfig(
    load_in_4bit=True,
    bnb_4bit_quant_type="nf4",
    bnb_4bit_compute_dtype=torch.float16,  # safer on GTX 16xx than bfloat16
    bnb_4bit_use_double_quant=True,
)

_tokenizer = None
_llm = None
_pipe = None
_embedder = None

SYSTEM_PROMPT = (
    "You extract product pros and cons from Reddit comments.\n"
    "Rules:\n"
    "- Output ONLY valid JSON.\n"
    '- JSON schema: {"pros": [string], "cons": [string], "evidence_spans": [string]}\n'
    "- Use short factual phrases (<=10 words each).\n"
    "- If none, return empty lists.\n"
    "- Never add facts beyond the comment.\n"
)

def _lazy_init():
    global _tokenizer, _llm, _pipe, _embedder
    if _tokenizer is None:
        _tokenizer = AutoTokenizer.from_pretrained(MODEL_ID, use_fast=True)
    if _llm is None:
        _llm = AutoModelForCausalLM.from_pretrained(
            MODEL_ID,
            device_map="auto",
            quantization_config=bnb_config,
            torch_dtype="auto"
        )
    if _pipe is None:
        _pipe = pipeline(
            "text-generation",
            model=_llm,
            tokenizer=_tokenizer,
            temperature=0.0,   # deterministic JSON
            top_p=0.9,
            do_sample=False,
            max_new_tokens=256,
        )
    if _embedder is None:
        _embedder = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")

def _chat(user_content: str) -> str:
    _lazy_init()
    prompt = _tokenizer.apply_chat_template(
        [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_content},
        ],
        tokenize=False,
        add_generation_prompt=True
    )
    out = _pipe(prompt)[0]["generated_text"][len(prompt):].strip()
    return out

def _parse_json(text: str) -> Dict[str, List[str]]:
    start = text.find("{")
    end = text.rfind("}")
    result = {"pros": [], "cons": [], "evidence_spans": []}
    if start != -1 and end != -1:
        try:
            obj = json.loads(text[start:end+1])
            for k in result.keys():
                v = obj.get(k, [])
                if isinstance(v, list):
                    result[k] = [str(x).strip()[:120] for x in v if isinstance(x, (str, int, float))]
        except Exception:
            pass
    return result

def extract_pros_cons(product: str, comment: str, sentiment: str = "mixed", emotions: List[str] | None = None) -> Dict[str, List[str]]:
    """
    Call this after your sentiment/emotion step for each Reddit comment.
    """
    _lazy_init()
    emotions = emotions or []
    user = (
        f'Product: "{product}"\n'
        f'Comment: "{comment}"\n'
        f"Context: sentiment={sentiment}, emotions={emotions}\n"
        f"Extract pros/cons strictly per the JSON schema."
    )
    txt = _chat(user)
    return _parse_json(txt)

def dedup_phrases(phrases: List[str], sim_thresh: float = 0.82) -> List[str]:
    _lazy_init()
    if not phrases:
        return []
    embs = _embedder.encode(phrases, normalize_embeddings=True)
    kept: List[str] = []
    used = [False] * len(phrases)
    for i in range(len(phrases)):
        if used[i]:
            continue
        group = [phrases[i]]
        used[i] = True
        for j in range(i + 1, len(phrases)):
            if used[j]:
                continue
            if float(util.cos_sim(embs[i], embs[j])) >= sim_thresh:
                group.append(phrases[j])
                used[j] = True
        kept.append(sorted(group, key=len)[0])  # shortest representative
    return kept

def batch_aggregate(product: str, items: List[Dict[str, Any]]) -> Dict[str, List[str]]:
    """
    items: [{"comment": str, "sentiment": str, "emotions": [str]}]
    """
    all_pros, all_cons = [], []
    for it in items:
        r = extract_pros_cons(product, it["comment"], it.get("sentiment", "mixed"), it.get("emotions", []))
        all_pros += r["pros"]
        all_cons += r["cons"]
    return {"pros": dedup_phrases(all_pros), "cons": dedup_phrases(all_cons)}