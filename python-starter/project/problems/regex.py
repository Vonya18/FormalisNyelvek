from project.problem import Problem
import argparse
import re
import sys

# Egy logsor eleje: dátum, idő, PID, TID. Utána a szint és a tag következik.
HEAD = r'^\d\d-\d\d \d\d:\d\d:\d\d\.\d{3} +\d+ +\d+ '

# --rgx 1: tíz alpont, mindegyik egy reguláris kifejezés.
# A kimenet soronként az adott kifejezésre illeszkedő sorok száma.
COUNT_PATTERNS = [
    # 1. 10. hónap 15-én létrejött sorok
    r'^10-15 ',
    # 2. 10-15, 10:18:51-kor létrejött sorok
    r'^10-15 10:18:51\.',
    # 3. 51. másodpercben létrejött sorok (az óra és a perc bármi lehet)
    r'^\d\d-\d\d \d\d:\d\d:51\.',
    # 4. lowmemorykiller tag
    HEAD + r'[VDIWEFA] lowmemorykiller *:',
    # 5. 10:18:51-kor keletkező, 221-es PID-jű sorok
    r'^10-15 10:18:51\.\d{3} +221 +',
    # 6. hibák (E)
    HEAD + r'E ',
    # 7. a PackageManager figyelmeztetései (W)
    HEAD + r'W PackageManager *:',
    # 8. ExoPlayer debug (D) sorok
    HEAD + r'D [^:]*ExoPlayer[^:]*:',
    # 9. .java pozíciót tartalmazó hibák és figyelmeztetések (E, W)
    HEAD + r'[EW] .*\.java:',
    # 10. a Thread szó az üzenetben (az első kettőspont, vagyis a tag után)
    HEAD + r'[VDIWEFA] [^:]*:.*\bThread\b',
]
COUNT_REGEXES = [re.compile(pattern) for pattern in COUNT_PATTERNS]

# --rgx 2: hibasor (E) és a benne lévő (Fajl.java:szam) alakú hivatkozás
JAVA_FILE = re.compile(HEAD + r'E .*?\(([\w$]+\.java):\d+\)')

# --rgx 3: a feladatban javasolt kifejezés (3. csoport: PID)
LOG_LINE = re.compile(
    r'(([0-9-]+ [0-9:.]+) +([0-9]+) +([0-9]+) ([IDVEFAW]) (.+?):(?: (.+))?)'
)

# --rgx 4: hibasor, 1. csoport: PID
ERROR_LINE = re.compile(r'^[0-9-]+ [0-9:.]+ +([0-9]+) +[0-9]+ E ')

# --rgx 5: hibasor, ahol a PID és a TID megegyezik (\1 = ugyanaz, mint a PID)
MAIN_THREAD_ERROR = re.compile(r'^[0-9-]+ [0-9:.]+ +([0-9]+) +\1 E ')


def task1(lines):
    counts = [0] * len(COUNT_REGEXES)
    for line in lines:
        for i, regex in enumerate(COUNT_REGEXES):
            if regex.match(line):
                counts[i] += 1
    return [str(count) for count in counts]


def task2(lines):
    files = []
    for line in lines:
        match = JAVA_FILE.match(line)
        if match:
            files.append(match.group(1))  # ismétlődés is marad, sorrendben
    return files


def task3(lines):
    pids = {}  # a szótár megőrzi a beszúrás (első előfordulás) sorrendjét
    for line in lines:
        match = LOG_LINE.match(line)
        if match:
            pids.setdefault(match.group(3), True)
    return list(pids)


def task4(lines):
    errors = {}  # PID -> hibák száma
    for line in lines:
        match = ERROR_LINE.match(line)
        if match:
            pid = match.group(1)
            errors[pid] = errors.get(pid, 0) + 1
    if not errors:
        return []
    best = max(errors, key=errors.get)  # holtversenynél az előbb látott nyer
    return [f"PID={best} ({errors[best]} errors)"]


def task5(lines):
    count = sum(1 for line in lines if MAIN_THREAD_ERROR.match(line))
    return [str(count)]


TASKS = {1: task1, 2: task2, 3: task3, 4: task4, 5: task5}


class RegexProblem(Problem):

    def initialize_parser(self, parser: argparse.ArgumentParser):
        """
        Initialize the parser with the necessary arguments
        """
        parser.add_argument('--rgx', type=int, help='regex task number (1-5)')

    def is_chosen_problem(self, args):
        """
        Check if the problem is chosen
        """
        return args.rgx is not None

    def run(self, args):
        """
        Run the problem
        """
        task = TASKS.get(args.rgx)
        if task is None:
            print(f"Hiba: ismeretlen feladatszám: {args.rgx}", file=sys.stderr)
            sys.exit(1)

        with open(args.input, encoding='utf-8', errors='replace') as f:
            lines = f.readlines()

        result = task(lines)

        with open(args.output, 'w', encoding='utf-8') as f:
            f.write("\n".join(result))