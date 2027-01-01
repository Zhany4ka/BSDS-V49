from copy import deepcopy

from Classes.Commands.LogicCommand import LogicCommand
from Classes.Instances.PlayerDefaults import OWNED_BRAWLERS, OWNED_PINS, OWNED_THUMBNAILS
from Classes.Messaging import Messaging

# Backwards-compatible aliases for the former module-level copies.
OwnedPinsLatest = list(OWNED_PINS)
OwnedThumbnailsLatest = list(OWNED_THUMBNAILS)
OwnedBrawlersLatest = deepcopy(OWNED_BRAWLERS)


class LogicPurchaseOfferCommand(LogicCommand):
    def __init__(self, commandData):
        super().__init__(commandData)

    def encode(self, fields):
        LogicCommand.encode(self, fields)
        self.writeVInt(0)
        self.writeDataReference(0)
        return self.messagePayload

    def decode(self, calling_instance):
        fields = {}
        LogicCommand.decode(calling_instance, fields, False)
        fields["Unk1"] = calling_instance.readVInt()
        fields["Unk2"] = calling_instance.readDataReference()
        LogicCommand.parseFields(fields)
        return fields

    def execute(self, calling_instance, fields, cryptoInit):
        if fields.get("Unk1") == 0:
            fields["Socket"] = calling_instance.client
            fields.update({"ServerChecksum": 0, "ClientChecksum": 0, "Tick": 0})
            Messaging.sendMessage(24104, fields, cryptoInit)

    def getCommandType(self):
        return 519
