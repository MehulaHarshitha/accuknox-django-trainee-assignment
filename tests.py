import threading
import time

from django.db import transaction
from django.test import SimpleTestCase, TransactionTestCase

from . import signals
from .models import CommitNotification, Order, OrderLog
from .rectangle import Rectangle


class Question1SynchronousTests(SimpleTestCase):
    """Q1: Django signals are synchronous by default."""

    def setUp(self):
        signals.execution_log.clear()

    def test_receiver_starts_and_finishes_before_caller_continues(self):
        signals.execution_log.append("[caller] before send()")
        signals.demo_signal.send(sender=self.__class__, delay=0.2)
        signals.execution_log.append("[caller] after send()")

        self.assertEqual(
            signals.execution_log,
            [
                "[caller] before send()",
                "  [receiver] started",
                "  [receiver] finished",
                "[caller] after send()",
            ],
        )

    def test_send_blocks_until_receiver_is_done(self):
        start = time.perf_counter()
        signals.demo_signal.send(sender=self.__class__, delay=0.3)
        elapsed = time.perf_counter() - start
        self.assertGreaterEqual(elapsed, 0.3)


class Question2ThreadTests(SimpleTestCase):
    """Q2: Receivers run in the same thread as the caller."""

    def setUp(self):
        signals.receiver_thread_ids.clear()

    def test_receiver_runs_in_caller_thread(self):
        caller_id = threading.get_ident()
        signals.thread_signal.send(sender=self.__class__)
        self.assertEqual(signals.receiver_thread_ids, [caller_id])

    def test_receiver_follows_whichever_thread_sends(self):
        """If another thread calls send(), the receiver runs in THAT thread."""
        worker_ids = []

        def worker():
            worker_ids.append(threading.get_ident())
            signals.thread_signal.send(sender=self.__class__)

        thread = threading.Thread(target=worker)
        thread.start()
        thread.join()

        self.assertEqual(signals.receiver_thread_ids, worker_ids)
        self.assertNotEqual(worker_ids[0], threading.get_ident())


class Question3TransactionTests(TransactionTestCase):
    """
    Q3: Receivers share the caller's transaction.
    TransactionTestCase is used because the normal TestCase never really
    commits, which would hide commit/rollback behaviour and on_commit.
    """

    def test_rollback_undoes_caller_and_receiver_changes(self):
        try:
            with transaction.atomic():
                Order.objects.create(name="will-rollback")
                self.assertEqual(Order.objects.count(), 1)
                self.assertEqual(OrderLog.objects.count(), 1)
                raise RuntimeError("force rollback")
        except RuntimeError:
            pass

        self.assertEqual(Order.objects.count(), 0)
        self.assertEqual(OrderLog.objects.count(), 0)
        self.assertEqual(CommitNotification.objects.count(), 0)

    def test_commit_keeps_caller_and_receiver_changes(self):
        with transaction.atomic():
            Order.objects.create(name="will-commit")
            self.assertEqual(CommitNotification.objects.count(), 0)

        self.assertEqual(Order.objects.count(), 1)
        self.assertEqual(OrderLog.objects.count(), 1)
        self.assertEqual(CommitNotification.objects.count(), 1)

    def test_on_commit_callback_does_not_run_on_rollback(self):
        try:
            with transaction.atomic():
                Order.objects.create(name="rollback-no-callback")
                raise RuntimeError("force rollback")
        except RuntimeError:
            pass
        self.assertEqual(CommitNotification.objects.count(), 0)


class RectangleTests(SimpleTestCase):
    def test_iteration_yields_length_then_width(self):
        items = list(Rectangle(10, 5))
        self.assertEqual(items, [{"length": 10}, {"width": 5}])

    def test_for_loop_order(self):
        output = []
        for item in Rectangle(10, 5):
            output.append(item)
        self.assertEqual(output[0], {"length": 10})
        self.assertEqual(output[1], {"width": 5})

    def test_can_iterate_more_than_once(self):
        rectangle = Rectangle(3, 4)
        self.assertEqual(list(rectangle), list(rectangle))


class ReceiverRegistrationTests(SimpleTestCase):
    """Receivers are registered exactly once (no duplicates)."""

    def test_each_custom_signal_has_exactly_one_receiver(self):
        self.assertEqual(len(signals.demo_signal.receivers), 1)
        self.assertEqual(len(signals.thread_signal.receivers), 1)

    def test_post_save_order_receiver_registered_once(self):
        from django.db.models.signals import post_save

        matching = [
            r for r in post_save.receivers
            if r[0][0] == "assignment.order_post_save"
        ]
        self.assertEqual(len(matching), 1)
