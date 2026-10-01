class SentimentService:

    positive_words = [
        "growth",
        "gain",
        "rise",
        "launch",
        "profit",
        "record",
        "success"
    ]

    negative_words = [
        "layoff",
        "loss",
        "decline",
        "drop",
        "fall",
        "risk"
    ]

    def analyze(self, text: str):

        text = text.lower()

        for word in self.positive_words:
            if word in text:
                return "positive"

        for word in self.negative_words:
            if word in text:
                return "negative"

        return "neutral"