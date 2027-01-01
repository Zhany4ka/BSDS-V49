import Configuration
from Classes.ByteStream import ByteStream
from Classes.Utility import Utility


class PiranhaMessage(ByteStream):
    def __init__(self, messageData):
        super().__init__(messageData)
        self.messageBuffer = messageData
        self.fields = {}

    def decode(self, fields):
        if Configuration.settings['PrintEnabled']:
            Utility.parseFields(fields)

    def encode(self, fields):
        """Encode *fields*; concrete messages override this method."""
        raise NotImplementedError

    def getLength(self):
        if self.messagePayload is None:
            return 0
        return len(self.messagePayload)

    def isServerToClient(self):
        messageType = self.getMessageType()
        if 20000 <= messageType < 30000 or messageType == 40000:
            return True
        return False
