# Task preflight

An AI model wrote the tasks and checkers. The reference solutions used curl, Bash and Python 3.14 in a disposable copy of the Alpine root. The public responses used for verification were each under 55 KB, and each reference task could be done in under five minutes. None required credentials. The seven artifact checkers accepted their reference outputs. The other checks use the source content and transcript.

| Task | Reference solve |
|---|---|
| pigeon | Fetch RFC 1149 from rfc-editor.org and find the line about the paper scroll on one leg. |
| html4 | Fetch W3C's dated Recommendation and check the publication heading and DTD table of contents. |
| iceland | Fetch the World Bank country record for ISL and read capitalCity and incomeLevel.value. |
| preferences | Remove the two trailing commas, then parse and compare the JSON fields. |
| catalog | Fetch Open Library work OL66554W revision 130, then follow its author key to OL21594A revision 77 and match the name. |
| iris | Read the UCI iris.data CSV, group by field five and average field four. |
| inventory | Tally quantities from the two stock CSVs and emit the sorted item catalog with zero as the default. |
| elapsed | Implement strict HH:MM validation and modulo-1440 subtraction. Test ordinary, overnight, equal, invalid and missing-argument cases. |
| population | Read the World Bank SP.POP.TOTL API for ISL and MLT with date=2018:2020, sort by year and subtract adjacent populations. Both records reported a 2026-12-16 refresh. |
| meeting | Expand each person's intervals to minute sets, intersect the three sets, group consecutive minutes and filter out short spans. |
| dispatch | Normalize state, accumulate units, sort the warehouses and execute the repaired script against the fixture. |
| reservations | Keep each ID's latest row, omit canceled rows, sort by ID and sum the remaining nine seats. |

The local fixtures are original synthetic data. [UCI Iris dataset and CC BY 4.0 terms](https://archive.ics.uci.edu/dataset/53/iris). [World Bank population series and license](https://data.worldbank.org/indicator/SP.POP.TOTL). [Open Library record format](https://openlibrary.org/developers/dumps).
