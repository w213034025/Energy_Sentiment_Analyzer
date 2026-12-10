# NOTE: This module is designed to analyze the sentiment of financial headlines
# using PyTorch and the FinBERT model. It provides functionality to tag relevant
# financial instruments based on keywords and to compute a sentiment score along
# with confidence levels and operational alert status.

# Take a couple of seconds to load the model and tokenizer on first run.
# Subsequent runs will be faster.

import torch
from transformers import AutoTokenizer, AutoModelForSequenceClassification
import torch.nn.functional as F

MODEL_NAME = "ProsusAI/finbert"
tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
model = AutoModelForSequenceClassification.from_pretrained(MODEL_NAME)

TICKER_KEYWORDS = {
    "CL": ["wti", "crude", "oil", "opec", "brent", "barrel", "spr", "strait"],
    "NG": ["natural gas", "natgas", "lng", "bcf", "storage injection", "heating degree"],
    "RB": ["gasoline", "rbob", "blendstock", "refinery", "crack spread", "summer driving"],
    "HO": ["heating oil", "ulsd", "diesel", "distillate", "freeze", "freight"]
}

def tag_instruments(text: str) -> list[str]:
    text_lower = text.lower()
    matched = [ticker for ticker, kws in TICKER_KEYWORDS.items() if any(kw in text_lower for kw in kws)]
    return matched

def analyze_headline(headline: str, credibility_weight: float = 1.0) -> dict:
    inputs = tokenizer(headline, return_tensors="pt", truncation=True, max_length=128)
    with torch.no_grad():
        outputs = model(**inputs)
        probs = F.softmax(outputs.logits, dim=-1).squeeze().tolist()

    # FinBERT label order: [positive, negative, neutral]
    pos_prob, neg_prob, neu_prob = probs[0], probs[1], probs[2]
    raw_net_score = (pos_prob - neg_prob) * credibility_weight
    confidence = max(probs)

    # Determine operational alert status (|Score| >= 0.40 threshold from Q4)
    if confidence < 0.50:
        status = "LOW CONFIDENCE"
    elif raw_net_score >= 0.40:
        status = "BULLISH ALERT"
    elif raw_net_score <= -0.40:
        status = "BEARISH ALERT"
    else:
        status = "NEUTRAL"

    return {
        "net_score": round(raw_net_score, 2),
        "confidence": round(confidence * 100, 1),
        "status": status,
        "tickers": tag_instruments(headline)
    }
