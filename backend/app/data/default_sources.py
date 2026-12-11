"""Canonical default ingestion sources used only by the sync service to populate the database."""

# Map display name -> list of RSS feed URLs
DEFAULT_RSS_FEEDS: dict[str, list[str]] = {
    "OpenAI Blog": [
        "https://openai.com/news/rss.xml",
    ],
    "Anthropic Blog": [
        "https://raw.githubusercontent.com/Olshansk/rss-feeds/main/feeds/feed_anthropic_news.xml",
        "https://raw.githubusercontent.com/Olshansk/rss-feeds/main/feeds/feed_anthropic_research.xml",
        "https://raw.githubusercontent.com/Olshansk/rss-feeds/main/feeds/feed_anthropic_engineering.xml",
    ],
    "Google AI Blog": [
        "https://blog.google/technology/ai/rss/",
    ],
    "DeepMind Blog": [
        "https://deepmind.google/blog/rss.xml",
    ],
    "Hugging Face Blog": [
        "https://huggingface.co/blog/feed.xml",
    ],
    "MIT News - AI": [
        "https://news.mit.edu/topic/mitartificial-intelligence2-rss.xml",
    ],
    # AI / agent / tech news
    "TechCrunch AI": [
        "https://techcrunch.com/category/artificial-intelligence/feed/",
    ],
    "The Verge AI": [
        "https://www.theverge.com/rss/ai-artificial-intelligence/index.xml",
    ],
    "VentureBeat AI": [
        "https://venturebeat.com/category/ai/feed/",
    ],
    "MIT Technology Review AI": [
        "https://www.technologyreview.com/topic/artificial-intelligence/feed/",
    ],
    "Ars Technica AI": [
        "https://arstechnica.com/ai/feed/",
    ],
    "Wired AI": [
        "https://www.wired.com/feed/tag/ai/latest/rss",
    ],
    # AI agents / engineering / builders
    "Simon Willison": [
        "https://simonwillison.net/atom/everything/",
    ],
    "LangChain Blog": [
        "https://blog.langchain.dev/rss/",
    ],
    "LlamaIndex Blog": [
        "https://www.llamaindex.ai/blog/feed",
    ],
    "Microsoft Research Blog": [
        "https://www.microsoft.com/en-us/research/feed/",
    ],
    "NVIDIA AI Blog": [
        "https://blogs.nvidia.com/feed/",
    ],
    # Research
    "arXiv CS.AI": [
        "https://rss.arxiv.org/rss/cs.AI",
    ],
    "arXiv CS.CL": [
        "https://rss.arxiv.org/rss/cs.CL",
    ],
    "arXiv CS.LG": [
        "https://rss.arxiv.org/rss/cs.LG",
    ],
    # Community signal (Reddit RSS feeds, ingested as regular RSS)
    "Reddit r/LocalLLaMA": [
        "https://www.reddit.com/r/LocalLLaMA/.rss",
    ],
    "Reddit r/MachineLearning": [
        "https://www.reddit.com/r/MachineLearning/.rss",
    ],
    "Reddit r/artificial": [
        "https://www.reddit.com/r/artificial/.rss",
    ],
    "Reddit r/AI_Agents": [
        "https://www.reddit.com/r/AI_Agents/.rss",
    ],
}

# YouTube channel IDs (channel_id, display_name)
DEFAULT_YOUTUBE_CHANNELS: list[tuple[str, str]] = [
    ("UCn8ujwUInbJkBhffxqAPBVQ", "Two Minute Papers"),
    ("UCSWj8mqQCcrcBlXPi4ThRDQ", "Yannic Kilcher"),
    ("UCiOq7YZ5_4VIqZ0RxBzC-_Q", "Lex Fridman"),
    ("UCbfYPyITQ-7l4upoX8nvctg", "Two Minute Papers Alt"),
    ("UC4JX40jDee_tINbkjycV4Sg", "Tech With Tim"),
    # AI / agents / tech demos and news
    ("UCsBjURrPoezykLs9EqgamOA", "Fireship"),
    ("UChpleBmo18P08aKCIgti38g", "Matt Wolfe"),
    ("UCawZsQWqfGSbCI5yjkdVkTA", "Matthew Berman"),
    ("UCNJ1Ymd5yFuUPtn21xtRbbw", "AI Explained"),
    ("UCfzlCWGWYyIQ0aLC5w48gBQ", "sentdex"),
    ("UC_x5XG1OV2P6uZZ5FSM9Ttw", "Google for Developers"),
    ("UCP7jMXSY2xbc3KCAE0MHQ-A", "Google DeepMind"),
    ("UCHuiy8bXnmK5nisYHUd1J5g", "NVIDIA"),
    ("UCbY9xX3_jW5c2fjlZVBI4cg", "TheAIGRID"),
    ("UC55ODQSvARtgSyc8ThfiepQ", "Sam Witteveen"),
    ("UCrXSVX9a1mj8l0CMLwKgMVw", "AI Jason"),
    ("UCcefcZRL2oaA_uBNeo5UOWg", "Y Combinator"),
]

# Medium publication/tag RSS feeds
# Medium provides RSS feeds at https://medium.com/feed/@{username} or https://medium.com/feed/{publication-name}
DEFAULT_MEDIUM_SOURCES: list[tuple[str, str]] = [
    ("https://medium.com/feed/@towardsdatascience", "Towards Data Science"),
    ("https://medium.com/feed/@dev_shivam_thakur", "Dev Shivam Thakur"),
]

# GitHub trending "sources" (identifier, display_name).
# The identifier is a logical key (not a URL); the trending query itself is
# controlled by GITHUB_AI_TOPICS / AGGREGATION_GITHUB_LOOKBACK_DAYS settings.
DEFAULT_GITHUB_SOURCES: list[tuple[str, str]] = [
    ("trending/ai", "GitHub Trending AI Repos"),
]
