from Classes.CPPDefs import CPPDefs
from Classes.Debugger import Debugger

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

        if not checksum_instance.checksumEnabled:
            checksum = checksum_instance.checksum
        else:
            checksum2 = checksum_instance.checksum2

        if not self.checksumEnabled:
            checksum = self.checksum
        else:
            checksum2 = self.checksum2
        return checksum == checksum2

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
        if value + 0x80 >= 0x100:
            Debugger.error("")
        self.checksum = (CPPDefs.__ROR4__(self.checksum, 31) + value + 11) & MASK32

    def writeInt16(self, value):
        if value + 0x8000 >= 0x10000:
            Debugger.error("")
        self.checksum = (CPPDefs.__ROR4__(self.checksum, 31) + value + 19) & MASK32

    def writeInt24(self, value):
        if value + 0x800000 >= 0x1000000:
            Debugger.error("")
        self.checksum = ((value & 0xFFFFFF) + CPPDefs.__ROR4__(self.checksum, 31) + value + 21) & MASK32

    def writeInt(self, value):
        self.checksum = (CPPDefs.__ROR4__(self.checksum, 31) + value + 9) & MASK32

    @staticmethod
    def writeLong(bytestream, logicLong):
        logicLong.encode(bytestream)

    def writeLongLong(self, logicLong):
        self.checksum = (
            logicLong.getLowerInt()
            + CPPDefs.__ROR4__(logicLong.getHigherInt() + CPPDefs.__ROR4__(self.checksum, 31) + 67, 31)
            + 91
        ) & MASK32

    def writeShort(self, value):
        self.checksum = (CPPDefs.__ROR4__(self.checksum, 31) + value + 19) & MASK32

    def writeString(self, value):
        checksum = CPPDefs.__ROR4__(self.checksum, 31)
        if value:
            self.checksum = (checksum + len(value) + 28) & MASK32
        else:
            self.checksum = (checksum + 27) & MASK32

    def writeStringReference(self, value):
        self.checksum = (len(value) + CPPDefs.__ROR4__(self.checksum, 31) + 38) & MASK32

    def writeVInt(self, value):
        self.checksum = (value + CPPDefs.__ROR4__(self.checksum, 31) + 33) & MASK32

    def writeVLong(self, high, low):
        self.checksum = (
            low
            + CPPDefs.__ROR4__(high + CPPDefs.__ROR4__(self.checksum, 31) + 65, 31)
            + 88
        ) & MASK32