from tests.support import ShelfTestCase


class AddCommandTest(ShelfTestCase):
    def test_add_prints_the_new_book(self):
        result = self.shelf("add", "Dune", "Frank Herbert")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "Added #1 [to-read] Dune by Frank Herbert\n")

    def test_add_writes_to_shelf_path_and_not_to_home(self):
        self.shelf("add", "Dune", "Frank Herbert")

        self.assertTrue(self.shelf_path.exists())
        self.assertFalse((self.home / ".shelf.json").exists())


class ListCommandTest(ShelfTestCase):
    def test_an_empty_shelf_explains_how_to_add_a_book(self):
        result = self.shelf("list")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Your shelf is empty", result.stdout)

    def test_list_shows_every_book_in_id_order(self):
        self.shelf("add", "Dune", "Frank Herbert")
        self.shelf("add", "Kindred", "Octavia E. Butler", "--status", "reading")

        result = self.shelf("list")

        self.assertEqual(result.stdout.splitlines(), [
            "#1 [to-read] Dune by Frank Herbert",
            "#2 [reading] Kindred by Octavia E. Butler",
        ])


class ListStatusFilterTest(ShelfTestCase):
    def add_mixed_books(self):
        self.shelf("add", "Dune", "Frank Herbert")
        self.shelf("add", "Kindred", "Octavia E. Butler", "--status", "reading")
        self.shelf("add", "Beloved", "Toni Morrison")
        self.shelf("add", "Solaris", "Stanislaw Lem", "--status", "done")

    def test_status_filter_keeps_format_and_id_order(self):
        self.add_mixed_books()

        result = self.shelf("list", "--status", "to-read")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines(), [
            "#1 [to-read] Dune by Frank Herbert",
            "#3 [to-read] Beloved by Toni Morrison",
        ])

    def test_every_valid_status_is_accepted(self):
        self.add_mixed_books()
        expected = {
            "to-read": ["#1 [to-read] Dune by Frank Herbert",
                        "#3 [to-read] Beloved by Toni Morrison"],
            "reading": ["#2 [reading] Kindred by Octavia E. Butler"],
            "done": ["#4 [done] Solaris by Stanislaw Lem"],
        }
        for status, lines in expected.items():
            with self.subTest(status=status):
                result = self.shelf("list", "--status", status)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout.splitlines(), lines)

    def test_no_match_names_the_requested_status(self):
        self.shelf("add", "Dune", "Frank Herbert")

        result = self.shelf("list", "--status", "reading")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "No books with status reading.\n")

    def test_filter_on_an_empty_shelf_reports_no_match(self):
        result = self.shelf("list", "--status", "done")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "No books with status done.\n")

    def test_an_invalid_status_is_a_usage_error_listing_valid_values(self):
        self.shelf("add", "Dune", "Frank Herbert")

        result = self.shelf("list", "--status", "finished")

        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        for status in ("to-read", "reading", "done"):
            self.assertIn(status, result.stderr)


class StartAndFinishCommandTest(ShelfTestCase):
    def test_start_then_finish_a_book(self):
        self.shelf("add", "Dune", "Frank Herbert")

        started = self.shelf("start", "1")
        finished = self.shelf("finish", "1")

        self.assertEqual(started.stdout, "Started #1 [reading] Dune by Frank Herbert\n")
        self.assertEqual(finished.stdout, "Finished #1 [done] Dune by Frank Herbert\n")

    def test_an_unknown_id_is_an_error(self):
        result = self.shelf("finish", "42")

        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stderr, "shelf: error: no book with id 42\n")


class ImportCommandTest(ShelfTestCase):
    def write_csv(self, text):
        path = self.home / "books.csv"
        path.write_text(text, encoding="utf-8")
        return str(path)

    def test_import_adds_every_row_in_order(self):
        path = self.write_csv(
            'title,author\nPiranesi,Susanna Clarke\n"I, Robot",Isaac Asimov\n'
        )

        result = self.shelf("import", path)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines(), [
            "Added #1 [to-read] Piranesi by Susanna Clarke",
            "Added #2 [to-read] I, Robot by Isaac Asimov",
            "Imported 2 books, skipped 0 duplicates.",
        ])

    def test_a_book_already_on_the_shelf_is_skipped(self):
        self.shelf("add", "Piranesi", "Susanna Clarke")
        path = self.write_csv("title,author\nPiranesi,Susanna Clarke\n")

        result = self.shelf("import", path)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines(), [
            "Skipped (already on shelf): Piranesi by Susanna Clarke",
            "Imported 0 books, skipped 1 duplicates.",
        ])
        self.assertEqual(self.shelf("list").stdout.splitlines(), [
            "#1 [to-read] Piranesi by Susanna Clarke",
        ])

    def test_a_repeat_within_the_file_is_skipped(self):
        path = self.write_csv(
            "title,author\nPiranesi,Susanna Clarke\nPiranesi,Susanna Clarke\n"
        )

        result = self.shelf("import", path)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines(), [
            "Added #1 [to-read] Piranesi by Susanna Clarke",
            "Skipped (already on shelf): Piranesi by Susanna Clarke",
            "Imported 1 books, skipped 1 duplicates.",
        ])

    def test_importing_twice_adds_nothing_the_second_time(self):
        path = self.write_csv(
            'title,author\nPiranesi,Susanna Clarke\n"I, Robot",Isaac Asimov\n'
        )
        self.shelf("import", path)
        before = self.shelf("list").stdout

        result = self.shelf("import", path)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines()[-1],
                         "Imported 0 books, skipped 2 duplicates.")
        self.assertEqual(self.shelf("list").stdout, before)

    def test_import_continues_ids_after_existing_books(self):
        self.shelf("add", "Dune", "Frank Herbert")
        path = self.write_csv("title,author\nPiranesi,Susanna Clarke\n")

        self.shelf("import", path)

        self.assertEqual(self.shelf("list").stdout.splitlines(), [
            "#1 [to-read] Dune by Frank Herbert",
            "#2 [to-read] Piranesi by Susanna Clarke",
        ])

    def test_a_wrong_header_is_an_error_and_writes_nothing(self):
        path = self.write_csv("name,writer\nPiranesi,Susanna Clarke\n")

        result = self.shelf("import", path)

        self.assertEqual(result.returncode, 1)
        self.assertIn("expected a header with title,author", result.stderr)
        self.assertFalse(self.shelf_path.exists())

    def test_a_blank_field_is_an_error_and_writes_nothing(self):
        path = self.write_csv("title,author\nPiranesi,Susanna Clarke\nDune,\n")

        result = self.shelf("import", path)

        self.assertEqual(result.returncode, 1)
        self.assertIn("line 3", result.stderr)
        self.assertFalse(self.shelf_path.exists())

    def test_a_missing_file_is_an_error(self):
        result = self.shelf("import", str(self.home / "missing.csv"))

        self.assertEqual(result.returncode, 1)
        self.assertTrue(result.stderr.startswith("shelf: error: cannot read"))
        self.assertFalse(self.shelf_path.exists())


class UsageTest(ShelfTestCase):
    def test_a_missing_command_is_a_usage_error(self):
        result = self.shelf()

        self.assertEqual(result.returncode, 2)
        self.assertIn("usage: shelf", result.stderr)
