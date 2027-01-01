from Classes.Packets.PiranhaMessage import PiranhaMessage


class ListBrawlTvChannelsMessage(PiranhaMessage):
    """Server-to-client list of Brawl TV channels (message type 24700)."""

    DEFAULT_CHANNELS = (
        {"Unk1": 1, "Name": "hacc", "SecondaryName": "hacc2"},
    )

    def __init__(self, messageData):
        super().__init__(messageData)
        self.messageVersion = 0

    def encode(self, fields=None, player=None):
        channels = (fields or {}).get("Channels", self.DEFAULT_CHANNELS)
        self.writeVInt(len(channels))
        for channel in channels:
            self.writeVInt(channel.get("Unk1", 1))
            self.writeString(channel["Name"])
            self.writeString(channel["SecondaryName"])

    def decode(self):
        fields = {"Channels": []}
        channel_count = self.readVInt()
        for _ in range(channel_count):
            fields["Channels"].append({
                "Unk1": self.readVInt(),
                "Name": self.readString(),
                "SecondaryName": self.readString(),
            })
        super().decode(fields)
        return fields

    def execute(message, calling_instance, fields):
        pass

    def getMessageType(self):
        return 24700

    def getMessageVersion(self):
        return self.messageVersion
