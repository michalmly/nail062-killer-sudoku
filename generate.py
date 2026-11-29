import argparse
import random


def base_grid(n):
    b = int(n**0.5)
    grid = []
    for r in range(n):
        row = []
        for c in range(n):
            row.append(((r % b) * b + r // b + c) % n + 1)
        grid.append(row)
    return grid


def shuffle_grid(grid, n):
    b = int(n**0.5)

    values = list(range(1, n + 1))
    random.shuffle(values)
    for r in range(n):
        for c in range(n):
            grid[r][c] = values[grid[r][c] - 1]

    rows = []
    for band in range(b):
        inner = list(range(band * b, (band + 1) * b))
        random.shuffle(inner)
        rows += inner
    grid = [grid[r] for r in rows]

    cols = []
    for stack in range(b):
        inner = list(range(stack * b, (stack + 1) * b))
        random.shuffle(inner)
        cols += inner
    grid = [[row[c] for c in cols] for row in grid]

    return grid


def make_cages(grid, n, min_size, max_size):
    owner = [[None] * n for _ in range(n)]
    cages = []

    cells = []
    for r in range(n):
        for c in range(n):
            cells.append((r, c))
    random.shuffle(cells)

    for r, c in cells:
        if owner[r][c] is not None:
            continue

        cage = [(r, c)]
        owner[r][c] = len(cages)
        size = random.randint(min_size, max_size)

        while len(cage) < size:
            neighbours = []
            for cr, cc in cage:
                for nr, nc in [(cr + 1, cc), (cr - 1, cc), (cr, cc + 1), (cr, cc - 1)]:
                    if 0 <= nr < n and 0 <= nc < n and owner[nr][nc] is None:
                        if grid[nr][nc] not in [grid[x][y] for x, y in cage]:
                            neighbours.append((nr, nc))
            if not neighbours:
                break
            nr, nc = random.choice(neighbours)
            cage.append((nr, nc))
            owner[nr][nc] = len(cages)

        cages.append(cage)

    return owner, cages


def cage_name(i):
    # a, b, ..., z, aa, ab, ...
    name = ""
    i += 1
    while i > 0:
        i -= 1
        name = chr(ord("a") + i % 26) + name
        i //= 26
    return name


def write_instance(path, grid, n, owner, cages):
    with open(path, "w") as f:
        f.write(f"{n}\n")
        for r in range(n):
            names = []
            for c in range(n):
                names.append(cage_name(owner[r][c]))
            f.write(" ".join(names) + "\n")

        sums = []
        for i in range(len(cages)):
            total = 0
            for r, c in cages[i]:
                total += grid[r][c]
            sums.append(f"{cage_name(i)}={total}")
        f.write(" ".join(sums) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate a random satisfiable Killer Sudoku instance")
    parser.add_argument("n", type=int, help="grid size")
    parser.add_argument("output", help="path to the instance file")
    parser.add_argument("--min-cage", type=int, default=2, help="minimum cage size")
    parser.add_argument("--max-cage", type=int, default=4, help="maximum cage size")
    parser.add_argument("--seed", type=int, help="random seed")
    args = parser.parse_args()

    random.seed(args.seed)
    grid = shuffle_grid(base_grid(args.n), args.n)
    owner, cages = make_cages(grid, args.n, args.min_cage, args.max_cage)
    write_instance(args.output, grid, args.n, owner, cages)
