class LogicLong:
    """A 64-bit identifier split into two protocol integers.

    The protocol serialises a long as two big-endian 32-bit integers: the
    higher half first, then the lower half.  Instances keep the halves as
    given (``readInt`` returns unsigned values), while the static helpers
    operate on a packed 64-bit integer so both representations can be
    converted without losing bits.
    """

    def __init__(self, high=0, low=0):
        self.high = high
        self.low = low

    @staticmethod
    def clone(logicLong):
        return LogicLong(logicLong.high, logicLong.low)

    def decode(self, bytestream):
        self.high = bytestream.readInt()
        self.low = bytestream.readInt()

    def encode(self, bytestream):
        bytestream.writeInt(self.high)
        bytestream.writeInt(self.low)

    def equals(self, logicLong):
        if isinstance(logicLong, LogicLong):
            return self.high == logicLong.high and self.low == logicLong.low
        return False

    @staticmethod
    def getHigherInt(value):
        """Return the higher 32 bits of a packed 64-bit integer."""
        return (value >> 32) & 0xFFFFFFFF

    @staticmethod
    def getLowerInt(value):
        """Return the lower 32 bits of a packed 64-bit integer."""
        return value & 0xFFFFFFFF

    def getLong(self):
        return LogicLong.toLong(self.high, self.low)

    def greaterThan(self, logicLong):
        if not logicLong:
            return False
        if self.high != logicLong.high:
            return self.high > logicLong.high
        return self.low > logicLong.low

    def hashCode(self):
        return 31 * self.high + self.low

    def isZero(self):
        return self.high == 0 and self.low == 0

    def set(self, high, low):
        self.high = high & 0xFFFFFFFF
        self.low = low & 0xFFFFFFFF

    @staticmethod
    def toLong(high, low):
        """Pack two 32-bit halves into a signed 64-bit integer."""
        value = ((int(high) & 0xFFFFFFFF) << 32) | (int(low) & 0xFFFFFFFF)
        if value & (1 << 63):
            value -= 1 << 64
        return value

    @staticmethod
    def toString(text, logiclong):
        print(text, f"LogicLong({logiclong.high},{logiclong.low})")

    def __repr__(self):
        return f"LogicLong(high={self.high}, low={self.low})"
