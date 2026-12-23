from fractions import Fraction

import pytest

from prometheus_math.linear_algebra import (
    as_matrix, determinant, identity, matmul, solve_linear_system, transpose,
)


def test_exact_matrix_normalization_and_validation():
    assert as_matrix([[1, "1/2"], [0, 2]]) == (
        (Fraction(1), Fraction(1, 2)), (Fraction(0), Fraction(2))
    )
    with pytest.raises(ValueError):
        as_matrix([[1], [1, 2]])
    with pytest.raises(ValueError):
        as_matrix([[]])


def test_identity_transpose_and_multiplication():
    a = ((1, 2), (3, 4))
    assert matmul(a, identity(2)) == as_matrix(a)
    assert transpose(a) == ((Fraction(1), Fraction(3)), (Fraction(2), Fraction(4)))
    assert matmul(a, a) == as_matrix([[7, 10], [15, 22]])


def test_determinant_exact_with_row_swap():
    assert determinant([[0, 1], [2, 3]]) == -2
    assert determinant([["1/2", 0], [0, "2/3"]]) == Fraction(1, 3)
    assert determinant([[1, 2], [2, 4]]) == 0


def test_determinant_requires_square_matrix():
    with pytest.raises(ValueError, match="square"):
        determinant([[1, 2, 3], [4, 5, 6]])


def test_gaussian_elimination_unique_solution():
    solution = solve_linear_system([[2, 1], [1, -1]], [5, 1])
    assert solution == (Fraction(2), Fraction(1))


def test_solver_handles_rectangular_overdetermined_consistent_system():
    solution = solve_linear_system([[1, 0], [0, 1], [1, 1]], [2, 3, 5])
    assert solution == (Fraction(2), Fraction(3))


def test_solver_rejects_inconsistent_and_non_unique_systems():
    with pytest.raises(ValueError, match="inconsistent"):
        solve_linear_system([[1, 1], [2, 2]], [1, 3])
    with pytest.raises(ValueError, match="unique"):
        solve_linear_system([[1, 1], [2, 2]], [1, 2])


def test_solver_rejects_bad_rhs_shape():
    with pytest.raises(ValueError, match="length"):
        solve_linear_system([[1, 2]], [1, 2])


def test_determinism_of_elimination():
    a = [[3, 2, -1], [2, -2, 4], [-1, 0.0 if False else 0, -1]]
    b = [1, -2, 0]
    # Use integer-only inputs at the exact boundary.
    a[2][1] = 0
    first = solve_linear_system(a, b)
    second = solve_linear_system(a, b)
    assert first == second
