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
    "NG": ["natural gas", "natgas", "lng", "bcf", "storage injection", "heating degree", "gulf coast"],
    "RB": ["gasoline", "rbob", "blendstock", "refinery", "refiners", "crack spread", "summer driving"],
    "HO": ["heating oil", "ulsd", "diesel", "distillate", "freeze", "freight"]
}

# Commodity supply-shock adjustments (supply cuts/draws = bullish; injections/builds = bearish)
BULLISH_SUPPLY_TERMS = ["production cut", "inventory draw", "stocks unexpectedly fell", "bottleneck", "outage", "polar vortex"]
BEARISH_SUPPLY_TERMS = ["storage injection", "inventory build", "flood crude", "mild winter", "lowers demand"]

def tag_instruments(text: str) -> list[str]:
    text_lower = text.lower()
    return [ticker for ticker, kws in TICKER_KEYWORDS.items() if any(kw in text_lower for kw in kws)]

def analyze_headline(headline: str, credibility_weight: float = 1.0) -> dict:
    inputs = tokenizer(headline, return_tensors="pt", truncation=True, max_length=128)
    with torch.no_grad():
        outputs = model(**inputs)
        probs = F.softmax(outputs.logits, dim=-1).squeeze().tolist()

    pos_prob, neg_prob, neu_prob = probs[0], probs[1], probs[2]
    raw_net_score = (pos_prob - neg_prob) * credibility_weight
    confidence = max(probs)

    text_lower = headline.lower()
    if any(term in text_lower for term in BULLISH_SUPPLY_TERMS) and raw_net_score < 0:
        raw_net_score = abs(raw_net_score) * 0.85
    elif any(term in text_lower for term in BEARISH_SUPPLY_TERMS) and raw_net_score > 0:
        raw_net_score = -abs(raw_net_score) * 0.85

    if confidence < 0.70:
        status = "LOW CONFIDENCE"
    elif raw_net_score >= 0.40:
        status = "BULLISH ALERT"
    elif raw_net_score <= -0.40:
        status = "BEARISH ALERT"
    else:
        status = "NEUTRAL"

    return {
        "net_score": round(raw_net_score, 2),
        "confidence": round(confidence * 100),
        "status": status,
        "tickers": tag_instruments(headline)
    }
