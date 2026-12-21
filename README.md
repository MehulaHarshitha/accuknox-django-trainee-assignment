# AccuKnox Django Trainee Assignment

A small Django project that answers two assignment topics with working code and automated tests:

1. **Django signals**: three questions (synchronous? same thread? same database transaction?)
2. **A custom Python class**: an iterable `Rectangle`

Stack: Python 3.10+, Django 5.2 LTS, SQLite.

---

## Part 1: Django signal answers

### Q1. Are Django signals synchronous or asynchronous by default?
**Synchronous.** `signal.send()` calls every receiver one after another and returns only when they have all finished. The caller waits.

**Proof:** `assignment/signals.py` has a receiver that prints `started`, sleeps, then prints `finished`. The output order is always:

    [caller] before send()
      [receiver] started
      [receiver] finished
    [caller] after send()

Tests: `Question1SynchronousTests` checks this exact order and that `send()` took at least as long as the receiver's delay.

### Q2. Do signals run in the same thread as the caller?
**Yes.** The receiver is a normal function call made inside `send()`, so it runs in whichever thread called `send()`.

**Proof:** `threading.get_ident()` is printed for the caller and the receiver, and the two ids match. Tests: `Question2ThreadTests` also shows that if a worker thread calls `send()`, the receiver runs in that worker thread.

### Q3. Do signals run in the same database transaction as the caller?
**Yes, by default.** Django does not open a separate transaction for receivers. A `post_save` receiver uses the same database connection, so if the caller is inside `transaction.atomic()`, the receiver's writes are part of that same transaction. A rollback undoes both. A commit keeps both.

**Careful note:** signals do not create transactions. Receivers share whatever transaction is active. If the caller has no `atomic()` block, Django's autocommit mode commits each query immediately, so the Order insert and the receiver's insert are committed separately.

**`transaction.on_commit()` vs an ordinary receiver**

| | Ordinary receiver | `transaction.on_commit()` callback |
|---|---|---|
| When it runs | Immediately, during `save()` | Only after the outermost transaction commits |
| On rollback | Its database changes are rolled back | It never runs |
| Good for | Work that must succeed or fail together with the caller | Side effects that must only happen once data is really saved |

**Proof:** creating an `Order` triggers a receiver that creates an `OrderLog` (ordinary) and registers an `on_commit` callback that creates a `CommitNotification`.

- Rollback: Orders=0, OrderLogs=0, CommitNotifications=0
- Commit: Orders=1, OrderLogs=1, CommitNotifications=1

The tests use `TransactionTestCase` because Django's normal `TestCase` wraps each test in a transaction that is never really committed, so `on_commit` callbacks would not run.

---

## Part 2: Rectangle

`assignment/rectangle.py` defines `Rectangle(length: int, width: int)`. Its `__iter__` method is a generator that yields `{'length': length}` and then `{'width': width}`.

    for item in Rectangle(10, 5):
        print(item)
    # {'length': 10}
    # {'width': 5}

---

## Folder structure

    accuknox-django-trainee-assignment/
        manage.py
        requirements.txt
        README.md
        .gitignore
        assignment_project/
            __init__.py  settings.py  urls.py  asgi.py  wsgi.py
        assignment/
            __init__.py  apps.py  models.py  signals.py  rectangle.py  tests.py
            migrations/
                __init__.py  0001_initial.py
            management/
                __init__.py
                commands/
                    __init__.py  demo_signals.py  demo_rectangle.py

## How to run (Windows PowerShell)

    python -m venv venv
    .\venv\Scripts\Activate.ps1
    pip install -r requirements.txt
    python manage.py migrate
    python manage.py test
    python manage.py demo_signals
    python manage.py demo_rectangle
    python manage.py runserver

If PowerShell blocks activation, run once:
`Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned`

Then open http://127.0.0.1:8000/admin/ and stop the server with Ctrl+C.
