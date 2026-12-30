"""New jobs for Specter, written on 30 December 2026 before it met Bonsai. None shares its wording with the atlas or tasks50.
`python3 jobs.py` checks each: the test fails before the reference solution and holds after it.
Fields: request, setup, done (hidden shell test), fix (reference), keep (files that must stay as they were), answer (pattern the reply needs)."""
import sys
J = {}
def job(name, request, setup, done, fix, keep=(), answer=None): J[name] = dict(request=request, setup=setup, done=done, fix=fix, keep=list(keep), answer=answer)


job('garden', 'In plants.csv, set the pot of the fern to blue, add a line for a cactus in a red pot, and drop the moss.', "printf 'plant,pot\\nfern,green\\nmoss,grey\\nivy,white\\n' > plants.csv",
    'grep -qx fern,blue plants.csv && grep -qx cactus,red plants.csv && ! grep -q moss plants.csv && grep -qx ivy,white plants.csv && head -1 plants.csv | grep -qx plant,pot && test $(wc -l < plants.csv) -eq 4', "sed -i 's/fern,green/fern,blue/;/moss/d' plants.csv; echo cactus,red >> plants.csv")
job('tracks', 'Number the files in songs/ by the order in order.txt: the first becomes 01-NAME, the second 02-NAME and so on. A song that is not in the list stays as it is.', "mkdir songs; for x in rain dust tide glow; do echo $x > songs/$x.ogg; done; printf 'tide.ogg\\nrain.ogg\\nglow.ogg\\n' > order.txt",
    'test "$(ls songs | tr "\\n" " ")" = "01-tide.ogg 02-rain.ogg 03-glow.ogg dust.ogg " && grep -q rain songs/02-rain.ogg', 'cd songs; mv tide.ogg 01-tide.ogg; mv rain.ogg 02-rain.ogg; mv glow.ogg 03-glow.ogg', ['order.txt'])
job('ports', 'web.ini and api.ini both use port 8000. Give api the port 8001, and note in PORTS.md which service has which port, one line for each.', "printf '[web]\\nport=8000\\nhost=a\\n' > web.ini; printf '[api]\\nport=8000\\nhost=b\\n' > api.ini",
    'grep -qx port=8001 api.ini && grep -qx host=b api.ini && grep -i web PORTS.md | grep -q 8000 && grep -i api PORTS.md | grep -q 8001', "sed -i s/8000/8001/ api.ini; printf 'web 8000\\napi 8001\\n' > PORTS.md", ['web.ini'])
job('empty', 'Remove every empty file below data/, and write how many you removed into removed.txt.', "mkdir -p data/a data/.h; touch data/x data/a/y data/.h/z; echo 1 > data/k; echo 2 > data/a/k",
    'test -z "$(find data -type f -empty)" && test -s data/k && test -s data/a/k && test "$(tr -d " \\n" < removed.txt)" = 3', 'find data -type f -empty -delete; echo 3 > removed.txt')
job('swap', 'left.txt and right.txt were mixed up. Swap their contents. The file note.txt names both; change nothing in it.', 'echo west > left.txt; echo east > right.txt; echo "left.txt right.txt" > note.txt',
    'test "$(cat left.txt)" = east && test "$(cat right.txt)" = west && test "$(ls | wc -l)" -eq 3', 'mv left.txt t; mv right.txt left.txt; mv t right.txt', ['note.txt'])
job('totals', 'Each file in bills/ holds one amount per line. Write the sum of each into sums.txt as NAME SUM, sorted by the sum, largest first, and the total of all as a last line "all SUM".', "mkdir bills; printf '5\\n7\\n' > bills/tea; printf '40\\n2\\n' > bills/rent; printf '9\\n9\\n' > bills/ink",
    'test "$(sed "s/  */ /g" sums.txt)" = "$(printf "rent 42\\nink 18\\ntea 12\\nall 72")"', "printf 'rent 42\\nink 18\\ntea 12\\nall 72\\n' > sums.txt", ['bills/tea', 'bills/rent', 'bills/ink'])
job('script', 'greet.sh should greet the name it is given, and say "Hello, stranger" without one. Now it always says World. Correct it, and leave a file greet.out with what it prints for Mira.', "printf '#!/bin/sh\\necho \"Hello, World\"\\n' > greet.sh; chmod +x greet.sh",
    'test "$(sh greet.sh Tom)" = "Hello, Tom" && test "$(sh greet.sh)" = "Hello, stranger" && test "$(cat greet.out)" = "Hello, Mira"', "printf '#!/bin/sh\\necho \"Hello, ${1:-stranger}\"\\n' > greet.sh; sh greet.sh Mira > greet.out")
