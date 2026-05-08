"""
Twitter / X API integration.

Posts a tweet when a new Store or Product is created.
Requires these env vars to be set (via .env):
  TWITTER_API_KEY, TWITTER_API_SECRET,
  TWITTER_ACCESS_TOKEN, TWITTER_ACCESS_SECRET

If any credential is missing, tweeting is silently skipped so the
application continues to work without Twitter configured.
"""
import logging

from django.conf import settings

logger = logging.getLogger(__name__)


def _get_client():
    """Return a Tweepy client if all credentials are configured, else None."""
    key = getattr(settings, 'TWITTER_API_KEY', '')
    secret = getattr(settings, 'TWITTER_API_SECRET', '')
    token = getattr(settings, 'TWITTER_ACCESS_TOKEN', '')
    token_secret = getattr(settings, 'TWITTER_ACCESS_SECRET', '')
    if not all([key, secret, token, token_secret]):
        return None
    try:
        import tweepy
        client = tweepy.Client(
            consumer_key=key,
            consumer_secret=secret,
            access_token=token,
            access_token_secret=token_secret,
        )
        return client
    except Exception as exc:
        logger.warning("Could not initialise Tweepy client: %s", exc)
        return None


def tweet_new_store(store):
    """Post a tweet announcing a new store."""
    client = _get_client()
    if client is None:
        return
    text = f"New store on our platform: {store.name}"
    if store.description:
        text += f" — {store.description[:80]}"
    try:
        client.create_tweet(text=text[:280])
        logger.info("Tweeted new store: %s", store.name)
    except Exception as exc:
        logger.warning("Failed to tweet new store '%s': %s", store.name, exc)


def tweet_new_product(product):
    """Post a tweet announcing a new product."""
    client = _get_client()
    if client is None:
        return
    text = (
        f"New product at {product.store.name}: {product.name}"
    )
    if product.description:
        text += f" — {product.description[:60]}"
    try:
        client.create_tweet(text=text[:280])
        logger.info("Tweeted new product: %s", product.name)
    except Exception as exc:
        logger.warning("Failed to tweet new product '%s': %s", product.name, exc)
