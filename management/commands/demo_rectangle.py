from django.core.management.base import BaseCommand

from assignment.rectangle import Rectangle


class Command(BaseCommand):
    help = "Demonstrates the iterable Rectangle class."

    def handle(self, *args, **options):
        rectangle = Rectangle(10, 5)
        for item in rectangle:
            print(item)