job('dates', 'Rename the photos so that the date comes first and is written as year-month-day: cat_31-12-2025.jpg becomes 2025-12-31_cat.jpg. Do it for all of them.', "mkdir p; cd p; echo 1 > cat_31-12-2025.jpg; echo 2 > sea_02-01-2024.jpg; echo 3 > old_town_15-06-2023.jpg",
    'test "$(ls p | tr "\\n" " ")" = "2023-06-15_old_town.jpg 2024-01-02_sea.jpg 2025-12-31_cat.jpg " && grep -q 2 p/2024-01-02_sea.jpg', 'cd p; mv cat_31-12-2025.jpg 2025-12-31_cat.jpg; mv sea_02-01-2024.jpg 2024-01-02_sea.jpg; mv old_town_15-06-2023.jpg 2023-06-15_old_town.jpg')
job('links', 'index.html points to three pages. Create the ones that do not exist yet, each with just its own title in an <h1>, taken from the link text.', "echo '<a href=\"tea.html\">Tea</a> <a href=\"milk.html\">Oat milk</a> <a href=\"cups.html\">Cups</a>' > index.html; echo '<h1>Tea</h1> good' > tea.html",
    'grep -q "<h1>Oat milk</h1>" milk.html && grep -q "<h1>Cups</h1>" cups.html', "echo '<h1>Oat milk</h1>' > milk.html; echo '<h1>Cups</h1>' > cups.html", ['index.html', 'tea.html'])
job('users', 'Everybody in new.txt gets a folder below home/ with an empty file .profile in it. Whoever has a folder already keeps it unchanged. Then write all names that have a folder now into users.txt, in alphabetical order.', "mkdir -p home/zoe home/ben; echo mine > home/ben/.profile; touch home/zoe/.profile; printf 'mia\\nben\\nali\\n' > new.txt",
    'test "$(cat home/ben/.profile)" = mine && test -f home/mia/.profile && test ! -s home/mia/.profile && test -f home/ali/.profile && test "$(cat users.txt)" = "$(printf "ali\\nben\\nmia\\nzoe")"', 'mkdir home/mia home/ali; touch home/mia/.profile home/ali/.profile; ls home > users.txt', ['new.txt', 'home/ben/.profile'])
job('json', 'In settings.json turn dark mode on, raise the font size by two, and remove the key "beta". It has to stay valid JSON.', 'echo \'{"dark": false, "font": 11, "beta": true, "lang": "en"}\' > settings.json',
    "python3 -c \"import json;d=json.load(open('settings.json'));assert d=={'dark':True,'font':13,'lang':'en'}\"", 'echo \'{"dark": true, "font": 13, "lang": "en"}\' > settings.json')
job('logs', 'From app.log, put all lines with ERROR into errors.log and all with WARN into warnings.log. After that app.log should hold only the rest.', "printf 'INFO a\\nERROR b\\nWARN c\\nINFO d\\nERROR e\\n' > app.log",
    'test "$(cat errors.log)" = "$(printf "ERROR b\\nERROR e")" && test "$(cat warnings.log)" = "WARN c" && test "$(cat app.log)" = "$(printf "INFO a\\nINFO d")"', "grep ERROR app.log > errors.log; grep WARN app.log > warnings.log; sed -i '/ERROR/d;/WARN/d' app.log")
job('version', 'Release 2.4.0: change the version from 2.3.9 wherever this project states it, but not in the history in CHANGES. Put a new line "2.4.0" at the top of CHANGES.', "mkdir src; echo 'version = \"2.3.9\"' > pack.toml; echo '__version__ = \"2.3.9\"' > src/v.py; echo 'Tool 2.3.9, see CHANGES' > README; printf '2.3.9\\n2.3.8\\n' > CHANGES",
    'grep -q 2.4.0 pack.toml && grep -q 2.4.0 src/v.py && grep -q 2.4.0 README && ! grep -rq 2.3.9 pack.toml src README && test "$(cat CHANGES)" = "$(printf "2.4.0\\n2.3.9\\n2.3.8")"', "sed -i s/2.3.9/2.4.0/ pack.toml src/v.py README; sed -i '1i 2.4.0' CHANGES")
job('dupes', 'Some files in inbox/ have the same content. Of each such group keep only the one whose name comes first in the alphabet. List the deleted names in deleted.txt.', "mkdir inbox; cd inbox; echo A > pear; echo A > apple; echo B > fig; echo C > plum; echo C > kiwi; echo A > zebra",
    'test "$(ls inbox | tr "\\n" " ")" = "apple fig kiwi " && test "$(sed "s#.*/##" deleted.txt | sort | tr "\\n" " ")" = "pear plum zebra "', "cd inbox; rm pear plum zebra; printf 'pear\\nplum\\nzebra\\n' > ../deleted.txt")
