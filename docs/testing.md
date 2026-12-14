# Testing with django-fetch-guard

Install test dependencies:

```console
python -m pip install "django-fetch-guard[test]"
```

The installed package registers a `fetch_guard` pytest fixture automatically:

```python
import pytest
from fetch_guard import FieldFetchBlocked


@pytest.mark.django_db
def test_serializer_declares_author(fetch_guard):
    queryset = fetch_guard.strict(Book.objects.all())
    book = queryset.first()

    with pytest.raises(FieldFetchBlocked):
        serialize_book(book)
```

Test the corrected query plan:

```python
@pytest.mark.django_db
def test_serializer_has_no_lazy_fetch(fetch_guard, django_assert_num_queries):
    book = fetch_guard.strict(
        Book.objects.select_related("author")
    ).first()

    with django_assert_num_queries(0):
        assert serialize_book(book)["author"] == book.author.name
```

The fixture methods are:

- `fetch_guard.strict(queryset)`
- `fetch_guard.peers(queryset)`
- `fetch_guard.normal(queryset)`
- `fetch_guard(queryset, mode)`

The fixture transforms only the supplied queryset. It does not monkey-patch
Django globally, so tests can run concurrently without sharing policy state.

## Async ORM usage

Fetch policies stay attached when a queryset is consumed through Django's
asynchronous ORM APIs:

```python
book = await (
    Book.objects.select_related("author")
    .strict()
    .aget(pk=book_id)
)
assert book.author.name

books = [
    book
    async for book in Book.objects.fetch_peers("author").order_by("pk")
]
```

`strict()` still blocks an unloaded relation on an object returned by
`aget()`. `fetch_peers()` batches the relation during async iteration just as
it does during synchronous iteration.

## Package test commands

```console
python -m pytest
```

The suite tests manager, queryset, DRF, system-check, and fixture behavior. Its
integration tests cover both Django's test client and `LiveServerTestCase`.
The latter starts an actual HTTP server on an ephemeral TCP port, sends network
requests, and verifies measured query counts:

| Endpoint | Expected queries for two books |
| --- | ---: |
| `/books/normal/` | 3 |
| `/books/peers/` | 2 |
| `/books/strict/` | 1 |
| `/books/strict-broken/` | blocked |

## PostgreSQL integration

The CI matrix defaults to SQLite. The separate PostgreSQL job runs the same
suite, including strict mode, peer batching and Django REST Framework, against
a disposable PostgreSQL 16 database with Django 5.2.

To reproduce it locally with Docker:

```console
docker run --rm --detach --name fetch-guard-postgres -p 127.0.0.1:5432:5432 -e POSTGRES_DB=fetch_guard -e POSTGRES_USER=fetch_guard -e POSTGRES_PASSWORD=fetch_guard postgres:16
docker exec fetch-guard-postgres pg_isready -U fetch_guard -d fetch_guard
python -m pip install -e ".[test]" "Django>=5.2,<5.3" "psycopg[binary]>=3.1.12,<4"
python -m pytest --ds=tests.settings_postgresql
docker stop fetch-guard-postgres
```

Wait for `pg_isready` to report that the server accepts connections before
running the suite. Use a disposable database; Django creates and drops a
test database, so the test role needs `CREATEDB`. For an existing disposable
test server or a different port, override the `FETCH_GUARD_TEST_PG_DATABASE`,
`FETCH_GUARD_TEST_PG_USER`, `FETCH_GUARD_TEST_PG_PASSWORD`,
`FETCH_GUARD_TEST_PG_HOST`, and `FETCH_GUARD_TEST_PG_PORT` environment variables.
