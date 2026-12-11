from app.services.sentiment_service import SentimentService

sentiment = SentimentService()


def test_positive_headline():
    assert sentiment.analyze("Profit surges to a record high") == "positive"


def test_negative_headline():
    assert sentiment.analyze("Stock plunges after lawsuit and layoffs") == "negative"


def test_neutral_headline():
    assert sentiment.analyze("Company announces quarterly earnings date") == "neutral"


def test_matches_whole_words_only():
    # "rise" is inside "enterprise" and "surprise" but must not count
    assert sentiment.analyze("Enterprise surprise") == "neutral"


def test_more_negative_than_positive_words_is_negative():
    assert sentiment.analyze("Gains erased as stock falls, drops and slides") == "negative"


def test_equal_counts_are_neutral():
    assert sentiment.analyze("Profit but loss") == "neutral"


def test_is_case_insensitive():
    assert sentiment.analyze("PROFIT SURGES") == "positive"


def test_handles_none_and_empty_text():
    assert sentiment.analyze(None) == "neutral"
    assert sentiment.analyze("") == "neutral"
