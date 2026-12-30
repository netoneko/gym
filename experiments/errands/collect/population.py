"""Grade the population artifact in the supplied testbed directory."""

import sys

from artifacts import main

if __name__ == "__main__":
    main("population", sys.argv[1])
