from Classes.ServerLog import get_logger

logger = get_logger("messaging")


class Messaging:
    HEADER_SIZE = 7
    MAX_MESSAGE_TYPE = 0xFFFF
    MAX_PAYLOAD_LENGTH = 0xFFFFFF
    MAX_MESSAGE_VERSION = 0xFFFF

    @staticmethod
    def writeHeader(message, payloadLen):
        """Append the 7-byte frame header: u16 type, u24 length, u16 version."""
        messageType = message.getMessageType()
        messageVersion = message.getMessageVersion()
        if not 0 <= messageType <= Messaging.MAX_MESSAGE_TYPE:
            raise ValueError(f"message type out of range: {messageType}")
        if not 0 <= payloadLen <= Messaging.MAX_PAYLOAD_LENGTH:
            raise ValueError(f"payload length out of range: {payloadLen}")
        if not 0 <= messageVersion <= Messaging.MAX_MESSAGE_VERSION:
            raise ValueError(f"message version out of range: {messageVersion}")
        header = (
            messageType.to_bytes(2, 'big')
            + payloadLen.to_bytes(3, 'big')
            + messageVersion.to_bytes(2, 'big')
        )
        message.messageBuffer += header
        return header

    @staticmethod
    def readHeader(headerBytes):
        if len(headerBytes) < Messaging.HEADER_SIZE:
            raise ValueError(
                f"message header must be at least {Messaging.HEADER_SIZE} bytes, "
                f"got {len(headerBytes)}"
            )
        messageType = int.from_bytes(headerBytes[:2], 'big')
        payloadLength = int.from_bytes(headerBytes[2:5], 'big')
        return [messageType, payloadLength]

    @staticmethod
    def sendMessage(messageType, fields, cryptoInit, player=None):
        from Classes.Logic.LogicLaserMessageFactory import LogicLaserMessageFactory
        message = LogicLaserMessageFactory.createMessageByType(messageType, b'')
        if message is None:
            raise ValueError(f"cannot send unimplemented message type {messageType}")
        try:
            if player is not None:
                message.encode(fields, player)
            else:
                message.encode(fields)
            message.messagePayload = cryptoInit.encryptServer(message.getMessageType(), message.messagePayload)
            Messaging.writeHeader(message, len(message.messagePayload))
            message.messageBuffer += message.messagePayload
            fields["Socket"].send(message.messageBuffer)
            return True
        except Exception:
            logger.exception("failed to send message type %s", messageType)
            return False
