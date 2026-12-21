class Rectangle:
    """
    A rectangle that can be iterated over.

    Iterating yields two dictionaries, in this order:
        {'length': <length>}
        {'width': <width>}
    """

    def __init__(self, length: int, width: int):
        self.length = length
        self.width = width

    def __iter__(self):
        yield {"length": self.length}
        yield {"width": self.width}
