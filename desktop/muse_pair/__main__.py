import argparse
import asyncio
import json
import logging
import sys
from muse_pair.bridge import SOCKET, run


def main():
    parser = argparse.ArgumentParser(description="Use this computer once to pair your phone with Muse.")
    parser.add_argument("--serial", help="ADB target when more than one phone is connected")
    parser.add_argument("--hci-index", type=int, default=0, help="Idle Bluetooth adapter index on Linux")
    parser.add_argument("--socket", default=SOCKET, help="Local socket named by a compatible Android app")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--cli", action="store_true", help="Run in a terminal")
    modes.add_argument("--gui", action="store_true", help="Show the desktop pairing window")
    parser.add_argument("--json", action="store_true", help="Emit newline-delimited JSON events for automation")
    parser.add_argument("--save-token", metavar="NEW_FILE", help="Pair on this computer and save the pairing token without ADB")
    args = parser.parse_args()
    if args.save_token and args.gui:
        parser.error("--save-token is a terminal option")
    if args.gui and args.json:
        parser.error("--json requires terminal mode")
    def emit(event, message):
        if args.json:
            print(json.dumps({"event": event, "message": message}), flush=True)
        else:
            print(message, file=sys.stderr if event == "error" else sys.stdout, flush=True)
    if args.hci_index < 0:
        parser.error("the adapter index must be positive or zero")
    # Libraries may log packets. The helper exposes lifecycle messages only.
    logging.disable(logging.CRITICAL)
    try:
        if args.gui:
            from muse_pair.window import show
            show(args)
        elif args.save_token:
            from pathlib import Path
            from getpass import getpass
            from .portable import pair, save_token
            if Path(args.save_token).exists():
                raise RuntimeError("Choose a new file for the pairing token.")
            token = asyncio.run(pair(getpass("Personal Gadget SDK token: "), sys.platform, args.hci_index,
                                     lambda msg: emit("progress", msg)))
            save_token(args.save_token, token)
            emit("paired", "Pairing file saved. Import it in Open Pocket. Keep it private.")
        else:
            paired = asyncio.run(run(args, sys.platform, lambda msg: emit("progress", msg)))
            if not paired:
                emit("unconfirmed", "The phone closed the relay without confirming pairing.")
                return 3
            emit("paired", "Your Android app confirmed pairing. You can unplug the phone.")
    except KeyboardInterrupt:
        return 130
    except (RuntimeError, ValueError, TimeoutError, OSError) as exc:
        emit("error", str(exc) if isinstance(exc, RuntimeError) else
             "Connection failed. Check the phone, Bluetooth permissions and setup instructions.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
