import sys
from muse_pair.__main__ import main

if __name__ == "__main__":
    if len(sys.argv) == 1:
        sys.argv.append("--gui")
    sys.exit(main())
