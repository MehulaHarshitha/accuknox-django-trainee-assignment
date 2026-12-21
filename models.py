from django.db import models


class Order(models.Model):
    """The record created by the 'caller' in the transaction demo."""

    name = models.CharField(max_length=100)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class OrderLog(models.Model):
    """Created by an ORDINARY signal receiver (post_save of Order)."""

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="logs")
    message = models.CharField(max_length=200)

    def __str__(self):
        return self.message


class CommitNotification(models.Model):
    """Created by a transaction.on_commit() callback, after a successful commit."""

    order_id = models.IntegerField()
    message = models.CharField(max_length=200)

    def __str__(self):
        return self.message
