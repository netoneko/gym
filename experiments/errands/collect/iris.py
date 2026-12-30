"""Grade the iris artifact in the supplied testbed directory."""

import sys

from artifacts import main

if __name__ == "__main__":
    main("iris", sys.argv[1])
