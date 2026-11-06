from project.problem import Problem
import argparse
import sys


def name_key(name):
    """Állapotnevek rendezési kulcsa: q2 < q10 (betűk, majd a szám számként)."""
    letters = name.rstrip("0123456789")
    digits = name[len(letters):]
    return (letters, int(digits) if digits else -1)


class Automaton:
    """Determinisztikus véges automata, minimalizálással."""

    def __init__(self, states, alphabet, start, finals, transitions):
        self.states = states
        self.alphabet = alphabet
        self.start = start
        self.finals = finals
        self.transitions = transitions  # {(állapot, betű): célállapot}

    @staticmethod
    def from_file(path):
        with open(path, encoding="utf-8") as f:
            lines = f.read().splitlines()

        # Az első négy sor pozíció alapján: állapotok, ábécé, kezdő, végállapotok
        states = lines[0].split()
        alphabet = lines[1].split()
        start = lines[2].strip()
        finals = set(lines[3].split())

        # A többi sor az átmenet: honnan betű hova
        transitions = {}
        for line in lines[4:]:
            if line.strip() == "":
                continue
            parts = line.split()
            if len(parts) != 3:
                raise ValueError(f"Hibás átmenet-sor: '{line}'")
            src, symbol, dst = parts

            # Hibakezelés: csak a fájl elején felsorolt elemek szerepelhetnek
            if src not in states or dst not in states:
                raise ValueError(f"Ismeretlen állapot az átmenetben: '{line}'")
            if symbol not in alphabet:
                raise ValueError(f"Ismeretlen jel az átmenetben: '{line}'")

            transitions[(src, symbol)] = dst

        return Automaton(states, alphabet, start, finals, transitions)

    def minimize(self):
        """
        Minimalizálás két lépésben:
          1. az elérhetetlen állapotok elhagyása,
          2. az egyenértékű állapotok összevonása (osztályfinomítás).

        Visszaad: (állapotok, ábécé, kezdőállapot, végállapotok, átmenetek)
        már az új, s-sel kezdődő nevekkel, rendezve.
        """
        symbols = sorted(self.alphabet)

        # 1. lépés: a kezdőállapotból elérhető állapotok
        reachable = {self.start}
        stack = [self.start]
        while stack:
            state = stack.pop()
            for symbol in symbols:
                target = self.transitions.get((state, symbol))
                if target is not None and target not in reachable:
                    reachable.add(target)
                    stack.append(target)

        ordered = sorted(reachable, key=name_key)

        # 2. lépés: kezdeti osztályok: végállapot (1) és nem végállapot (0)
        group = {s: (1 if s in self.finals else 0) for s in ordered}

        # Finomítás: két állapot csak akkor marad egy osztályban, ha minden
        # betűre ugyanabba az osztályba lépnek. Addig ismételjük, amíg az
        # osztályok száma már nem nő.
        while True:
            ids = {}
            new_group = {}
            for s in ordered:
                # "ujjlenyomat": saját osztály + a célállapotok osztályai
                # (-1: nincs átmenet)
                signature = (group[s],) + tuple(
                    group.get(self.transitions.get((s, sym)), -1)
                    for sym in symbols
                )
                new_group[s] = ids.setdefault(signature, len(ids))

            stable = len(ids) == len(set(group.values()))
            group = new_group
            if stable:
                break

        # Az osztály új neve: a legkisebb tagjának neve s-sel
        # (az ordered rendezett, ezért az első tag a legkisebb)
        representative = {}
        for s in ordered:
            representative.setdefault(group[s], s)
        new_name = {s: "s" + representative[group[s]][1:] for s in ordered}

        # Az új automata részei
        new_states = sorted(set(new_name.values()), key=name_key)
        new_start = new_name[self.start]
        new_finals = sorted(
            {new_name[s] for s in ordered if s in self.finals}, key=name_key
        )

        # Halmazba gyűjtjük, így az összevonás után azonossá váló
        # átmenetek nem duplikálódnak
        new_transitions = set()
        for s in ordered:
            for symbol in symbols:
                target = self.transitions.get((s, symbol))
                if target is not None:
                    new_transitions.add((new_name[s], symbol, new_name[target]))

        new_transitions = sorted(
            new_transitions,
            key=lambda t: (name_key(t[0]), t[1], name_key(t[2])),
        )

        return new_states, symbols, new_start, new_finals, new_transitions


class MinimizeProblem(Problem):

    def initialize_parser(self, parser: argparse.ArgumentParser):
        """
        Initialize the parser with the necessary arguments
        """
        parser.add_argument('--mini', help='minimize the automaton', action='store_true')

    def is_chosen_problem(self, args):
        """
        Check if the problem is chosen
        """
        return bool(args.mini)

    def run(self, args):
        """
        Run the problem
        """
        try:
            automaton = Automaton.from_file(args.input)
        except ValueError as error:
            print(f"Hiba: {error}", file=sys.stderr)
            sys.exit(1)

        states, symbols, start, finals, transitions = automaton.minimize()

        # Kimenet összeállítása a feladat formátuma szerint
        lines = [
            " ".join(states),      # állapotok
            " ".join(symbols),     # ábécé
            start,                 # kezdőállapot
            " ".join(finals),      # végállapotok
        ]
        for src, symbol, dst in transitions:
            lines.append(f"{src} {symbol} {dst}")

        with open(args.output, 'w', encoding="utf-8") as f:
            f.write("\n".join(lines))