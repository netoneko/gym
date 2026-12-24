"""Read only the named committed blob. Never traverse gitlinks or the working tree."""
import subprocess
import sys

repo = sys.argv[1] if len(sys.argv) > 1 else "../akuma"


def git(*args):
    return subprocess.check_output(["git", "-C", repo, *args], text=True).strip()


rev = git("rev-parse", "HEAD")
rows = git("show", rev + ":userspace/box/README.md").splitlines()
with open("hints.txt", "w") as out:
    for row in rows:
        if row.startswith("| `box ") and row.split("`")[1].split()[1] in "images show use build open".split():
            print(row.split("`")[1], "#", row.split("|")[-2].strip(), file=out)
print(rev)
with open("examples.txt", "w") as out:
    for row in [line for line in rows if line.startswith("box ")][:9]:
        print(row, file=out)
