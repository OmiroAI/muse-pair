import asyncio
import io
from pathlib import Path
import struct
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "desktop"))
from muse_pair import bridge


class Frames(unittest.IsolatedAsyncioTestCase):
    async def packets(self, data):
        reader = asyncio.StreamReader()
        reader.feed_data(data)
        reader.feed_eof()
        return [packet async for packet in bridge.notifications(reader)]

    async def test_notifications_preserve_frame_boundaries_and_disconnect(self):
        payload = b"t" * 512
        self.assertEqual(await self.packets(b"\x00\x01x\x02\x00" + payload + b"\x00\x00"),
                         [b"x", payload, b""])

    async def test_only_an_explicit_phone_confirmation_signals_pairing(self):
        self.assertEqual(await self.packets(b""), [])
        with self.assertRaises(bridge.PairingConfirmed):
            await self.packets(b"\xff\xff")

    async def test_phone_can_retry_then_confirm_after_disconnect(self):
        reader = asyncio.StreamReader()
        reader.feed_data(b"\x00\x00\x00\x02ok\xff\xff")
        reader.feed_eof()
        packets = bridge.notifications(reader)
        self.assertEqual(await anext(packets), b"")
        self.assertEqual(await anext(packets), b"ok")
        with self.assertRaises(bridge.PairingConfirmed):
            await anext(packets)

    async def test_truncated_and_oversize_notifications(self):
        for partial in (b"\x00", b"\x00\x02x"):
            with self.assertRaises(asyncio.IncompleteReadError):
                await self.packets(partial)
        with self.assertRaises(ValueError):
            await self.packets(b"\x02\x01")

    def test_radio_write_carries_negotiated_mtu(self):
        output = io.BytesIO()
        bridge.receive(output, b"ok", 247)
        self.assertEqual(output.getvalue(), struct.pack(">HH", 2, 247) + b"ok")
        for payload, mtu in [(b"", 23), (bytes(513), 23), (b"x", 22), (b"x", 518)]:
            with self.assertRaises(ValueError):
                bridge.receive(output, payload, mtu)


class Forward(unittest.IsolatedAsyncioTestCase):
    async def exercise(self, name):
        async def android(_, writer):
            data = name.encode("ascii")
            writer.write(struct.pack(">H", len(data)) + data)
            await writer.drain()
            writer.close()
            await writer.wait_closed()

        server = await asyncio.start_server(android, "127.0.0.1", 0)
        port = str(server.sockets[0].getsockname()[1])
        async with server:
            with patch.object(bridge, "adb", side_effect=[port, ""]) as adb:
                try:
                    async with bridge.phone(None, bridge.SOCKET) as (actual, _, _):
                        self.assertEqual(actual, name)
                finally:
                    self.assertEqual(adb.call_args_list[0].args, (["forward", "tcp:0", "localabstract:" + bridge.SOCKET], None))
                    self.assertEqual(adb.call_args_list[-1].args, (["forward", "--remove", "tcp:" + port], None))

    async def test_valid_handshake(self):
        await self.exercise("MuseGadgetABCDEF")

    async def test_invalid_handshake_releases_forward(self):
        with self.assertRaises(ValueError):
            await self.exercise("MuseGadgetabcdef")
