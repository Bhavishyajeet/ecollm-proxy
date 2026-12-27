import os
"""Router accuracy on a labelled set (AI-written, deliberately mixed phrasing) and false-heavy rate on real Quora questions."""
import re, csv, random, sys, importlib.util
from common import C   # puts the gateway on sys.path
import app.router as R1
HEAVY = """Write a SQL query that returns the top 3 departments by average salary.
Solve 3x^2 - 7x + 2 = 0 and check both roots.
My Flask route returns 500 when I POST JSON, here is the traceback, can you fix it?
Implement an LRU cache in Python with O(1) get and put.
Write a bash script that renames all .txt files to .md in a folder.
Why does my React component re-render on every keystroke? Show the corrected code.
Find the eigenvalues of [[4,1],[2,3]].
Prove that the square root of 2 is irrational.
Write a regex that matches valid IPv4 addresses.
Convert this recursive Fibonacci function to dynamic programming and explain the speedup.
Calculate the probability of exactly 3 heads in 5 fair coin tosses.
Write a Java class for a bank account with deposit and withdraw methods.
Debug: my C++ program segfaults when the vector is empty.
Differentiate f(x) = ln(sin(x^2 + 1)).
Write a JavaScript function that debounces another function.
Explain the time complexity of merge sort and derive it.
Refactor this Python loop into a list comprehension and add type hints.
Solve the system: 2x + 3y = 7 and x - y = 4.
Write a Dockerfile for a FastAPI app with a non-root user.
What is the Big-O of inserting into a balanced binary search tree and why?
Write unit tests with pytest for a function that parses dates.
Compute the determinant of the 3x3 matrix with rows 1 2 3, 0 1 4, 5 6 0.
Create a Python script that reads a CSV and plots a histogram of one column.
Show that the sum of the first n odd numbers is n squared.
Optimise this SQL query that scans 10 million rows.
Write a function to detect a cycle in a linked list.
Integrate x*e^x from 0 to 1.
Implement binary search in Rust.
Write a Python decorator that retries a failing call three times with backoff.
Why is my Git rebase producing conflicts on every commit, and how do I resolve them?
Design a database schema for a library with books, members and loans, and write the CREATE TABLE statements.
Derive the formula for the sum of a geometric series.
Write a TypeScript interface and a function that validates an API response against it.
Given an array of integers, find the longest increasing subsequence and give the code.
What is wrong with this code: for i in range(10) print(i)
Simplify (sin 2x)/(1 + cos 2x) and prove the identity.
Write a thread-safe singleton in Python.
Use the chain rule to find dy/dx for y = (3x^2 + 1)^5.
Write a Python generator that yields primes lazily.
Convert this JSON to a pandas DataFrame and group by city, with code.
Explain step by step how Dijkstra's algorithm picks the next node, with pseudocode.
Calculate the compound interest on 10000 at 8 percent for 5 years compounded quarterly.
Write a Makefile target that builds and tests a Go project.
How do I fix a deadlock between two threads that lock A then B and B then A? Show code.
Write a SQL window function query for a running total per customer.
Solve for x: log base 2 of x plus log base 2 of (x - 2) equals 3.
Write a Node.js Express middleware that rate limits by IP.
Implement quicksort in C.""".split("\n")
LIGHT = """What is the capital of Australia?
Why is the sky blue?
How do I reset my hostel Wi-Fi password?
Who wrote Pride and Prejudice?
What is the difference between weather and climate?
Tell me a fun fact about octopuses.
What is the Matrix movie about?
How do I get a proof of purchase for my laptop warranty?
What time does the library close on Sundays?
Explain photosynthesis in two sentences.
What is the complexity of the plot in Inception?
Can you recommend a good book about habits?
How do I apply for a scholarship?
What does the word ephemeral mean?
Give me three tips for a job interview.
What is inflation?
How many days are there in a leap year?
Translate good morning into French.
What is a healthy breakfast for a student?
Summarise the plot of Romeo and Juliet.
Who is the current prime minister of India?
What is the class schedule for first year students?
Is it safe to eat eggs every day?
What is the dress code for the graduation ceremony?
How do vaccines work?
Suggest a name for my cat.
What is the speed of light?
How do I write a polite email to my professor asking for an extension?
What are the symptoms of the flu?
Why do cats purr?
What is the function of the kidney?
Tell me about the history of the Roman Empire in a few lines.
What is a good gift for my mother's birthday?
How can I improve my English vocabulary?
What causes the seasons on Earth?
What is the meaning of life according to different philosophies?
Recommend a movie for tonight.
Where is the nearest hospital to the college?
How do I stay focused while studying?
Explain what a black hole is.
What is the population of Japan?
How do I cook rice?
Describe the water cycle briefly.
What is the difference between affect and effect?
Write a short birthday message for my friend.
Who painted the Mona Lisa?""".split("\n")
def v2():
    S = [r"```", r"\bdef\s+\w+\(", r"\bclass\s+\w+\s*[\(:{]", r"\bimport\s+\w+", r"\$[^$]+\$", r"\\frac|\\int|\\sum",
         r"\b(integral|derivative|differentiate|integrate|eigen\w*|determinant|theorem|differential equation|big[- ]o|time complexity|algorithm|recursion|recursive)\b",
         r"\b(prove|proof)\b(?! of (purchase|address|identity|age|residence|payment))",
         r"\b(write|implement|debug|fix|refactor|optimi[sz]e|create|convert|design)\b.{0,50}\b(function|class|script|query|program|code|regex|api|schema|dockerfile|makefile|middleware|decorator|generator|unit tests?|interface)\b",
         r"\b(python|java|javascript|typescript|c\+\+|c#|sql|rust|golang|go|bash|react|flask|django|node\.?js|pandas|pytest|docker|git)\b.{0,60}\b(write|implement|debug|fix|error|traceback|bug|code|script|query|crash|conflict)\w*",
         r"\b(traceback|segfault|stack ?trace|exception|compile error)\b",
         r"\bsolve\b.{0,40}(equation|system|=|integral|inequalit|for x)", r"\b(calculate|compute|find|evaluate)\b.{0,40}(probability|determinant|derivative|integral|variance|interest|eigen)",
         r"\b(implement|write|code)\b.{0,60}\b(in|using|with) (python|java|javascript|typescript|c\+\+|c|rust|go|golang|sql|bash)\b",
         r"\bthis (code|function|loop|script|query|program)\b", r"\b(derive|show that|prove that)\b", r"\bchain rule|dy/dx|d/dx",
         r"\b(deadlock|race condition|thread[- ]safe|mutex|concurrency)\b", r"\bgiven an? (array|string|list|tree|graph|matrix)\b",
         r"\bstep by step\b.{0,40}\b(algorithm|proof|derive|solve)"]
    P = [re.compile(p, re.I) for p in S]
    return lambda t: len(t.split()) > 80 or any(p.search(t) for p in P)
