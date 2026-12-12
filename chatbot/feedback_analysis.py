from functools import lru_cache

from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

from .models import Feedback


@lru_cache(maxsize=1)
def _sentiment_analyzer():
    return SentimentIntensityAnalyzer()


def analyze_feedback_comment(comment):
    if not comment.strip():
        return Feedback.Sentiment.UNSCORED, None

    score = _sentiment_analyzer().polarity_scores(comment)["compound"]
    if score >= 0.05:
        sentiment = Feedback.Sentiment.POSITIVE
    elif score <= -0.05:
        sentiment = Feedback.Sentiment.NEGATIVE
    else:
        sentiment = Feedback.Sentiment.NEUTRAL
    return sentiment, score
