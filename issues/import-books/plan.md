# Plan: `python3 -m shelf import FILE`

**Status (2026-12-06):** Tasks 1 and 2 are done. All 26 tests pass, and the manual check passes.

## Context
Shelf can only add books one at a time with `shelf add`. We want to import a reading list from a CSV with a `title,author` header, such as `shelf/books.csv`. That file repeats Earthsea and Piranesi and has a quoted title (`"I, Robot"`). **Decision:** a row whose exact title and author are already on the shelf is skipped and reported. This includes a book added earlier in the same import.

## Files
- [x] New: `shelf/shelf/commands/import_books.py`. The CLI finds it automatically through `commands/__init__.py:register_all`. It can't be called `import.py` because `import` is a Python keyword.
- [x] New tests in `shelf/tests/test_cli.py` (new class `ImportCommandTest`), using `ShelfTestCase.shelf()` from `tests/support.py`.
- [x] No changes to `store.py` or `models.py`. Reuse `Store.load()`/`Store.save()`, `Book`, and `Book.move_to` through the default status.

## Task 1: Read the CSV and import new books (done)
- [x] `register`: `subparsers.add_parser("import", help="add books from a CSV file (title,author)")`, with a positional `file` argument and `set_defaults(handler=run)`.
- [x] `run`: open with `encoding="utf-8-sig"` and `newline=""` (this handles a byte-order mark from Excel and quoted commas), then read with `csv.DictReader`.
- [x] Check the header. If `title` or `author` is missing, raise `ShelfError("FILE: expected a header with title,author")`, which becomes exit code 1. A file that doesn't exist also raises `ShelfError` with a clear message.
- [x] Strip whitespace from each field. If a row's title or author is blank, raise `ShelfError` with the line number. Nothing is written in that case.
- [x] Load the shelf once and give each new book the next id (the same rule as `Store.add`). Append each book, print `Added #N [to-read] Title by Author`, then save once at the end. If anything fails, nothing is saved.

## Task 2: Skip duplicates and report them (done)
- [x] Before the loop, build `seen = {(b.title, b.author) for b in books}`. Matching is exact and case-sensitive.
- [x] If a row is in `seen`, print `Skipped (already on shelf): Title by Author` and move on. Otherwise add the book and put it in `seen`, so a later copy in the same file is also skipped.
- [x] End with a summary line: `Imported N books, skipped M duplicates.` Exit code 0. (The current code prints `Imported N books.`, and `test_import_adds_every_row_in_order` expects that line, so the test must change too.)

## Verification
Add tests to `ImportCommandTest`, writing the CSV into `self.home`:
1. [x] Imports new books in order, keeping `"I, Robot"` whole. (`test_import_adds_every_row_in_order`)
2. [x] A row already on the shelf is skipped and reported. (`test_a_book_already_on_the_shelf_is_skipped`)
3. [x] A second copy within the same file is skipped. (`test_a_repeat_within_the_file_is_skipped`)
4. [x] Running the same import twice adds nothing the second time. (`test_importing_twice_adds_nothing_the_second_time`)
5. [x] A wrong header or missing file gives exit 1 and a `shelf: error:` message, with no shelf file written.
   - [x] Wrong header: exit 1, no shelf file written (`test_a_wrong_header_is_an_error_and_writes_nothing`).
   - [x] Blank field: exit 1, no shelf file written (`test_a_blank_field_is_an_error_and_writes_nothing`). This was not in the plan.
   - [x] Missing file: exit 1, `shelf: error:` message, no shelf file written (`test_a_missing_file_is_an_error`).

- [x] Run `python -m unittest` from `shelf/`. 26 tests, OK after Task 2.
- [x] Manual check: run `SHELF_PATH=<tmp>/s.json python -m shelf import shelf/books.csv`. It should add 5 books and skip 2 (Earthsea and Piranesi).
