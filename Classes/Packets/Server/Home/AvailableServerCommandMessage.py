from Classes.Logic.LogicCommandManager import LogicCommandManager
from Classes.Packets.PiranhaMessage import PiranhaMessage


class AvailableServerCommandMessage(PiranhaMessage):
    def __init__(self, messageData):
        super().__init__(messageData)
        self.messageVersion = 0

    def encode(self, fields):
        commandID = fields["Command"]["ID"]
        self.writeVInt(commandID)
        command = LogicCommandManager.createCommand(commandID, self.messagePayload)
        if command is None:
            raise ValueError(f"unsupported server command id: {commandID}")
        self.messagePayload = command.encode(fields)
        self.offset = len(self.messagePayload)

    def decode(self):
        return {}

    def execute(message, calling_instance, fields):
        pass

    def getMessageType(self):
        return 24111

    def getMessageVersion(self):
        return self.messageVersion