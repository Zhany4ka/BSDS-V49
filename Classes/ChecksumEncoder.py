from Classes.CPPDefs import CPPDefs
from Classes.Debugger import Debugger
from Classes.Logic.LogicLong import LogicLong

MASK32 = 0xFFFFFFFF


class ChecksumEncoder:
    def __init__(self):
        self.checksum = 0
        self.checksum2 = 0
        self.checksumEnabled = True

    def destruct(self):
        self.checksum = 0
        self.checksum2 = 0
        self.checksumEnabled = True

    def enableCheckSum(self, state):
        if not self.checksumEnabled or state:
            if not self.checksumEnabled and state:
                self.checksum = self.checksum2
            self.checksumEnabled = state
        else:
            self.checksum2 = self.checksum
            self.checksumEnabled = False

    def equals(self, checksum_instance):
        if not checksum_instance:
            return False
        return self.getCheckSum() == checksum_instance.getCheckSum()

    def getCheckSum(self):
        if not self.checksumEnabled:
            checksum = self.checksum2
        else:
            checksum = self.checksum
        return checksum

    @staticmethod
    def hashCode():
        Debugger.error("ChecksumEncoder hashCode not designed")
        return 42

    @staticmethod
    def isByteStream():
        return False

    def isCheckSumEnabled(self):
        return self.checksumEnabled

    @staticmethod
    def isCheckSumOnlyMode():
        return True

    def resetCheckSum(self):
        self.checksum = 0
        self.checksum2 = 0

    # Every accumulation below mirrors a C++ ``unsigned int`` field.  Python
    # integers do not wrap, so the result is truncated to 32 bits after each
    # step instead of only implicitly inside the rotation helper.
    def writeBoolean(self, value):
        if value: integer = 13
        else: integer = 7
        self.checksum = (integer + CPPDefs.__ROR4__(self.checksum, 31)) & MASK32

    def writeByte(self, value):
        self.checksum = (CPPDefs.__ROR4__(self.checksum, 31) + value + 11) & MASK32

    def writeBytes(self, value, length):
        integer = (length + 38) if value is not None else 37
        self.checksum = (CPPDefs.__ROR4__(self.checksum, 31) + integer) & MASK32

    def writeInt8(self, value):
        if not -0x80 <= value <= 0x7F:
            Debugger.error(f"ChecksumEncoder.writeInt8 value out of range: {value}")
        self.checksum = (CPPDefs.__ROR4__(self.checksum, 31) + value + 11) & MASK32

    def writeInt16(self, value):
        if not -0x8000 <= value <= 0x7FFF:
            Debugger.error(f"ChecksumEncoder.writeInt16 value out of range: {value}")
        self.checksum = (CPPDefs.__ROR4__(self.checksum, 31) + value + 19) & MASK32

    def writeInt24(self, value):
        if not -0x800000 <= value <= 0x7FFFFF:
            Debugger.error(f"ChecksumEncoder.writeInt24 value out of range: {value}")
        # Only the low 24 bits of the value contribute to the checksum.
        self.checksum = ((value & 0xFFFFFF) + CPPDefs.__ROR4__(self.checksum, 31) + 21) & MASK32

    def writeInt(self, value):
        self.checksum = (CPPDefs.__ROR4__(self.checksum, 31) + value + 9) & MASK32

    @staticmethod
    def writeLong(bytestream, logicLong):
        logicLong.encode(bytestream)

    @staticmethod
    def _logicLongParts(value):
        """Split a packed 64-bit integer or LogicLong into (high, low)."""
        if isinstance(value, LogicLong):
            return value.high & MASK32, value.low & MASK32
        if hasattr(value, "high") and hasattr(value, "low"):
            return value.high & MASK32, value.low & MASK32
        if isinstance(value, int):
            return LogicLong.getHigherInt(value), LogicLong.getLowerInt(value)
        raise TypeError(f"writeLongLong expects an int or LogicLong, got {type(value).__name__}")

    def writeLongLong(self, logicLong):
        high, low = self._logicLongParts(logicLong)
        self.checksum = (
            low
            + CPPDefs.__ROR4__(high + CPPDefs.__ROR4__(self.checksum, 31) + 67, 31)
            + 91
        ) & MASK32

    def writeShort(self, value):
        self.checksum = (CPPDefs.__ROR4__(self.checksum, 31) + value + 19) & MASK32

    @staticmethod
    def _stringByteLength(value):
        """Return the number of UTF-8 bytes a wire string occupies."""
        if value is None:
            return 0
        if isinstance(value, str):
            return len(value.encode("utf-8"))
        return len(value)

    def writeString(self, value):
        checksum = CPPDefs.__ROR4__(self.checksum, 31)
        if value is not None:
            self.checksum = (checksum + self._stringByteLength(value) + 28) & MASK32
        else:
            self.checksum = (checksum + 27) & MASK32

    def writeStringReference(self, value):
        self.checksum = (
            self._stringByteLength(value)
            + CPPDefs.__ROR4__(self.checksum, 31)
            + 38
        ) & MASK32

    def writeVInt(self, value):
        self.checksum = (value + CPPDefs.__ROR4__(self.checksum, 31) + 33) & MASK32

    def writeVLong(self, high, low):
        self.checksum = (
            low
            + CPPDefs.__ROR4__(high + CPPDefs.__ROR4__(self.checksum, 31) + 65, 31)
            + 88
        ) & MASK32