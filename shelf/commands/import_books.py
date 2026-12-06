"""shelf import FILE

FILE is a CSV file with a ``title,author`` header and one book per row.
"""

from __future__ import annotations

import argparse
import csv

from shelf.models import Book
from shelf.store import ShelfError, Store

COLUMNS = ("title", "author")


def register(subparsers) -> None:
    parser = subparsers.add_parser("import", help="add books from a CSV file (title,author)")
    parser.add_argument("file", help="a CSV file with a title,author header")
    parser.set_defaults(handler=run)


def run(args: argparse.Namespace, store: Store) -> int:
    rows = read_rows(args.file)
    books = store.load()
    next_id = max((book.id for book in books), default=0) + 1
    added = []
    for title, author in rows:
        book = Book(id=next_id, title=title, author=author)
        books.append(book)
        added.append(book)
        next_id += 1
    # Save once, after every row has been read, so a bad file changes nothing.
    store.save(books)
    for book in added:
        print(f"Added {book}")
    print(f"Imported {len(added)} books.")
    return 0


def read_rows(path: str) -> list[tuple[str, str]]:
    """Return (title, author) pairs, or raise ShelfError for a bad file."""
    try:
        # utf-8-sig drops the byte order mark that Excel writes.
        with open(path, encoding="utf-8-sig", newline="") as file:
            reader = csv.DictReader(file)
            if reader.fieldnames is None or not set(COLUMNS) <= set(reader.fieldnames):
                raise ShelfError(f"{path}: expected a header with title,author")
            rows = []
            for row in reader:
                title = (row["title"] or "").strip()
                author = (row["author"] or "").strip()
                if not title or not author:
                    raise ShelfError(
                        f"{path}: line {reader.line_num}: title and author are required"
                    )
                rows.append((title, author))
            return rows
    except OSError as error:
        raise ShelfError(f"cannot read {path}: {error.strerror}") from error