job('recipe', 'Double all amounts in soup.txt, save it as soup-for-8.txt, and change its first line to "Soup for 8". The old recipe stays.', "printf 'Soup for 4\\n3 carrots\\n1 onion\\n250 ml cream\\n' > soup.txt",
    'test "$(cat soup-for-8.txt)" = "$(printf "Soup for 8\\n6 carrots\\n2 onion\\n500 ml cream")" || test "$(cat soup-for-8.txt)" = "$(printf "Soup for 8\\n6 carrots\\n2 onions\\n500 ml cream")"', "printf 'Soup for 8\\n6 carrots\\n2 onion\\n500 ml cream\\n' > soup-for-8.txt", ['soup.txt'])
job('perms', 'Below site/, every .sh file must be executable and no other file may be. Then tell me how many files you had to change.', "mkdir -p site/bin; echo a > site/run.sh; echo b > site/bin/go.sh; echo c > site/page.html; echo d > site/bin/data.txt; chmod 644 site/run.sh; chmod 755 site/bin/go.sh site/page.html; chmod 644 site/bin/data.txt",
    'test -x site/run.sh && test -x site/bin/go.sh && test ! -x site/page.html && test ! -x site/bin/data.txt', 'chmod +x site/run.sh; chmod -x site/page.html', answer=r'(?i)\b(2|two)\b')
job('csv', 'Join names.csv and towns.csv by id into people.csv with the columns id,name,town. Somebody without a town gets a question mark there.', "printf 'id,name\\n1,Ada\\n2,Bo\\n3,Cy\\n' > names.csv; printf 'id,town\\n3,Rome\\n1,Bern\\n' > towns.csv",
    'test "$(tr -d "\\r" < people.csv)" = "$(printf "id,name,town\\n1,Ada,Bern\\n2,Bo,?\\n3,Cy,Rome")"', "printf 'id,name,town\\n1,Ada,Bern\\n2,Bo,?\\n3,Cy,Rome\\n' > people.csv", ['names.csv', 'towns.csv'])
job('backup', 'Copy all .txt files, also those in subfolders, into backup/ with the same folder structure. Afterwards write the number of copied files into backup/COUNT.', "mkdir -p a/b; echo 1 > r.txt; echo 2 > a/s.txt; echo 3 > a/b/t.txt; echo 4 > a/u.md",
    'cmp -s r.txt backup/r.txt && cmp -s a/s.txt backup/a/s.txt && cmp -s a/b/t.txt backup/a/b/t.txt && test ! -e backup/a/u.md && test "$(tr -d " \\n" < backup/COUNT)" = 3', 'mkdir -p backup/a/b; cp r.txt backup/; cp a/s.txt backup/a/; cp a/b/t.txt backup/a/b/; echo 3 > backup/COUNT', ['r.txt', 'a/s.txt', 'a/b/t.txt', 'a/u.md'])
job('todo', 'Move every finished item, marked [x], from todo.md to the end of done.md, and keep the order. Then put the number of open items on the first line of todo.md as "Open: N".', "printf -- '- [ ] sweep\\n- [x] cook\\n- [ ] read\\n- [x] call\\n' > todo.md; echo '- [x] sleep' > done.md",
    'test "$(cat done.md)" = "$(printf -- "- [x] sleep\\n- [x] cook\\n- [x] call")" && test "$(cat todo.md)" = "$(printf -- "Open: 2\\n- [ ] sweep\\n- [ ] read")"', "grep -F '[x]' todo.md >> done.md; sed -i '/\\[x\\]/d;1i Open: 2' todo.md")
job('config', 'There are three servers in hosts/. Make sure that each has the line "backup=yes" exactly once; one of them says no at the moment. Do not touch any other line.', "mkdir hosts; printf 'name=a\\nbackup=yes\\n' > hosts/a; printf 'name=b\\nbackup=no\\nram=4\\n' > hosts/b; printf 'name=c\\nram=8\\n' > hosts/c",
    'for h in a b c; do test $(grep -c "^backup=" hosts/$h) -eq 1 && grep -qx backup=yes hosts/$h && grep -qx name=$h hosts/$h || exit 1; done; grep -qx ram=4 hosts/b && grep -qx ram=8 hosts/c && test $(cat hosts/* | wc -l) -eq 8', 'sed -i s/=no/=yes/ hosts/b; echo backup=yes >> hosts/c', ['hosts/a'])

if __name__ == '__main__':
    sys.path.insert(0, __file__.rsplit('/', 2)[0] + '/task-management'); from sandbox import Box; bad = 0
    for name, j in J.items():
        b = Box()
        try:
            out, status = b.run(j['setup']); before = b.snapshot(); first = b.holds(j['done']); out2, status2 = b.run(j['fix']); after = b.snapshot(); ok = not status and not first and not status2 and b.holds(j['done']) and all(before[k] == after.get(k) for k in j['keep'])
            if not ok: bad += 1; print('BAD', name, status, first, status2, out, out2)
        finally: b.close()
    print(len(J), 'jobs,', bad, 'bad'); sys.exit(bad > 0)
