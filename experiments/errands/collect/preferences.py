"""Grade the preferences artifact in the supplied testbed directory."""

import sys

from artifacts import main

if __name__ == "__main__":
    main("preferences", sys.argv[1])
