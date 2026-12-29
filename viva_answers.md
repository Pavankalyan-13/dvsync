# Internship Viva – Sample Answers

Use these as preparation notes. Read them, then practise answering naturally in your own words. Replace anything that does not match what you personally did or can explain.

## 1. Why did you choose this method and not another one?

For the sensor sync project I used SQLite because the service is a local command-line tool and SQLite stores the data in one database file without needing a separate database server. I used HTTP pagination and a saved cursor because the gateway can contain thousands of readings and the network can fail. I used a thread pool across devices because the devices are independent, but I kept requests for one device sequential so its cursor order stays clear. For financial calculations in Task 3 I used `Decimal` rather than `float` because decimal money needs predictable paise rounding.

## 2. How do you know your result is right?

I check the result in more than one way. Unit tests cover important rules such as duplicate prevention, higher and lower revisions, retry delay and excursion boundaries. The integration test starts the local mock gateway and checks that the client stores readings. I also run the supplied database checker, inspect the final per-device reading counts and review `/__stats` to check request budgets. For Task 3 I ran all 54 tests, generated the payment statements and checked the bank file layout. Tests do not replace reviewing the generated output, so I check both.

## 3. What was the hardest problem, and how did you solve it?

The hardest concept in Task 4 was making the cursor and the page readings safe together. If I saved the cursor before saving the readings, a crash could make the next run skip readings. If I saved readings without the cursor, the gateway could send the page again. I solved this by writing both in one SQLite transaction. The primary key prevents a second copy, and the upsert accepts only a strictly higher revision. I also had to separate temporary network failures from permanent HTTP errors so one offline centre did not stop the other centres.

## 4. What would change if the data were ten times bigger, or wrong in some places?

I would keep the page-by-page sync approach so the client does not load a full device history into memory. I would review page size, worker count, SQLite write contention and request budgets using measured runs. I would add more database indexes for the most common reports and consider a managed database only if multiple users or machines needed shared access. For questionable sensor data I would add validation rules, quarantine invalid records without losing the raw response, and create alerts for missing time ranges or impossible sensor values. I would also add backups and a documented retention policy.

## 5. Which part did you do without any help?

A truthful answer should describe the work I personally performed. I set up and opened the projects in VS Code, used PowerShell to run the programs, checked the folder structure, ran the tests, inspected the output files and followed the Git/GitHub steps. I used AI assistance to explain unfamiliar requirements, draft and debug code, and interpret errors. I should be able to explain the main flow, show the test results and make a small code change myself during the viva rather than claiming that every line was written without assistance.

## Task 4 technical check questions

### If I stop `dvsync sync` with Ctrl+C in the middle of a device, what is lost and what is fetched twice?

Pages already committed remain in SQLite, including their saved cursor. If the process stops before the current page transaction commits, neither that page nor its cursor update is stored. The next run asks the gateway for that page again. The upsert and primary key make repeated readings safe.

### The gateway re-sends revision 1 after revision 2 is already stored. What does the database keep?

It keeps revision 2. The SQL update runs only if `excluded.revision > readings.revision`, so the lower revision cannot replace the newer value.

### Why must the excursion report be rebuilt from the whole database?

A late reading can arrive with an old timestamp, and a corrected revision can change the temperature sequence for an earlier period. Both events can create, change or remove an excursion that began before the latest sync. A report based only on new rows would miss that context.

### How many requests does the client send to an offline shed gateway, and how long does it wait?

With `max_attempts = 5`, it makes five attempts in total: one initial request and four retries. With no `Retry-After` header, the waits are approximately 0.5, 1, 2 and 4 seconds plus small random jitter. That is approximately 7.5 to 8.5 seconds of waiting, not including connection time.

### Have I searched the repository and log file for the token?

Before committing, I set the token in a local environment variable and search the project and logs for its value. The local `.ini`, database, WAL files and logs are ignored by Git. The committed client reads the token from `DVSYNC_TOKEN`; the token value is not in the client source or configuration. I must also check `git status` before pushing.

### Could a new team member set up and run the service from the README alone?

The README explains the Python requirement, editable installation, mock server setup, environment variables, commands, status output, excursion report, tests and three-day runbook. A new team member can copy the example INI, set the local token in two terminal windows, start the mock server and run the service without needing a cloud account.
