"""
Signal definitions and receivers for the assignment.
Registered from AppConfig.ready() (see apps.py).
Each receiver has a dispatch_uid so it is never registered twice.
"""

import threading
import time

from django.db import transaction
from django.db.models.signals import post_save
from django.dispatch import Signal, receiver

from .models import CommitNotification, Order, OrderLog

# Question 1 and 2: custom signals
demo_signal = Signal()
thread_signal = Signal()

# Every step is appended here so tests and the demo command can see the order.
execution_log = []

# The receiver stores the thread id it ran in here.
receiver_thread_ids = []


def log_step(message):
    """Print a message and also remember it in execution_log."""
    print(message)
    execution_log.append(message)


@receiver(demo_signal, dispatch_uid="assignment.demo_signal_receiver")
def slow_receiver(sender, **kwargs):
    """Receiver that 'works' for a while, to prove the caller waits for it."""
    delay = kwargs.get("delay", 0)
    log_step("  [receiver] started")
    time.sleep(delay)
    log_step("  [receiver] finished")


@receiver(thread_signal, dispatch_uid="assignment.thread_signal_receiver")
def thread_receiver(sender, **kwargs):
    """Receiver that records which thread it runs in."""
    thread_id = threading.get_ident()
    receiver_thread_ids.append(thread_id)
    print(f"  [receiver] running in thread id: {thread_id}")


# Question 3: database transaction behaviour
@receiver(post_save, sender=Order, dispatch_uid="assignment.order_post_save")
def order_post_save(sender, instance, created, **kwargs):
    if not created:
        return

    # (a) ORDINARY receiver work: runs immediately, inside the caller's
    #     transaction, on the same database connection.
    OrderLog.objects.create(
        order=instance,
        message=f"Order '{instance.name}' was saved (ordinary receiver)",
    )

    # (b) on_commit work: runs ONLY after the outermost transaction commits.
    #     If the transaction rolls back, it never runs.
    order_id = instance.pk
    name = instance.name

    def after_commit():
        CommitNotification.objects.create(
            order_id=order_id,
            message=f"Order '{name}' was committed (on_commit callback)",
        )

    transaction.on_commit(after_commit)
