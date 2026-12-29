# Internship Report – Python Development and Software Projects

## Cover Page

**Student:** Akula Pavan Kalyan Reddy  
**Course:** B.Tech, Computer Science and Engineering  
**College:** Chaitanya Deemed to be University  
**Internship field:** Python Development and Full-Stack Software Development  
**Internship ID:** [Enter the ID shown by your training provider]  
**Roll number:** [Enter your roll number]  
**Internship start date:** [Enter the actual start date]  
**Internship end date:** [Enter the actual end date]  
**Training company/scenario:** Devamalai Small Tea Growers' Co-operative and other fictional practice scenarios provided in the exercises.

> This is a working draft. Replace the bracketed fields, check every project link, and add your own screenshots before submitting it to your college.

## 1. Introduction

This report summarises my practical learning in Python development, full-stack web development and software project work. The exercises gave me small business problems and asked me to turn them into working programs, test the results and document how another person could run the project. The Devamalai co-operative and ElaiLink gateway used in the Python exercises are fictional training scenarios, not real companies or customers. I worked mainly on a Windows laptop with Visual Studio Code, PowerShell, Python, Git and GitHub. I used guided learning and AI assistance to understand unfamiliar code, generate implementation ideas and troubleshoot errors. I then followed the steps in my development environment, ran the programs and tests, inspected the output files and used the test results to decide what still needed attention. The projects below show the progression from simple browser-based applications to Python systems that handle financial calculations and unreliable sensor networks.

## 2. Project: CareerTrack Lite – Job Application Tracker

The problem for this project was that a job seeker can lose track of the companies and roles they have applied for, the date of each application and the current status. I created CareerTrack Lite as a small browser-based application using HTML, CSS and JavaScript. The dashboard displays totals for applications and groups records into Applied, Interview, Selected and Rejected statuses. It includes sample application data, filtering, editing and deleting records, and a CSV export so that the information can be opened in a spreadsheet. The interface was designed to be simple enough for a beginner to understand and use without a backend service.

I used this project to practise page structure, styling, JavaScript event handling and working with arrays of application records. I also published the project using GitHub Pages, which helped me understand the relationship between a source repository and a live website. One limitation of the first version is that it is a lightweight personal tracker rather than a multi-user service with a server-side database and login system. That limitation was useful because it showed me when a frontend-only solution is appropriate and when a larger application needs authentication and persistent server storage. The result was a usable starter project with four clear application statuses and a CSV export feature.

**Work link:** [Add the public CareerTrack Lite GitHub Pages or repository URL].

## 3. Project: CampusConnect – Student and Admin Portal

CampusConnect was a larger web application designed around student and administrator workflows. I worked with a Vite and React frontend, a Node.js and Express backend, and MongoDB Atlas for storing application data. The project includes JWT-based authentication, student and administrator roles, job listings, student applications, application review actions and notifications. The administrator can create or manage opportunities and review applications; a student can browse jobs and submit an application. The project also includes security-related middleware such as Helmet, CORS configuration and rate limiting.

This project helped me understand how a frontend communicates with an API and how a database supports more than one type of user. I worked through the local project structure, environment configuration, database connection, authentication flow and API testing. I tested both student and admin roles, including a sample Frontend Developer Intern listing, the application submission flow, shortlisting and notifications. The API was deployed on Render and the frontend on Vercel. The main difficulty was keeping the frontend, backend, database connection and deployment environment variables consistent. I learned to separate client and server responsibilities, keep environment files out of Git, and test the deployed API health route rather than assuming that a successful local run means the deployed service is ready.

