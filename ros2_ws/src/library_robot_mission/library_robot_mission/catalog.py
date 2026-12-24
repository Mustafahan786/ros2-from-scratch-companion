"""
The book catalog: where each book is, and where to deliver it.

Plain Python with no ROS imports, so it can be unit tested on its own.
"""
from dataclasses import dataclass
import math

import yaml


@dataclass(frozen=True)
class Place:
    """A named pose in the map frame (meters, radians)."""

    name: str
    x: float
    y: float
    yaw: float


@dataclass(frozen=True)
class Book:
    """A book and the pose from which the robot can take it off its shelf."""

    book_id: str
    title: str
    shelf: str
    pickup: Place


@dataclass(frozen=True)
class Catalog:
    """All the books, the circulation desk and the charging dock."""

    books: dict
    desk: Place
    dock: Place

    def find(self, book_id):
        """Return the book with this id, or None. Ids ignore case and spaces."""
        key = book_id.strip().lower().replace(' ', '-')
        return self.books.get(key)


def _place(name, entry):
    try:
        x, y, yaw = float(entry['x']), float(entry['y']), float(entry['yaw'])
    except (KeyError, TypeError, ValueError) as err:
        raise ValueError(f'{name}: needs numeric x, y and yaw ({err})') from err
    if not -math.pi - 1e-3 <= yaw <= math.pi + 1e-3:
        raise ValueError(f'{name}: yaw {yaw} is outside [-pi, pi]')
    return Place(entry.get('name', name), x, y, yaw)


def parse_catalog(data):
    """Build a Catalog from the dictionary loaded from books.yaml."""
    if not isinstance(data, dict) or 'books' not in data:
        raise ValueError('the catalog needs a "books" section')
    books = {}
    for book_id, entry in data['books'].items():
        books[book_id] = Book(
            book_id=book_id,
            title=entry.get('title', book_id),
            shelf=entry.get('shelf', '?'),
            pickup=_place(book_id, entry),
        )
    if not books:
        raise ValueError('the catalog has no books')
    return Catalog(books=books,
                   desk=_place('desk', data['desk']),
                   dock=_place('dock', data['dock']))


def load_catalog(path):
    """Load books.yaml from a file path."""
    with open(path) as f:
        return parse_catalog(yaml.safe_load(f))


def yaw_to_quaternion(yaw):
    """Return (x, y, z, w) of a rotation of yaw radians about z."""
    return 0.0, 0.0, math.sin(yaw / 2.0), math.cos(yaw / 2.0)
