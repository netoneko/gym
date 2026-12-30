"""Grade the dispatch artifact in the supplied testbed directory."""

import sys

from artifacts import main

if __name__ == "__main__":
    main("dispatch", sys.argv[1])
