from Classes.ByteStreamHelper import ByteStreamHelper
from Classes.Logic.LogicLong import LogicLong


class LogicBattlePlayerMap:
    @staticmethod
    def decode(bytestream, fields):
        fields["MapID"] = LogicLong()
        ByteStreamHelper.decodeLogicLong(bytestream, fields["MapID"])
        return fields
