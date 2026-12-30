"""Grade the inventory artifact in the supplied testbed directory."""

import sys

from artifacts import main

if __name__ == "__main__":
    main("inventory", sys.argv[1])