**Work link:** [CampusConnect repository](https://github.com/Pavankalyan-13/CampusConnect).  
**Deployment:** [Add the final Vercel client URL and Render API URL if still active].

## 4. Project: Personal Developer Portfolio

I created a single-page developer portfolio to present my background, skills, projects and contact information to recruiters. The implementation uses HTML, CSS and JavaScript without a frontend framework. The requested design was a dark, glass-style technology theme with responsive sections for the introduction, about information, projects, contact details, social links and a downloadable resume. I also worked on practical quality requirements such as SEO metadata, accessibility labels, responsive layout and validating the page markup.

The portfolio work taught me that a personal website is not only a visual design exercise. Navigation must be clear, content should be readable on different screen sizes, links should have meaningful labels and the page should load without structural markup errors. I corrected a navigation markup issue and reran the validation until the checker showed no errors or warnings. The project gave me a place to organise the work I had completed and made me consider how a recruiter would move from the homepage to an individual project. It also showed me that project descriptions should explain the problem, technologies and result rather than only listing a project name.

**Work link:** [Add the public portfolio URL].

## 5. Project: KL-3 Data Parser

The KL-3 parser exercise introduced me to a Python package that reads export files and turns them into structured output. The supplied project contained a `klparse` package, input exports, a growers data file, tests and output files. I worked with the project structure in Visual Studio Code and used the Python command line to inspect files and run the program. The output folder included separate files for accepted records, broken or rejected records, a JSON Lines collection and a summary. This gave me practice working with CSV and JSON data, reading a package's entry point and understanding how tests and helper scripts support a command-line application.

One practical issue during setup was that the repository had nested folders. At first I ran commands from the outer folder, where the expected output directory was not present. I used the directory listing to identify the actual package folder and then ran the relevant commands from the correct working directory. I learned that a correct command can still fail when the terminal is in the wrong folder. I also learned to inspect the project tree before guessing the name of the main Python file. The exercise improved my ability to navigate an unfamiliar codebase and distinguish the package's source files from generated output and the Python virtual environment.

**Work link:** [KL-3 parser repository](https://github.com/Pavankalyan-13/devamalai-klparse).

## 6. Project: Task 3 – Payment Run with Exact Decimals

Task 3 asked me to complete a payment-processing package for the fictional Devamalai Small Tea Growers' Co-operative. The system calculates payments from leaf weights and quality rates, applies bonuses and deductions, creates individual statements and builds a fixed-width bank upload file. A key lesson was why financial amounts should use Python's `Decimal` type rather than binary floating-point numbers. The implementation uses explicit decimal rounding, handles cycle boundaries, selects rates from the quality chart, recovers deductions in the prescribed order and keeps loan and carry-forward balances.

The completed project includes the `dvpay` package, original tests, additional tests, CSV registers, a JSON summary, individual statements and a comparison command. In my recorded local run, 54 tests passed. The 2026-11-C2 run generated 157 statements and reported total payments of ₹13,77,019.00. The bank file was checked for its fixed-width layout and CRLF line endings. I also compared an original run with a modified copy of the input that changed a rate, a loan instalment and one delivery. The comparison identified three affected growers and showed the changed statement lines. This project taught me that payment software needs exact arithmetic, audit-friendly outputs and tests for edge cases such as a short payment, an invalid bank detail or a cycle boundary.

**Work link:** [Task 3 payment repository](https://github.com/Pavankalyan-13/task3-payment-run-complete). Verify that this link is public and matches the repository you submitted.

## 7. Project: Task 4 – Incremental Sync Service

Task 4 focuses on collecting sensor readings from eight fictional leaf-shed gateways over an unreliable network. The required service, `dvsync`, stores readings in SQLite and must handle at-least-once delivery, duplicate pages, late data and revised sensor readings. The key design rule is that a reading is identified by `(device_id, reading_id)` and a stored row is replaced only when a higher revision arrives. A page's readings and its next cursor must be committed in the same SQLite transaction so that a restart can safely resume from the last committed page.

The implementation includes an installable Python package, INI configuration, a command-line interface, an HTTP client with timeouts and retry/backoff, a thread pool for independent devices, a database layer, sync-run records, status reporting and a full-history heating-excursion report. The mock gateway intentionally creates several failure cases: an unavailable device, temporary 503 and 429 responses, a slow response and an invalid JSON body. The recorded three-day run used 31 requests on day 1, 32 on day 2 and 36 on the first day-3 sync. The first two runs returned exit code 2 because LS07 was offline; the day-3 run returned 0 when that device became available. The database ended with 6,906 unique readings, including 19 higher-revision readings for LS06. The second day-3 sync inserted zero new readings. Fourteen automated tests, including an integration test with a local mock server, passed in the development workspace.

The day-2 report contained excursions for LS02, LS04 and LS06. The day-3 report contained LS02, LS04, LS07 and LS08. The LS06 excursion disappeared after corrected readings arrived; LS07's late historical readings and LS08's new data added other excursions. This taught me why reports based only on newly fetched rows are incomplete: a late record or a correction can change the interpretation of earlier history. Before submitting, I must run the downloaded project locally, verify the output and push the exact version tested to my public repository.

**Work link:** [Add the public Task 4 `dvsync` repository URL after creating and verifying it].

## 8. Ongoing Project: EONITHRA AI

EONITHRA AI is an ongoing personal project to create a multi-feature AI platform with a chat interface and planned image, document, voice and video tools. I set up a Next.js and TypeScript application, connected a database, implemented registration and login flows, added chat history and built initial feature pages. The project helped me practise routing, API routes, environment variables, authentication cookies and database-backed application state. One important decision was to avoid paid API services and focus on available free options. The project is still under development, so I do not present the planned features as finished. My next work is to improve the reliability of each feature, complete testing and document which functions are working in the public demo.

## 8. What I Learned

Across these projects I improved my understanding of Python packages, data structures, file processing, exact decimal arithmetic, SQLite, HTTP requests, retries, API design, authentication, frontend-backend integration, Git and GitHub. I learned to read project instructions before coding, inspect a repository tree, use a virtual environment, keep local secrets out of commits and write tests for normal as well as unusual cases. A particularly useful lesson was that passing tests and checking the generated files are separate responsibilities: tests verify expected behaviours, while output inspection helps confirm that the program creates the deliverables in the correct format. I also learned to treat error messages as evidence. For example, a missing output folder can mean that I am in the wrong directory, and a failed comparison may mean that the second run has not yet been generated rather than that the comparison algorithm is broken.

## 9. Connection to My Computer Science Course

The work connects to programming fundamentals through Python functions, loops, data structures and modular code. Database Management Systems concepts were used when designing SQLite tables, primary keys, transactions and revision-aware updates. Computer Networks concepts appeared in HTTP requests, authentication headers, timeouts, retries and client-server communication. Software Engineering was practised through requirements analysis, modular design, automated testing, version control and documentation. These projects helped me connect classroom topics with working software and observable output.

## 10. Use of AI Assistance and Personal Contribution

I used AI assistance as a learning and development aid to explain unfamiliar instructions, suggest code structure, draft implementation examples and help interpret errors. I did not treat generated code as proof that a task was complete. My contribution included setting up the projects in VS Code, running commands, reading terminal output, checking test results, inspecting generated files and deciding when to move to the next stage. For the Task 4 package in particular, I must reproduce the commands on my own computer and verify the same results before presenting it as my completed local work. In my viva I should be ready to explain each module and the test cases in my own words.

## 11. Conclusion

These projects have helped me move from small browser-based applications towards larger systems with databases, APIs, automated tests and operational concerns. I learned that a working application needs more than code: it also needs clear setup instructions, safe configuration, meaningful tests and outputs that can be checked. If I repeat the work, I would plan the module boundaries and test cases earlier, keep a shorter development log and make more small commits while implementing each feature. My next learning goals are to improve Python testing, database design, API security and deployment practices, and to explain my code confidently without relying on notes.

## 12. Attachments to Add

- Internship completion certificate, when issued.
- College internship form/report, if required.
- Screenshots of the running applications and final test results.
- Public repository links checked in an incognito/private browser window.
