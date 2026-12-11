from app.providers.yahoo_finance import YahooFinanceProvider, _is_relevant, _name_key

META_NAME = "Meta Platforms, Inc."


# ---- helper functions ----

def test_name_key_uses_first_meaningful_word():
    assert _name_key("Meta Platforms, Inc.") == "meta"
    assert _name_key("Apple Inc.") == "apple"
    assert _name_key("Microsoft Corporation") == "microsoft"


def test_name_key_handles_missing_name():
    assert _name_key(None) is None
    assert _name_key("") is None


def test_headline_naming_the_company_is_relevant():
    text = "Meta shares rise after new AI glasses launch"
    assert _is_relevant(text, "META", _name_key(META_NAME))


def test_headline_naming_the_ticker_is_relevant():
    assert _is_relevant("Why META stock is moving today", "META", None)


def test_unrelated_headlines_are_rejected():
    key = _name_key(META_NAME)
    unrelated = [
        "Prediction: AMD Stock May Have More Upside Than Wall Street Expects",
        "Cathie Wood makes a $7.8 million bet on SpaceX despite Tesla merger collapse",
        "S&P 500, Nasdaq edge higher as hyperscalers lead recovery ahead of Fed meeting",
    ]
    for headline in unrelated:
        assert not _is_relevant(headline, "META", key), headline


def test_one_and_two_letter_tickers_do_not_match_ordinary_words():
    assert not _is_relevant("A new day for markets", "A", None)


# ---- get_news with fake Yahoo data ----

FLAT_ITEMS = [
    {
        "title": "Meta shares rise after new AI glasses launch",
        "publisher": "Reuters",
        "link": "https://example.com/1",
        "providerPublishTime": 1765000000,
    },
    {
        "title": "Prediction: AMD Stock May Have More Upside",
        "publisher": "Example",
        "link": "https://example.com/2",
        "providerPublishTime": 1765000100,
    },
]


def provider_with_news(monkeypatch, items, from_search):
    provider = YahooFinanceProvider()
    monkeypatch.setattr(provider, "_fetch_news", lambda symbol: (items, from_search))
    return provider


def test_search_fallback_news_is_filtered_by_relevance(monkeypatch):
    provider = provider_with_news(monkeypatch, FLAT_ITEMS, from_search=True)

    results = provider.get_news("META", META_NAME)

    assert len(results) == 1
    assert results[0]["title"].startswith("Meta shares rise")
    assert results[0]["publisher"] == "Reuters"
    assert results[0]["link"] == "https://example.com/1"
    assert results[0]["published"]  # built from the timestamp


def test_ticker_tagged_news_is_not_filtered(monkeypatch):
    provider = provider_with_news(monkeypatch, FLAT_ITEMS, from_search=False)

    assert len(provider.get_news("META", META_NAME)) == 2


def test_newer_nested_news_format_is_parsed(monkeypatch):
    items = [
        {
            "content": {
                "title": "Meta announces earnings date",
                "summary": "A short summary.",
                "pubDate": "2026-12-08T10:00:00Z",
                "provider": {"displayName": "Reuters"},
                "canonicalUrl": {"url": "https://example.com/3"},
            }
        }
    ]
    provider = provider_with_news(monkeypatch, items, from_search=False)

    result = provider.get_news("META", META_NAME)[0]

    assert result["title"] == "Meta announces earnings date"
    assert result["publisher"] == "Reuters"
    assert result["link"] == "https://example.com/3"
    assert result["summary"] == "A short summary."
    assert result["published"] == "2026-12-08T10:00:00Z"


def test_articles_without_a_title_are_skipped(monkeypatch):
    items = [{"publisher": "Reuters"}, {"title": "Meta news", "link": "https://example.com/4"}]
    provider = provider_with_news(monkeypatch, items, from_search=False)

    assert len(provider.get_news("META", META_NAME)) == 1


def test_at_most_five_articles_are_returned(monkeypatch):
    items = [{"title": f"Story {i}", "link": f"https://example.com/{i}"} for i in range(8)]
    provider = provider_with_news(monkeypatch, items, from_search=False)

    assert len(provider.get_news("META", META_NAME)) == 5
