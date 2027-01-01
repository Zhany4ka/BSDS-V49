import zlib
from Classes.Logic.LogicLong import LogicLong


class ByteStreamHelper:
    def readDataReference(self):
        high = self.readVInt()
        if not high:
            return None
        low = self.readVInt()
        return [high, low]

    def writeDataReference(self, high=0, low=-1):
        self.writeVInt(high)
        if high != 0:
            self.writeVInt(low)

    def compress(self, data):
        compressedText = zlib.compress(data)
        self.writeInt(len(compressedText) + 4)
        self.writeIntLittleEndian(len(data))
        self.messagePayload += compressedText
        self.offset += len(compressedText)

    def decompress(self):
        data_length = self.readInt()
        self.readIntLittleEndian()
        if data_length < 4:
            return b''
        compressed = self.readBytes(data_length - 4, max=0xFFFFFF)
        if not compressed:
            return b''
        return zlib.decompress(compressed)

    def decodeIntList(self):
        length = self.readVInt()
        if length < 0:
            raise ValueError(f"negative int list length: {length}")
        intList = []
        for i in range(length):
            intList.append(self.readVInt())
        return intList

    def decodeLogicLong(self, logicLong=None):
        if logicLong is None:
            logicLong = LogicLong(0, 0)
        logicLong.high = self.readVInt()
        logicLong.low = self.readVInt()
        return logicLong

    def decodeLogicLongList(self):
        length = self.readVInt()
        if length < 0:
            raise ValueError(f"negative logic-long list length: {length}")
        logicLongList = []
        for i in range(length):
            logicLongList.append(LogicLong(self.readVInt(), self.readVInt()))
        return logicLongList

    def encodeIntList(self, intList):
        length = len(intList)
        self.writeVInt(length)
        for i in intList:
            self.writeVInt(i)

    def encodeLogicLong(self, logicLong):
        if logicLong is None:
            logicLong = LogicLong(0, 0)
        self.writeVInt(logicLong.high)
        self.writeVInt(logicLong.low)

    def encodeLogicLongList(self, logicLongList):
        length = len(logicLongList)
        self.writeVInt(length)
        for logicLong in logicLongList:
            self.writeVInt(logicLong.high)
            self.writeVInt(logicLong.low)
