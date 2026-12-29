# Start here: Task 4, Incremental Sync Service

This is all you need for your certificate. `README.md` describes the full version. It is optional, for those who want to do more.

## Steps

1. **Meet the readings.** Each file in mock_gateway/data has readings of one machine: time (ts), temperature (temp_c), and a revision number when a reading was corrected later.
2. **Read one day.** Write a Python function that reads one file and gives back only the rows with visible_day equal to 1.
3. **Save to a database.** Create a SQLite table. The reading_id must be unique. Save the rows of day 1.
4. **Run it twice.** Run the program again. The number of rows must not grow. Use INSERT OR IGNORE, or ON CONFLICT.
5. **Take the correction.** Now load day 2. If a reading comes again with a higher revision, the new value must replace the old one.
6. **Do all machines.** Use a loop for all files. Print for each machine: new, corrected and unchanged rows.
7. **Find hot moments.** Print the readings where temp_c is unusually high. Say which limit you chose and why.
8. **Test and explain.** Write three tests with assert: no doubles, a correction wins, an old revision does not win. Then explain your program in 8 to 12 sentences.

## What you submit

- One public GitHub link with the code, the tests and a README with your explanation

Write this title at the top of your work: **Task 4: Incremental Sync Service**

Paste one link that opens without signing in into Task 4 on your Torodo dashboard. More links go into the note for your reviewer.

## What your reviewer looks for

- Running it twice gives no double rows.
- A higher revision replaces the old value.
- Three tests run without an error.
- The README says how to start it.
