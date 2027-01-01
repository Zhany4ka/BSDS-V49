class LogicStringUtil:
    @staticmethod
    def getBytes(string):
        if isinstance(string, (bytes, bytearray)):
            return bytes(string)
        return string.encode("utf-8")

    @staticmethod
    def getByteLength(string):
        if isinstance(string, str):
            string = string.encode("utf-8")
        return len(string)
