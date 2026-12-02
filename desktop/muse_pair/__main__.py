import argparse
import asyncio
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
    args = parser.parse_args()
    if args.hci_index < 0:
        parser.error("the adapter index must be positive or zero")
    # Libraries may log packets. The helper exposes lifecycle messages only.
    logging.disable(logging.CRITICAL)
    try:
        if args.gui:
            from muse_pair.window import show
            show(args)
        else:
            asyncio.run(run(args, sys.platform))
    except KeyboardInterrupt:
        return 130
    except (RuntimeError, ValueError, TimeoutError, OSError) as exc:
        print(str(exc) if isinstance(exc, RuntimeError) else
              "Connection failed. Check the phone, Bluetooth permissions and setup instructions.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
