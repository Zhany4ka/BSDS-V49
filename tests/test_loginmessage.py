import unittest
from unittest import mock

from tests.support import make_stream, stream_bytes

import Configuration
from Classes.Packets.Client.Authentification.LoginMessage import LoginMessage


def build_login_payload():
    """Build a payload that follows LoginMessage.decode field by field."""
    stream = make_stream()
    stream.writeLong(0, 123)
    stream.writeString("pass-token")
    stream.writeInt(47)
    stream.writeInt(227)
    stream.writeInt(1)
    stream.writeString("resource-sha")
    stream.writeString("device-model")
    stream.writeDataReference(0)
    stream.writeString("en")
    stream.writeString("os-version")
    stream.writeBoolean(False)
    stream.writeString("imei")
    stream.writeString("android-id")
    stream.writeBoolean(False)
    stream.writeString("apple-ifv")
    stream.writeInt(12345)
    stream.writeVInt(0)
    stream.writeString("47.1.227")
    stream.writeString("tencent-open-id")
    stream.writeString("tencent-token")
    stream.writeVInt(3)
    stream.writeString("first-verifier")
    stream.writeString("licensing-signature")
    stream.writeString("second-verifier")
    stream.writeCompressedString(b"scid-token")
    stream.writeBoolean(False)
    stream.writeString("yoozoo-ticket")
    stream.writeString("yoozoo-device")
    stream.writeString("unk-1")
    stream.writeString("unk-2")
    stream.writeString("unk-3")
    stream.writeString("unk-4")
    stream.writeString("CA")
    stream.writeString("unk-6")
    return bytes(stream.messagePayload)


class LoginMessageDecodeTests(unittest.TestCase):
    def decode(self, payload):
        message = LoginMessage(payload)
        with mock.patch.dict(Configuration.settings, {"PrintEnabled": False}):
            return message.decode()

    def test_decode_reads_all_fields(self):
        fields = self.decode(build_login_payload())
        self.assertEqual(fields["AccountID"], [0, 123])
        self.assertEqual(fields["PassToken"], "pass-token")
        self.assertEqual(fields["ClientMajor"], 47)
        self.assertEqual(fields["ClientMinor"], 227)
        self.assertEqual(fields["ClientBuild"], 1)
        self.assertEqual(fields["Device"], "device-model")
        self.assertEqual(fields["OSVersion"], "os-version")
        self.assertIs(fields["isAndroid"], False)
        self.assertEqual(fields["AppStore"], 0)
        self.assertEqual(fields["TencentPlatform"], 3)
        self.assertEqual(fields["SupercellIdToken"], b"scid-token")
        self.assertEqual(fields["Country"], "CA")

    def test_both_device_verifier_responses_are_preserved(self):
        fields = self.decode(build_login_payload())
        self.assertEqual(fields["DeviceVerifierResponse"], "first-verifier")
        self.assertEqual(fields["AppLicensingSignature"], "licensing-signature")
        self.assertEqual(fields["DeviceVerifierResponse2"], "second-verifier")

    def test_decode_consumes_entire_payload(self):
        message = LoginMessage(build_login_payload())
        with mock.patch.dict(Configuration.settings, {"PrintEnabled": False}):
            message.decode()
        self.assertTrue(message.isAtEnd())


if __name__ == "__main__":
    unittest.main()
