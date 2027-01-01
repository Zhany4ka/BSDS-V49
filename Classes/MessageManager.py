from Classes.Logic.LogicLaserMessageFactory import LogicLaserMessageFactory
from Classes.Messaging import Messaging
from Classes.ServerLog import get_logger

logger = get_logger("messages")


class MessageManager:
    @staticmethod
    def receiveMessage(calling_instance, messageType, messagePayload, cryptoInit):
        """Decode and execute one message for *calling_instance* (a Connection)."""
        message = LogicLaserMessageFactory.createMessageByType(messageType, messagePayload)
        if message is not None:
            try:
                if message.isServerToClient():
                    message.encode()
                else:
                    message.fields = message.decode()
                    message.execute(calling_instance, message.fields, cryptoInit)
            except Exception:
                logger.exception("failed to handle message type %s", messageType)
        if messageType > 10100:
            Messaging.sendMessage(23457, {"Socket": calling_instance.client}, cryptoInit, calling_instance.player)
