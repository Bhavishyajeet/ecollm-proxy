"""Synthetic intents (AI-written). One line = one intent, '|' separates phrasings of the same question."""
FAQ = """What is the attendance requirement?|How much attendance do I need?|Minimum attendance percentage required|What attendance must students maintain?
How do I apply for a hostel room?|What is the process to get a hostel room?|Where do I apply for hostel accommodation?|How can I get a room in the hostel?
How do I pay the semester fee?|What is the way to pay semester fees?|Where can I pay my semester fee?|Steps to pay the semester fee
When does the library open?|What time does the library open?|Library opening time|At what time can I enter the library?
How do I get a duplicate ID card?|I lost my ID card, what should I do?|Process for reissuing a student ID card|How can I replace my ID card?
How is CGPA calculated?|How do you compute CGPA?|What is the formula for CGPA?|Explain the CGPA calculation
How do I register for elective courses?|What is the process for elective registration?|Where do I choose my electives?|How can I enrol in an elective?
How can I get a bonafide certificate?|How do I apply for a bonafide certificate?|Where do I get a bonafide certificate?|Process to obtain a bonafide certificate
What happens if I fail a course?|What if I don't pass a subject?|Rules for a failed course|What should I do after failing a course?
How do I apply for a scholarship?|What is the scholarship application process?|Where can I apply for scholarships?|Steps for applying to a scholarship
How do I connect to the campus wifi?|What are the steps to use college wifi?|How can I get on the campus network?|Campus wifi setup instructions
Can I change my branch after first year?|Is branch change allowed after the first year?|How do I switch branches after year one?|Rules for changing branch
How do I apply for medical leave?|What is the procedure for medical leave?|How can I take leave for illness?|Medical leave application process
How do I check my exam results?|Where can I see my results?|How can I view my marks?|Where are exam results published?
What is the grading system?|How are grades awarded?|Explain the grading scheme|What do the letter grades mean?
How do I contact the warden?|How can I reach the hostel warden?|Warden contact details|Who do I call for the hostel warden?
What documents are needed for admission?|Which papers do I need to take admission?|Admission document checklist|What should I bring for admission?
How do I apply for re-evaluation?|Can I get my answer sheet rechecked?|What is the re-evaluation process?|How to request rechecking of a paper
Where is the medical centre?|Where can I find the health centre?|Location of the campus dispensary|Where do I go if I feel sick on campus?
How do I join a student club?|How can I become a club member?|What is the process to join a society?|How to sign up for college clubs
What is the mess menu?|What food does the mess serve?|Where can I see the mess menu?|What do we get to eat in the mess?
How do I get a no dues certificate?|What is the no dues process?|Steps for no dues clearance|How can I clear my dues and get the certificate?
What is the anti ragging policy?|What are the rules against ragging?|How does the college handle ragging?|Explain the anti-ragging rules
How do I register for a backlog exam?|What is the process for backlog exam registration?|How can I reappear in a failed exam?|Supplementary exam registration steps
How do I get my transcript?|How can I request an official transcript?|Where do I apply for transcripts?|Transcript application process
Are mobile phones allowed in exams?|Can I carry my phone into the exam hall?|Is a mobile permitted during exams?|What is the phone rule for exams?
How do I apply for an internship NOC?|How can I get an NOC for an internship?|Process for internship no objection certificate|Where do I request an internship NOC?
How many credits do I need to graduate?|What is the credit requirement for the degree?|Total credits needed to pass out|Minimum credits to earn the B.Tech degree
How do I report a problem in my hostel room?|Where do I complain about room maintenance?|How can I get my hostel fan repaired?|Hostel maintenance complaint process
How do I get a library card?|How can I borrow books from the library?|Process to register at the library|What do I need to issue a library book?"""
DOCS = """How do I install the SDK?|What is the command to install the SDK?|SDK installation steps|How can I set up the SDK?
How do I authenticate API requests?|How do I send my API key?|What header carries the API key?|API authentication method
What is the rate limit?|How many requests per minute are allowed?|What are the API request limits?|How fast can I call the API?
How do I handle a 429 error?|What should my code do on rate limit errors?|Retrying after a 429 response|Fix for too many requests error
How do I paginate results?|How does pagination work?|Fetching the next page of results|How can I list items page by page?
How do I upload a file?|What is the file upload endpoint?|Sending a file to the API|How can I attach a document?
How do I delete a record?|What is the delete endpoint?|Removing a record through the API|How can I erase an entry?
How do I create a webhook?|How can I subscribe to events with webhooks?|Webhook setup guide|Registering a webhook URL
How do I verify webhook signatures?|How can I check a webhook is genuine?|Validating the webhook signature header|Webhook signature verification steps
How do I set a request timeout?|How can I change the client timeout?|Configuring timeouts in the client|Where do I set how long a request waits?
How do I enable debug logging?|How can I turn on verbose logs?|Seeing debug output from the client|Logging configuration for debugging
How do I use async requests?|Does the SDK support asyncio?|Calling the API asynchronously|How can I await API calls?
How do I stream responses?|How can I receive output incrementally?|Enabling streaming mode|Reading a streamed response
How do I rotate an API key?|How can I replace a leaked key?|Steps for API key rotation|Generating a new key and revoking the old one
What does error 401 mean?|Why am I getting unauthorized?|Meaning of a 401 response|How do I fix a 401 error?
What does error 500 mean?|Why do I get an internal server error?|Meaning of a 500 response|What should I do on a 500 error?
How do I filter search results?|How can I narrow a query with filters?|Filtering items in a list request|Using filter parameters
How do I sort results?|How can I order the returned items?|Sorting a list request|Using the sort parameter
How do I run the tests locally?|What command runs the test suite?|Local testing instructions|How can I execute the tests?
How do I deploy with Docker?|How can I run it in a container?|Docker deployment steps|Building the Docker image
How do I configure environment variables?|Where do I put configuration values?|Setting up the env file|Which environment variables are needed?
How do I upgrade to the latest major version?|What is the migration guide?|Moving from the old major version|Upgrading the library
How do I cancel a running job?|How can I stop a background task?|Job cancellation endpoint|Aborting a job in progress
How do I check job status?|How can I see if my job finished?|Polling a background job|Getting the state of a job
How do I send batch requests?|How can I submit many items at once?|Batch endpoint usage|Bulk processing through the API
How do I set custom headers?|How can I add my own HTTP header?|Passing extra headers|Custom header configuration
How do I use a proxy?|How can I route requests through a proxy server?|Proxy configuration|Setting an HTTP proxy for the client
What is the maximum payload size?|How large can a request body be?|Request size limit|Largest upload allowed per request
How do I create a new project?|What is the way to start a project?|Project creation steps|Setting up a fresh project
How do I invite a team member?|How can I add a collaborator?|Adding users to my team|Sending a team invitation"""
