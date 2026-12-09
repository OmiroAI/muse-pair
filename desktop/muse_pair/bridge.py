"""Phone transport shared by all three desktop radios."""
from __future__ import annotations

import asyncio
import re
import struct
import subprocess
from contextlib import asynccontextmanager

from . import native, linux

SOCKET = "ai.omiro.musepair.relay"


class PairingConfirmed(Exception):
    """The phone verified and stored its grant."""


def adb(args, serial=None):
    command = ["adb"] + (["-s", serial] if serial else []) + args
    try:
        return subprocess.run(command, text=True, capture_output=True, check=True, timeout=15).stdout.strip()
    except FileNotFoundError:
        raise RuntimeError("Install Android Platform Tools and put adb on PATH.") from None
    except (subprocess.SubprocessError, OSError):
        raise RuntimeError("ADB could not reach the phone. Unlock it and approve USB debugging.") from None


@asynccontextmanager
async def phone(serial, socket_name):
    # adb forward accepts connections only on this computer's loopback interface.
    port = adb(["forward", "tcp:0", "localabstract:" + socket_name], serial)
    if not port.isdigit():
        raise RuntimeError("ADB returned an invalid local port.")
    writer = None
    try:
        # The phone may still be starting its foreground service when an agent connects.
        async with asyncio.timeout(8):
            for attempt in range(8):
                reader, writer = await asyncio.open_connection("127.0.0.1", int(port))
                try:
                    header = await reader.readexactly(2)
                    break
                except asyncio.IncompleteReadError as error:
                    writer.close()
                    if error.partial or attempt == 7:
                        raise RuntimeError("Start Muse pairing in your Android app, then try again.") from None
                    await asyncio.sleep(0.25)
            size, = struct.unpack(">H", header)
            if size != len("MuseGadget000000"):
                raise ValueError("Invalid gadget name length")
            name = (await reader.readexactly(size)).decode("ascii")
            if not re.fullmatch("MuseGadget[0-9A-F]{6}", name):
                raise ValueError("Invalid gadget name")
        yield name, reader, writer
    except asyncio.IncompleteReadError:
        raise RuntimeError("The phone disconnected during the pairing exchange.") from None
    finally:
        if writer:
            writer.close()
        adb(["forward", "--remove", "tcp:" + port], serial)


async def notifications(reader):
    """One orderly EOF ends the setup window. A partial frame is an error."""
    while True:
        header = await reader.read(2)
        if not header:
            return
        if len(header) == 1:
            header += await reader.readexactly(1)
        size, = struct.unpack(">H", header)
        if size == 0xffff:
            raise PairingConfirmed
        if size > 512:
            raise ValueError("Oversize Bluetooth packet")
        yield await reader.readexactly(size)


def receive(writer, data, mtu):
    if not 1 <= len(data) <= 512 or not 23 <= mtu <= 517:
        raise ValueError("Invalid Bluetooth write")
    writer.write(struct.pack(">HH", len(data), mtu) + data)


async def run(args, platform, report=print):
    async with phone(args.serial, args.socket) as (name, reader, writer):
        report("In Muse, open Settings → Devices → Add a device and select " + name + ".")
        if platform == "win32":
            report("Windows uses the adapter's Bluetooth name. If Muse filters it out, see docs/setup.md.")
        try:
            async with asyncio.timeout(330):
                if platform.startswith("linux"):
                    await linux.run(name, reader, writer, args.hci_index, report)
                elif platform in {"darwin", "win32"}:
                    await native.run(name, reader, writer, platform, report)
                else:
                    raise RuntimeError("Use Linux, Windows or macOS.")
        except PairingConfirmed:
            return True
    report("Phone connection closed. Check the pairing result in your Android app.")
    return False
