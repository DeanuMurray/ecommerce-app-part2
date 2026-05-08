"""Django signals — post tweets when stores and products are created."""
from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import Store, Product
from .twitter import tweet_new_store, tweet_new_product


@receiver(post_save, sender=Store)
def on_store_created(sender, instance, created, **kwargs):
    if created:
        tweet_new_store(instance)


@receiver(post_save, sender=Product)
def on_product_created(sender, instance, created, **kwargs):
    if created:
        tweet_new_product(instance)