routers = {"current": R1.needs_heavy_model, "proposed": v2()}
print(f"{len(HEAVY)} complex, {len(LIGHT)} simple prompts")
for n, f in routers.items():
    tp = sum(f(p) for p in HEAVY); fp = sum(f(p) for p in LIGHT)
    print(f"{n:9s} recall(complex->heavy) {tp}/{len(HEAVY)}  false-heavy(simple->heavy) {fp}/{len(LIGHT)}  accuracy {(tp+len(LIGHT)-fp)/(len(HEAVY)+len(LIGHT)):.1%}")
    if n=="current": print("   missed examples:", [p[:45] for p in HEAVY if not f(p)][:4])
    if n=="proposed": print("   missed:", [p[:45] for p in HEAVY if not f(p)], "| false heavy:", [p[:45] for p in LIGHT if f(p)])
from held_out import HELD_H, HELD_L
print("HELD-OUT (written after the router was fixed, not tuned on):")
for n, f in routers.items():
    tp = sum(f(p) for p in HELD_H); fp = sum(f(p) for p in HELD_L)
    print(f"{n:9s} recall {tp}/{len(HELD_H)}  false-heavy {fp}/{len(HELD_L)}  accuracy {(tp+len(HELD_L)-fp)/(len(HELD_H)+len(HELD_L)):.1%}", "| missed:" if n=="proposed" else "", [p[:40] for p in HELD_H if not f(p)] if n=="proposed" else "", "| false heavy:" if n=="proposed" else "", [p[:40] for p in HELD_L if f(p)] if n=="proposed" else "")
csv.field_size_limit(10**7)
src = os.environ.get("QQP", "data/quora_duplicate_questions.tsv")
qs = sorted({r["question1"] for r in csv.DictReader(open(src, encoding="utf-8"), delimiter="\t")})
random.Random(1).shuffle(qs); qs = qs[:20000]
for n, f in routers.items():
    h = [q for q in qs if f(q)]; print(f"{n:9s} real Quora questions routed heavy: {len(h)}/{len(qs)} = {100*len(h)/len(qs):.2f}%  e.g.", [q[:60] for q in h[:3]])
