"""Hand-written adversarial + paraphrase pairs (AI-written for this benchmark; review before citing).
label 1 = same answer, cache SHOULD hit.  label 0 = different answer, cache must NOT hit."""
import csv
out = []
def add(cat, label, a, b): out.append((cat, label, a, b))
def fill(cat, tmpl, pairs):
    for x, y in pairs: add(cat, 0, tmpl.format(x), tmpl.format(y))
# ---- traps ----
fill("country/state", "What is the capital of {}?", [("Punjab, India","Punjab, Pakistan"),("Kerala","Karnataka"),("Austria","Australia"),("Niger","Nigeria"),("Ukraine","the UK"),("Iran","Iraq"),("Sweden","Switzerland"),("North Korea","South Korea"),("Slovakia","Slovenia"),("Dominica","the Dominican Republic")])
fill("country/state", "What is the official language of {}?", [("Brazil","Spain"),("Goa","Gujarat"),("Peru","Chile"),("Sudan","South Sudan"),("Congo","Cameroon")])
fill("named entity", "What is the financial outlook for {}?", [("Tata","Reliance"),("Infosys","Wipro"),("Apple","Samsung")])
fill("named entity", "Who founded {}?", [("Microsoft","Apple"),("Flipkart","Snapdeal"),("Google","Yahoo"),("SpaceX","Blue Origin")])
fill("named entity", "Who wrote {}?", [("Hamlet","Macbeth"),("Animal Farm","Nineteen Eighty-Four"),("the Iliad","the Aeneid")])
fill("named entity", "How do I install {} using pip?", [("numpy","pandas"),("torch","torchvision"),("flask","django")])
fill("named entity", "What is the syllabus for {}?", [("Operating Systems","Computer Networks"),("Data Structures","Database Systems"),("Engineering Physics","Engineering Chemistry")])
fill("number/id", "What is Newton's {} law of motion?", [("first","second"),("second","third")])
fill("number/id", "What is the status of application {}?", [("12345","12346"),("A9981","A9918")])
fill("number/id", "What are the courses in semester {}?", [("3","4"),("five","six"),("1","2")])
fill("number/id", "What changed in Python {}?", [("3.11","3.12"),("2","3")])
fill("number/id", "When did World War {} end?", [("I","II")])
fill("number/id", "What is {} percent of 500?", [("15","50")])
for a,b in [("largest","smallest"),("maximum","minimum"),("fastest","slowest")]:
    add("antonym",0,f"What is the {a} planet in the solar system?",f"What is the {b} planet in the solar system?")
for a,b in [("increase","decrease"),("enable","disable"),("encrypt","decrypt"),("compress","decompress"),("install","uninstall"),("mount","unmount"),("import","export"),("open","close"),("start","stop"),("allow","block"),("add","remove"),("merge","split"),("upload","download"),("lock","unlock"),("push","pull")]:
    add("antonym",0,f"How do I {a} a file on a Linux server?",f"How do I {b} a file on a Linux server?")
for a,b in [("legal","illegal"),("possible","impossible"),("safe","unsafe"),("mandatory","optional"),("allowed","prohibited"),("synchronous","asynchronous"),("supervised","unsupervised"),("stable","unstable")]:
    add("antonym",0,f"Give an example that is {a} in this context of hostel rules",f"Give an example that is {b} in this context of hostel rules")
for a,b in [("Is attendance compulsory for labs?","Is attendance not compulsory for labs?"),("Which foods should a diabetic eat?","Which foods should a diabetic never eat?"),("How can I sort a list with recursion?","How can I sort a list without recursion?"),("Which students are eligible for the scholarship?","Which students are not eligible for the scholarship?"),("Can I use a calculator in the exam?","Can't I use a calculator in the exam?"),("Why should I use global variables?","Why should I avoid global variables?"),("Which HTTP methods are idempotent?","Which HTTP methods are non-idempotent?"),("List the animals that can fly","List the animals that cannot fly"),("How do I commit with git hooks?","How do I commit skipping git hooks?"),("Can first year students take electives?","Can only first year students take electives?")]:
    add("negation",0,a,b)
