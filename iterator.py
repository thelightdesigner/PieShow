class PieIterator:
    def __init__(self, iterable):
        self.iterable = iterable
        self.current_idx = -1

    def next(self):
        if not self.has_next(): raise IndexError('Iterator does not have next value')
        self.current_idx += 1
        return self.iterable[self.current_idx]

    def reset(self):
        self.current_idx = -1

    def has_next(self):
        return self.current_idx + 1 < len(self.iterable)

    def peak_next(self):
        return None if not self.has_next() else self.iterable[self.current_idx + 1]
