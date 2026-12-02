"""Data structures used to find and join similar images."""

from __future__ import annotations


def hamming(a: int, b: int) -> int:
    """Number of bits that differ between two hashes."""
    return (a ^ b).bit_count()


class UnionFind:
    """Tracks which items, numbered from 0, have been joined into the same set."""

    def __init__(self, size: int) -> None:
        self._parent = list(range(size))

    def find(self, item: int) -> int:
        """Return the item that represents `item`'s set."""
        parent = self._parent
        while parent[item] != item:
            parent[item] = parent[parent[item]]
            item = parent[item]
        return item

    def union(self, a: int, b: int) -> None:
        root_a, root_b = self.find(a), self.find(b)
        if root_a != root_b:
            self._parent[root_b] = root_a


class BKTree:
    """Metric tree over integers under Hamming distance."""

    def __init__(self) -> None:
        self._root: tuple[int, dict] | None = None

    def add(self, value: int) -> None:
        if self._root is None:
            self._root = (value, {})
            return
        node = self._root
        while True:
            distance = hamming(value, node[0])
            if distance == 0:
                return
            child = node[1].get(distance)
            if child is None:
                node[1][distance] = (value, {})
                return
            node = child

    def query(self, value: int, radius: int) -> list[int]:
        """Return every stored value within `radius` of `value`."""
        if self._root is None:
            return []
        found = []
        stack = [self._root]
        while stack:
            node_value, children = stack.pop()
            distance = hamming(value, node_value)
            if distance <= radius:
                found.append(node_value)
            for edge, child in children.items():
                if distance - radius <= edge <= distance + radius:
                    stack.append(child)
        return found
