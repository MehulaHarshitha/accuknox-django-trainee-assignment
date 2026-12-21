import threading

from django.core.management.base import BaseCommand
from django.db import transaction

from assignment import signals
from assignment.models import CommitNotification, Order, OrderLog


class Command(BaseCommand):
    help = "Demonstrates the three Django signal questions."

    def handle(self, *args, **options):
        self.question_1()
        self.question_2()
        self.question_3()

    def question_1(self):
        print("\n=== QUESTION 1: Are Django signals synchronous? ===")
        signals.execution_log.clear()
        signals.log_step("[caller] before send()")
        signals.demo_signal.send(sender=self.__class__, delay=1)
        signals.log_step("[caller] after send()")
        print("\nOrder above: receiver started AND finished before the caller continued.")
        print("ANSWER: Yes, signals are synchronous by default.")

    def question_2(self):
        print("\n=== QUESTION 2: Same thread as the caller? ===")
        signals.receiver_thread_ids.clear()
        caller_id = threading.get_ident()
        print(f"[caller] running in thread id: {caller_id}")
        signals.thread_signal.send(sender=self.__class__)
        receiver_id = signals.receiver_thread_ids[0]
        print(f"Thread ids match: {caller_id == receiver_id}")
        print("ANSWER: Yes, receivers run in the caller's thread.")

    def question_3(self):
        print("\n=== QUESTION 3: Same database transaction? ===")
        self._clean()

        print("\n--- Rollback case ---")
        try:
            with transaction.atomic():
                Order.objects.create(name="rollback-order")
                print(
                    "Inside the transaction: "
                    f"Orders={Order.objects.count()}, "
                    f"OrderLogs={OrderLog.objects.count()}"
                )
                raise RuntimeError("Simulated failure -> rollback")
        except RuntimeError:
            pass
        self._show("After rollback")

        print("\n--- Commit case ---")
        with transaction.atomic():
            Order.objects.create(name="commit-order")
            print(
                "Inside the transaction: "
                f"Orders={Order.objects.count()}, "
                f"OrderLogs={OrderLog.objects.count()}, "
                f"CommitNotifications={CommitNotification.objects.count()} "
                "(on_commit has not run yet)"
            )
        self._show("After commit")

        print(
            "\nANSWER: Yes. An ordinary receiver runs inside the caller's "
            "transaction, so it is rolled back or committed with it. "
            "transaction.on_commit() callbacks only run after a successful commit."
        )
        self._clean()

    def _show(self, title):
        print(
            f"{title}: Orders={Order.objects.count()}, "
            f"OrderLogs={OrderLog.objects.count()}, "
            f"CommitNotifications={CommitNotification.objects.count()}"
        )

    def _clean(self):
        CommitNotification.objects.all().delete()
        Order.objects.all().delete()
