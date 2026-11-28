from killer_sudoku import parse_instance, var, cell_at_least_one, cell_at_most_one


def test_var():
    assert var(0, 0, 1, 4) == 1
    assert var(3, 3, 4, 4) == 64
    assert var(0, 0, 2, 4) == 2

    n = 4
    numbers = []
    for r in range(n):
        for c in range(n):
            for v in range(1, n + 1):
                numbers.append(var(r, c, v, n))
    assert sorted(numbers) == list(range(1, n**3 + 1))

def test_parse():
    n, cages, sums = parse_instance("instances/small_sat.txt")
    assert n == 4
    assert len(cages) == 8
    assert cages["g"] == [(2, 2), (3, 2), (3, 3)]
    assert sums["g"] == 7

def test_at_least_one():
    clauses = cell_at_least_one(4)
    assert len(clauses) == 16
    assert clauses[0] == [1, 2, 3, 4]
    assert len(cell_at_least_one(9)) == 81

def test_at_most_one():
    clauses = cell_at_most_one(4)
    assert len(clauses) == 96
    assert len(cell_at_most_one(9)) == 2916
    assert [-1, -2] in clauses
    assert [-1, -3] in clauses
    assert [-1, -4] in clauses
    assert [-2, -3] in clauses
    assert [-2, -4] in clauses
    assert [-3, -4] in clauses


if __name__ == "__main__":
    test_var()
    test_parse()
    test_at_least_one()
    test_at_most_one()
    print("all tests passed")