import subprocess
import argparse

# reads n, cells of every cage and cage sums from the instance file
def parse_instance(path):
    with open(path) as f:
        lines = [line.strip() for line in f]

    n = int(lines[0])

    cages = {}
    for r in range(n):
        names = lines[r+1].split()
        for c, name in enumerate(names):
            if name not in cages:
                cages[name] = []
            cages[name].append((r, c))

    sums = {}
    for item in lines[n+1].split():
        name, value = item.split("=")
        sums[name] = int(value)

    return n, cages, sums


def var(r, c, v, n):
    # SAT variable for describing that cell (r, c) contains value v
    return (r * n * n) + (c * n) + (v + 1) - 1


# every cell has at least one value
def cell_at_least_one(n):
    clauses = []
    for r in range(n):
        for c in range(n):
            clause = []
            for v in range(1, n+1):
                clause.append(var(r, c, v, n))
            clauses.append(clause)
    return clauses


# every cell has at most one value
def cell_at_most_one(n):
    clauses = []
    for r in range(n):
        for c in range(n):
            for v1 in range(1, n + 1):
                for v2 in range(v1 + 1, n + 1):
                    clauses.append([-var(r, c, v1, n), -var(r, c, v2, n)])
    return clauses


# no value twice in a row
def row_at_most_one(n):
    clauses = []
    for r in range(n):
        cells = [(r, c) for c in range(n)]
        clauses += at_most_once(cells, n)
    return clauses


# no value twice in a column
def col_at_most_one(n):
    clauses = []
    for c in range(n):
        cells = [(r, c) for r in range(n)]
        clauses += at_most_once(cells, n)
    return clauses


# no value twice in a block
def block_at_most_one(n):
    b = int(n**0.5)
    clauses = []
    for br in range(b):
        for bc in range(b):
            cells = []
            for r in range(br * b, (br + 1) * b):
                for c in range(bc * b, (bc + 1) * b):
                    cells.append((r, c))

            clauses += at_most_once(cells, n)
    return clauses


# no value twice in a cage
def cage_at_most_one(cages, n):
    clauses = []
    for name in cages:
        cells = cages[name]
        clauses += at_most_once(cells, n)
    return clauses


# each value at most once in the given cells
def at_most_once(cells, n):
    clauses = []
    for v in range(1, n + 1):
        for i in range(len(cells)):
            for j in range(i + 1, len(cells)):
                r1, c1 = cells[i]
                r2, c2 = cells[j]
                clauses.append([-var(r1, c1, v, n), -var(r2, c2, v, n)])
    return clauses


# all sets of k different values from start to n
def subsets(k, n, start=1):
    if k == 0:
        return [[]]
    result = []
    for v in range(start, n + 1):
        for rest in subsets(k - 1, n, v + 1):
            result.append([v] + rest)
    return result


# cage sums using allowed sets, helper variables start at next_var
def cage_sum_sets(cages, sums, n, next_var):
    clauses = []
    for name in cages:
        cells = cages[name]
        target = sums[name]
        # sets of values with the right sum
        allowed = []
        for subset in subsets(len(cells), n):
            if sum(subset) == target:
                allowed.append(subset)

        # helper variable y means the cage uses this set
        options = []
        for subset in allowed:
            y = next_var
            next_var += 1
            options.append(y)
            for r, c in cells:
                clause = [-y]
                for v in subset:
                    clause.append(var(r, c, v, n))
                clauses.append(clause)

        # no set has the right sum so the instance is unsat
        if not options:
            clauses.append([next_var])
            clauses.append([-next_var])
            next_var += 1
        else:
            # at least one set is used
            clauses.append(options)
    return clauses, next_var


# writes the clauses to a file in DIMACS CNF format
def write_dimacs(clauses, num_vars, path):
    with open(path, "w") as f:
        f.write(f"p cnf {num_vars} {len(clauses)}\n")
        for clause in clauses:
            f.write(" ".join(str(x) for x in clause) + " 0\n")


# runs glucose, returns the model (None if unsat) and the glucose output
def solve(cnf_path):
    result = subprocess.run(["glucose", "-model", cnf_path], capture_output=True, text=True)
    if result.returncode == 20:
        return None, result.stdout

    model = []
    for line in result.stdout.splitlines():
        # the model is on lines starting with v
        if line.startswith("v "):
            for x in line.split()[1:]:
                if x != "0":
                    model.append(int(x))
    return model, result.stdout


# opposite of var, variable number back to (r, c, v)
def decode_var(x, n):
    k = x - 1
    cell = k // n
    v = (k % n) + 1
    r = cell // n
    c = cell % n

    return r, c, v


# fills the grid from true variables, helper variables are skipped
def decode_model(model, n):
    grid = [[0] * n for i in range(n)]
    for x in model:
        if 0 < x <= n ** 3:
            r, c, v = decode_var(x, n)
            grid[r][c] = v

    return grid


# prints the grid with lines between blocks
def print_grid(grid, n):
    b = int(n ** 0.5)
    width = len(str(n))
    for r in range(n):
        row = ""
        for c in range(n):
            if c > 0 and c % b == 0:
                row += "| "
            row += str(grid[r][c]).rjust(width) + " "
        row = row.rstrip()

        # horizontal line made from the row, | becomes + and the rest becomes -
        if r > 0 and r % b == 0:
            line = ""
            for ch in row:
                if ch == "|":
                    line += "+"
                else:
                    line += "-"
            print(line)

        print(row)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Killer Sudoku solver using Glucose")
    parser.add_argument("instance", help="path to the instance file")
    parser.add_argument("--print-cnf", action="store_true", help="print the CNF formula in DIMACS format")
    parser.add_argument("--stats", action="store_true", help="print solver statistics")
    args = parser.parse_args()

    n, cages, sums = parse_instance(args.instance)

    # sudoku rules, cages and cage sums
    clauses = cell_at_least_one(n) + cell_at_most_one(n) + row_at_most_one(n) + col_at_most_one(n) + block_at_most_one(n) + cage_at_most_one(cages, n)
    sum_clauses, next_var = cage_sum_sets(cages, sums, n, n ** 3 + 1)
    clauses += sum_clauses
    write_dimacs(clauses, next_var - 1, "formula.cnf")

    if args.print_cnf:
        with open("formula.cnf") as f:
            print(f.read())

    model, output = solve("formula.cnf")

    # glucose output without the model line
    if args.stats:
        for line in output.splitlines():
            if not line.startswith("v "):
                print(line)

    if model is None:
        print("UNSAT")
    else:
        grid = decode_model(model, n)
        print_grid(grid, n)