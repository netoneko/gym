"""Grade the reservations artifact in the supplied testbed directory."""

import sys

from artifacts import main

if __name__ == "__main__":
    main("reservations", sys.argv[1])
