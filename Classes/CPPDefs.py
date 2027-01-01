class CPPDefs:
    """Helpers emulating the C++ bit operations used by the protocol.

    Python integers have unlimited precision, so every rotate must explicitly
    truncate to the width of the C++ type it emulates.  Without that mask a
    checksum grows beyond 32 bits after a few writes and stops matching the
    client's implementation.
    """

    @staticmethod
    def _rotl(value, count, width):
        mask = (1 << width) - 1
        value &= mask
        count %= width
        if count == 0:
            return value
        return ((value << count) | (value >> (width - count))) & mask

    @staticmethod
    def _rotr(value, count, width):
        mask = (1 << width) - 1
        value &= mask
        count %= width
        if count == 0:
            return value
        return ((value >> count) | (value << (width - count))) & mask

    # region Rotate Left
    @staticmethod
    def rotl8(value, count):
        return CPPDefs._rotl(value, count, 8)

    @staticmethod
    def rotl16(value, count):
        return CPPDefs._rotl(value, count, 16)

    @staticmethod
    def rotl32(value, count):
        return CPPDefs._rotl(value, count, 32)

    @staticmethod
    def rotl64(value, count):
        return CPPDefs._rotl(value, count, 64)

    @staticmethod
    def __ROL1__(value, count):
        return CPPDefs.rotl8(value, count)

    @staticmethod
    def __ROL2__(value, count):
        return CPPDefs.rotl16(value, count)

    @staticmethod
    def __ROL4__(value, count):
        return CPPDefs.rotl32(value, count)

    @staticmethod
    def __ROL8__(value, count):
        return CPPDefs.rotl64(value, count)
    # endregion

    # region Rotate Right
    @staticmethod
    def rotr8(value, count):
        return CPPDefs._rotr(value, count, 8)

    @staticmethod
    def rotr16(value, count):
        return CPPDefs._rotr(value, count, 16)

    @staticmethod
    def rotr32(value, count):
        return CPPDefs._rotr(value, count, 32)

    @staticmethod
    def rotr64(value, count):
        return CPPDefs._rotr(value, count, 64)

    @staticmethod
    def __ROR1__(value, count):
        return CPPDefs.rotr8(value, count)

    @staticmethod
    def __ROR2__(value, count):
        return CPPDefs.rotr16(value, count)

    @staticmethod
    def __ROR4__(value, count):
        return CPPDefs.rotr32(value, count)

    @staticmethod
    def __ROR8__(value, count):
        return CPPDefs.rotr64(value, count)
    # endregion
