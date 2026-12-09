import re


class SentimentService:

    positive_words = {
        "growth", "grow", "grows", "gain", "gains", "gained", "rise", "rises",
        "rose", "launch", "launches", "launched", "profit", "profits",
        "profitable", "record", "success", "surge", "surges", "surged",
        "soar", "soars", "soared", "jump", "jumps", "jumped", "rally",
        "rallies", "rallied", "climb", "climbs", "climbed", "beat", "beats",
        "strong", "upgrade", "upgraded", "outperform", "bullish", "boost",
        "boosts", "boosted", "optimism", "optimistic", "win", "wins",
        "expands", "expansion", "breakthrough", "raises", "raised", "tops",
        "topped", "best", "positive", "recovery", "rebound", "rebounds",
    }

    negative_words = {
        "layoff", "layoffs", "loss", "losses", "lose", "loses", "lost",
        "decline", "declines", "declined", "drop", "drops", "dropped",
        "fall", "falls", "fell", "risk", "risks", "plunge", "plunges",
        "plunged", "slump", "slumps", "slumped", "miss", "misses", "missed",
        "weak", "weakness", "downgrade", "downgraded", "underperform",
        "bearish", "lawsuit", "sues", "sued", "probe", "investigation",
        "fraud", "recall", "fears", "fear", "warning", "warns", "warned",
        "concern", "concerns", "crash", "slide", "slides", "slid", "worst",
        "negative", "tumble", "tumbles", "tumbled", "selloff", "penalty",
        "delay", "delays", "delayed",
    }

    def analyze(self, text: str | None):
        """Return 'positive', 'negative' or 'neutral' for a headline/summary.

        Matches whole words only and compares how many positive and negative
        words appear. A simple rule-based approach that can later be swapped
        for a model (VADER, FinBERT) without changing the callers.
        """
        words = re.findall(r"[a-z']+", (text or "").lower())

        positive = sum(1 for w in words if w in self.positive_words)
        negative = sum(1 for w in words if w in self.negative_words)

        if positive > negative:
            return "positive"
        if negative > positive:
            return "negative"
        return "neutral"
