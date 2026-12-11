"""One-time handoff from the paired desktop identity to a phone."""
import asyncio
import base64
import json
import os
import re
import struct
import time

from . import linux, native


def encode(mac, credentials):
    record = {"identity": {"mac": mac}, "sdk_token_reported": True, "credentials": {
        "access_token": credentials.access_token, "refresh_token": credentials.refresh_token,
        "username": credentials.username, "token_type": "device",
        "access_token_saved_at": int(time.time())}}
    data = json.dumps(record, separators=(",", ":")).encode()
    return "musepair1." + base64.urlsafe_b64encode(data).decode().rstrip("=")


def save_token(path, token):
    with os.fdopen(
            os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as out:
        out.write(token + "\n")


async def pair(sdk, platform, index, report, show_name=None):
    from musegadget.ble_setup import ProvisionFailed, SetupController
    from musegadget.identity import Identity, generate_mac
    from musegadget.muse_api import fetch_vms_with_status, api_root
    from musegadget.pairing import PairingSession

    if not re.fullmatch(r"mgst_[A-Za-z0-9_-]{42}[AEIMQUYcgkosw048]", sdk):
        raise RuntimeError("Enter a complete personal Gadget SDK token.")
    identity = Identity(generate_mac())
    if identity.setup_node_id != "homelink-" + identity.suffix:
        raise RuntimeError("Use the default Muse gadget identity mode for Android pairing.")
    loop = asyncio.get_running_loop()
    outbound = asyncio.StreamReader()
    token = None
    closed = False

    def deliver(data):
        if not closed:
            outbound.feed_data(data)

    class Radio:
        packet_mtu = 23

        def mtu(self):
            return self.packet_mtu

        def send_packets(self, packets):
            if closed:
                return
            for packet in packets:
                loop.call_soon_threadsafe(deliver, struct.pack(">H", len(packet)) + packet)

        def disconnect(self, delay):
            if not closed:
                loop.call_soon_threadsafe(loop.call_later, delay, deliver, b"\0\0")

        def write(self, frame):
            if frame == b"\0\0":
                controller.on_disconnect()
            else:
                _, self.packet_mtu = struct.unpack(">HH", frame[:4])
                controller.on_write(frame[4:])

        async def drain(self):
            pass

        def is_closing(self):
            return closed

    class Network:
        def is_online(self):
            return True

        def current_connection_entry(self):
            return {"ssid": "Use current connection", "secure": False, "rssi": -40}

    def provision(creds, commit):
        def save():
            nonlocal token
            token = encode(identity.mac, creds)
            return True
        if not creds.refresh_token or not creds.access_token or not fetch_vms_with_status(creds.access_token, api_root())[0]:
            raise ProvisionFailed("auth_failed")
        if not commit(save):
            raise ProvisionFailed("error_storage")

    radio = Radio()
    session = PairingSession(node_id=identity.setup_node_id, device_id=identity.device_id,
                             mac=identity.mac, firmware_version="0.1", sdk_token=sdk)
    def finish():
        if not closed:
            loop.call_soon_threadsafe(loop.call_later, 1.5, outbound.feed_eof)

    controller = SetupController(pairing=session, identity=identity, version="0.1", transport=radio,
                                 network=Network(), provision=provision, on_complete=finish)
    if show_name:
        show_name(identity.ble_name)
    report("In Muse, open Settings → Devices → Add a device. Choose " + identity.ble_name + " and approve.")
    controller.start()
    try:
        async with asyncio.timeout(330):
            if platform.startswith("linux"):
                await linux.run(identity.ble_name, outbound, radio, index, report)
            else:
                await native.run(identity.ble_name, outbound, radio, platform, report)
    finally:
        closed = True
        controller.stop()
    if not token:
        raise RuntimeError("Pairing closed before Muse approved the gadget.")
    return token
