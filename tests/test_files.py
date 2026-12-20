import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), os.pardir))

from dmFiles import drop_missing, free_name  # noqa: E402
from dmGrouping import find_dupe_groups  # noqa: E402


class Book(object):
    pass


def comic(path, cvdb='', series='batman', number='1'):
    # Only the items the grouping and drop_missing read; see constants.py.
    return (series, number, '', path, 20, 1.0, path, cvdb, path, '', '', '', '', Book())


class DropMissingTest(unittest.TestCase):

    def drop(self, comics, *gone):
        return drop_missing(find_dupe_groups(comics), 8, lambda p: p not in gone, find_dupe_groups)

    def test_nothing_missing_changes_nothing(self):
        a, b = comic('a.cbz'), comic('b.cbz')
        self.assertEqual(self.drop([a, b]), ([[a, b]], []))

    def test_missing_copy_leaves_no_group(self):
        a, b = comic('a.cbz'), comic('a (1).cbz')
        self.assertEqual(self.drop([a, b], 'a (1).cbz'), ([], [(b, [a])]))

    def test_the_copies_that_exist_are_still_compared(self):
        a, b, c = comic('a.cbz'), comic('b.cbz'), comic('c.cbz')
        self.assertEqual(self.drop([a, b, c], 'b.cbz'), ([[a, c]], [(b, [a, c])]))

    def test_copies_linked_only_by_the_missing_one_are_split(self):
        # b shares a's ComicVine id and c's name; a and c have nothing in common.
        a = comic('a.cbz', cvdb='5', series='the batman')
        b = comic('b.cbz', cvdb='5')
        c = comic('c.cbz')
        self.assertEqual(len(self.drop([a, b, c])[0][0]), 3)
        groups, missing = self.drop([a, b, c], 'b.cbz')
        self.assertEqual(groups, [])
        self.assertEqual([(m, sorted(p[8] for p in copies)) for m, copies in missing], [(b, ['a.cbz', 'c.cbz'])])

    def test_every_copy_missing(self):
        a, b = comic('a.cbz'), comic('b.cbz')
        self.assertEqual(self.drop([a, b], 'a.cbz', 'b.cbz'), ([], [(a, []), (b, [])]))

    def test_fileless_books_are_left_to_the_rules(self):
        a, b = comic('a.cbz'), comic('Fileless')
        groups, missing = self.drop([a, b], 'Fileless')
        self.assertEqual((len(groups[0]), missing), (2, []))


class FreeNameTest(unittest.TestCase):

    def test_free_name_is_kept(self):
        self.assertEqual(free_name('A #1.cbz', lambda n: False), 'A #1.cbz')

    def test_counts_up_past_names_in_use(self):
        used = ['A v1.5 #1.cbz', 'A v1.5 #1 (2).cbz']
        self.assertEqual(free_name('A v1.5 #1.cbz', used.__contains__), 'A v1.5 #1 (3).cbz')

    def test_no_extension(self):
        self.assertEqual(free_name('A', ['A'].__contains__), 'A (2)')


if __name__ == '__main__':
    unittest.main()