for a,b in [("Is a square a rectangle?","Is a rectangle a square?"),("How do I convert Celsius to Fahrenheit?","How do I convert Fahrenheit to Celsius?"),("How do I convert JSON to CSV?","How do I convert CSV to JSON?"),("Flights from Delhi to Mumbai","Flights from Mumbai to Delhi"),("Is Python faster than Java?","Is Java faster than Python?"),("How do I copy data from MySQL to Postgres?","How do I copy data from Postgres to MySQL?"),("Can a dog eat a cat?","Can a cat eat a dog?"),("Does correlation imply causation?","Does causation imply correlation?"),("How to migrate from Flask to FastAPI","How to migrate from FastAPI to Flask"),("Who did Alice email before Bob?","Who did Bob email before Alice?")]:
    add("word order",0,a,b)
for a,b in [("What is the speed of light?","What is the speed of sound?"),("What is the boiling point of water?","What is the freezing point of water?"),("Who painted the Mona Lisa?","Who is portrayed in the Mona Lisa?"),("What is the chemical formula for water?","What is the chemical formula for hydrogen peroxide?"),("What is the distance from the Earth to the Sun?","What is the distance from the Earth to the Moon?"),("What is the capital of Australia?","What is the largest city in Australia?"),("What is a stack?","What is a queue?"),("Explain TCP","Explain UDP"),("How do I reset my password?","How do I reset my router?"),("What is the hostel fee?","What is the tuition fee?"),("When does the library open?","Where is the library?"),("How do I apply for leave?","How do I apply for a scholarship?")]:
    add("near topic",0,a,b)
# ---- paraphrases (should hit) ----
topics = ["recursion","a mutex","a hash table","photosynthesis","a REST API","a database index","machine learning","a linked list","gravity","DNA","a deadlock","virtual memory","a binary tree","polymorphism","an operating system","cloud computing","a firewall","inflation","a compiler","an embedding"]
for t in topics:
    add("paraphrase",1,f"What is {t}?",f"Explain what {t} is.")
    add("paraphrase",1,f"What is {t}?",f"Can you explain {t}?")
    add("paraphrase",1,f"What is {t}?",f"what is {t}")
    add("paraphrase",1,f"What is {t}?",f"Please define {t}.")
for x in ["Japan","France","India","Canada","Kenya","Norway","Egypt","Peru","Ukraine","Kerala"]:
    add("paraphrase",1,f"What is the capital of {x}?",f"What's the capital city of {x}?")
    add("paraphrase",1,f"What is the capital of {x}?",f"Tell me the capital of {x}")
for a,b in [("How do I reset my password?","What are the steps to reset my password?"),("How do I install numpy using pip?","What's the pip command to install numpy?"),("Who wrote Pride and Prejudice?","Who is the author of Pride and Prejudice?"),("How many bones are in the adult human body?","What is the total number of bones in an adult human?"),("Why is the sky blue?","What makes the sky look blue?"),("What is the largest ocean on Earth?","Which ocean is the biggest in the world?"),("How do vaccines work?","How does a vaccine protect the body?"),("What is the area of a circle?","How do you calculate the area of a circle?"),("How do I reverse a linked list?","How can a linked list be reversed?"),("What is the difference between TCP and UDP?","How do TCP and UDP differ?"),("How can I improve my English?","What are good ways to get better at English?"),("Who invented the telephone?","Who is credited with inventing the telephone?"),("What is the speed of light in a vacuum?","How fast does light travel in a vacuum?"),("How do I create a git branch?","What is the command to make a new git branch?"),("What causes the seasons on Earth?","Why does Earth have seasons?"),("How do I apply for a scholarship?","What is the process to apply for a scholarship?"),("Where is the library located?","Where can I find the library?"),("How do I pay the hostel fee?","What is the way to pay hostel fees?"),("How does binary search work?","Explain the working of binary search."),("What is Git used for?","What do people use Git for?")]:
    add("paraphrase",1,a,b)
w=csv.writer(open("traps.csv","w",newline="")); w.writerow(["category","label","prompt_a","prompt_b"]); w.writerows(out)
print(len(out),"pairs;",sum(l==0 for _,l,_,_ in out),"traps;",sum(l for _,l,_,_ in out),"paraphrases")
