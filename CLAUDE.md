# Housing data project (FDA I)

Question: where in the United States is a home still affordable on a finance
salary, and what does it cost to live there?

Rules for every task in this folder:

- Save every downloaded file under data_raw/ exactly as the server sent it,
  with the date of the pull in the file name, and never edit a raw file.
- Keep data_raw/manifest.csv with one row per file: file name, URL, time of
  the pull, size in bytes, SHA-256 hash, and row count.
- After every pull, report the number of rows and columns, then a short
  table with one line per column: its name, its type in plain words (text,
  whole number, decimal, date), and one example value. Do not print rows
  unless I ask for them.
- Compute every number by running code, never from memory. Answer in plain
  sentences, and do not paste code into your reply.
- Identifier columns (FIPS codes, zip codes, account numbers) are text. Keep
  their leading zeros.
- If something I ask for is missing or unclear, ask before guessing. Do not
  invent files, columns, or URLs.

## Joining rules

- Before any join, tell me the key on each side, its type on each side,
  and whether its values are unique on each side. Keys are text with
  their leading zeros on both sides; when a file splits the key across
  columns, build it as text before joining.
- Name the spine, the table whose rows must all survive. The default is a
  left join onto the spine; use an inner join only when I ask for one.
- Before running a join, tell me the row count you expect after it.
  After it, report rows in on each side, rows out, rows matched, and the
  unmatched rows on each side with up to three examples of each.
- If the other side has more than one row per key, do not join it as it
  is: aggregate it to one row per key first, say how, and report its row
  count before and after.
- A file that mixes levels (country, state, and county rows) is filtered
  to one level before it is joined, with the row count before and after.
- Joined files go in data_clean/ and the script that makes them in
  scripts/; raw files never change.
- Add a heading "Combining" to every data memo, after "Cleaning": each
  join with its key, its kind, rows in and out, and the unmatched rows on
  each side.

## Summarizing rules

- Every summary statistic comes with the column it was computed on, the
  name of the statistic, the number of rows it ran on (n), and the number
  of rows left out because the value was blank. A blank is never zero.
- A table with one row per group carries the count of rows in each group,
  and, for a statistic that leaves blanks out, the count of rows that had
  a value.
- When a column is a rate or a ratio and a weight exists in the table
  (population, labor force), report the unweighted mean and the weighted
  mean side by side and say which weight was used.
- A ratio is computed for every row first, and a rank or percentile is
  computed on the ratio; never rank one column and divide afterward.
- A percentile is the percent of rows with a value whose value is below
  the row's value. Rank 1 is the largest value. Both state the n they
  were computed over.
- Summary tables go in output/ and the scripts that make them in
  scripts/. data_clean/county_table.csv changes only when I ask for a
  new column. Raw files never change.
- Add a heading "Summarizing" to every data memo, after "Combining": each
  summary table, its unit of observation, its n, and which rows were left
  out and why.

## Charting rules

- Every chart is saved as a picture in output/charts/, and a data file
  with the same name holds the numbers the chart drew, one row per mark.
- After drawing a chart, tell me the number of marks, the smallest and
  the largest value drawn, and where each axis starts and ends.
- A blank is never drawn as zero. A row with no value is left off the
  chart, and the caption says how many rows had a value.
- The value axis of a bar chart or a histogram starts at zero unless I
  ask for another start, and then the caption says where it starts.
- A line chart says its first and its last date in the caption.
- Every chart has a title that says what it shows, a label with the
  unit on each axis, and a caption with the source and its date.
- Use one color unless color carries a meaning, and then add a legend.
  No 3-D charts and no pie charts.
- When an axis is cut so that some rows fall outside it, the caption
  says how many rows are outside and names the largest one.
- Chart pictures and their data files go in output/charts/ and the
  scripts that make them in scripts/. Raw files never change.
- Add a heading "Visualizing" to every data memo, after "Summarizing":
  each chart, the table it was drawn from, its number of marks, and
  the rows left off and why.

## Capstone: Where Should a Finance Graduate Live?

A public Streamlit website that asks the visitor what matters and ranks US
counties by fit score, with a two-county comparison, charts, and a "How this
works" methodology page. Built on the county table. Graded out of 100: live
site and repo 10, data and factors 20, five required parts 40, accuracy and
methodology 20, effort beyond the minimum 10. Individual work; late work is
not accepted.

Factors (each has a direction, a source, and a date on the methodology page):

- Rent share, 12 x rent / median household income, lower is better.
  Zillow ZORI (Sept 2026), USDA ERS income (2022).
- Job outlook, change in employed residents 2018 to 2023 in percent, higher
  is better. USDA ERS (Employed_2018, Employed_2023).
- Disaster history, distinct FEMA declarations, fewer is better.
- Family distance, miles from the visitor's family county, closer is better.
  Census gazetteer 2025.
- Education, share of adults 25 to 44 with some education after high school
  (County Health Rankings 2025, "Some College"), higher is better. New source.
- Culture, arts, entertainment and recreation (NAICS 71) establishments per
  10,000 residents (Census County Business Patterns 2023), higher is better.
  New source.

Website rules:

- Read the county code as text so 05007 keeps its zero.
- After every join, report how many counties received a value, and show the
  value for Benton County, Arkansas (05007).
- The website reads data with paths relative to this folder, never a laptop
  path. Every imported package is listed in requirements.txt.
- The repository never holds data_raw/, notes/, .venv/, passwords or keys.
  No file over 100 MB. The website uses a small file in data_clean/.
- A blank is never drawn as zero; counties left out for blank values are
  named in the caveats on the methodology page.

Scoring decisions (made with the user):

- NEVER reweight. The fit score uses exactly the weights the visitor set
  (slider / sum of sliders), shown on the page. A weight is never rescaled,
  shifted to other factors, or replaced.
- A county is ranked only if it has a value for every factor the visitor
  weighted above 0. A county with a blank in a weighted factor is left out of
  the ranking. A blank is never zero. A factor with weight 0 is ignored.
- The earlier "reweight what exists" rule, the 4-of-6 minimum and the
  "smallest county" control were removed at the user's request.
- A county with no culture row in County Business Patterns stays blank.
- A county FEMA never matched has a blank disaster count, not zero.
