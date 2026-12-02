"""Run the native GATT publisher over bounded, private stdio pipes."""
import asyncio
import base64
import json
from pathlib import Path
import sys


def radio_path(platform):
    base = Path(sys.executable).parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parents[2] / "dist"
    if platform == "darwin":
        return base / "radio/GadgetRadio.app/Contents/MacOS/GadgetRadio"
    return base / "radio/GadgetRadio.exe"


async def run(name, reader, writer, platform, report):
    from .bridge import notifications, receive

    path = radio_path(platform)
    if not path.is_file():
        raise RuntimeError("Native Bluetooth component missing. Use the build for your operating system.")
    proc = await asyncio.create_subprocess_exec(str(path), name, stdin=asyncio.subprocess.PIPE,
                                                stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL,
                                                limit=8192)

    async def from_radio():
        mtu = 23
        while line := await proc.stdout.readline():
            event = json.loads(line)
            kind = event["event"]
            if kind == "ready":
                report("Bluetooth advertising started.")
            elif kind == "mtu":
                mtu = max(23, min(517, int(event["value"])))
            elif kind == "write":
                receive(writer, base64.b64decode(event["data"], validate=True), mtu)
                await writer.drain()
            elif kind == "disconnect":
                writer.write(b"\0\0")
                await writer.drain()
            elif kind == "error":
                raise RuntimeError("The Bluetooth radio reported an error. Check permissions and peripheral support.")
        if await proc.wait():
            raise RuntimeError("The Bluetooth publisher stopped unexpectedly.")

    async def to_radio():
        async for packet in notifications(reader):
            command = ({"op": "notify", "data": base64.b64encode(packet).decode("ascii")}
                       if packet else {"op": "disconnect"})
            proc.stdin.write(json.dumps(command).encode() + b"\n")
            await proc.stdin.drain()
            if packet:
                await asyncio.sleep(.04)

    tasks = [asyncio.create_task(from_radio()), asyncio.create_task(to_radio())]
    try:
        done, _ = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
        for task in done:
            task.result()
    finally:
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        proc.stdin.close()
        try:
            await asyncio.wait_for(proc.wait(), 3)
        except TimeoutError:
            proc.kill()
            await proc.wait()
