"""Exact rational linear algebra for small and medium dense matrices."""
from __future__ import annotations

from fractions import Fraction
from typing import Iterable, Sequence

from .exact import as_fraction

Matrix = tuple[tuple[Fraction, ...], ...]


def as_matrix(rows: Iterable[Iterable[int | str | Fraction]]) -> Matrix:
    matrix = tuple(tuple(as_fraction(value) for value in row) for row in rows)
    if not matrix:
        raise ValueError("matrix must contain at least one row")
    width = len(matrix[0])
    if width == 0 or any(len(row) != width for row in matrix):
        raise ValueError("matrix must be non-empty and rectangular")
    return matrix


def identity(size: int) -> Matrix:
    if isinstance(size, bool) or not isinstance(size, int) or size < 1:
        raise ValueError("identity size must be a positive integer")
    return tuple(tuple(Fraction(int(i == j)) for j in range(size)) for i in range(size))


def transpose(matrix: Sequence[Sequence[int | str | Fraction]]) -> Matrix:
    m = as_matrix(matrix)
    return tuple(tuple(m[i][j] for i in range(len(m))) for j in range(len(m[0])))


def matmul(
    left: Sequence[Sequence[int | str | Fraction]],
    right: Sequence[Sequence[int | str | Fraction]],
) -> Matrix:
    a, b = as_matrix(left), as_matrix(right)
    if len(a[0]) != len(b):
        raise ValueError("matrix dimensions are incompatible for multiplication")
    bt = transpose(b)
    return tuple(
        tuple(sum((x * y for x, y in zip(row, col)), Fraction(0)) for col in bt)
        for row in a
    )


def determinant(rows: Sequence[Sequence[int | str | Fraction]]) -> Fraction:
    matrix = [list(row) for row in as_matrix(rows)]
    n = len(matrix)
    if len(matrix[0]) != n:
        raise ValueError("determinant requires a square matrix")
    det = Fraction(1)
    sign = 1
    for col in range(n):
        pivot = next((row for row in range(col, n) if matrix[row][col] != 0), None)
        if pivot is None:
            return Fraction(0)
        if pivot != col:
            matrix[col], matrix[pivot] = matrix[pivot], matrix[col]
            sign *= -1
        pivot_value = matrix[col][col]
        det *= pivot_value
        for row in range(col + 1, n):
            if matrix[row][col] == 0:
                continue
            factor = matrix[row][col] / pivot_value
            for j in range(col + 1, n):
                matrix[row][j] -= factor * matrix[col][j]
            matrix[row][col] = Fraction(0)
    return det * sign


def solve_linear_system(
    coefficients: Sequence[Sequence[int | str | Fraction]],
    constants: Sequence[int | str | Fraction],
) -> tuple[Fraction, ...]:
    """Solve Ax=b exactly; reject inconsistent or non-unique systems."""
    a = as_matrix(coefficients)
    b = tuple(as_fraction(value) for value in constants)
    rows, columns = len(a), len(a[0])
    if len(b) != rows:
        raise ValueError("right-hand side length must equal matrix row count")
    augmented = [list(a[i]) + [b[i]] for i in range(rows)]
    pivot_columns: list[int] = []
    pivot_row = 0
    for col in range(columns):
        pivot = next((r for r in range(pivot_row, rows) if augmented[r][col] != 0), None)
        if pivot is None:
            continue
        augmented[pivot_row], augmented[pivot] = augmented[pivot], augmented[pivot_row]
        divisor = augmented[pivot_row][col]
        augmented[pivot_row] = [value / divisor for value in augmented[pivot_row]]
        for r in range(rows):
            if r == pivot_row:
                continue
            factor = augmented[r][col]
            if factor:
                augmented[r] = [
                    x - factor * y for x, y in zip(augmented[r], augmented[pivot_row])
                ]
        pivot_columns.append(col)
        pivot_row += 1
        if pivot_row == rows:
            break
    for row in augmented:
        if all(value == 0 for value in row[:columns]) and row[columns] != 0:
            raise ValueError("linear system is inconsistent")
    if len(pivot_columns) < columns:
        raise ValueError("linear system does not have a unique solution")
    solution = [Fraction(0)] * columns
    for row_index, col in enumerate(pivot_columns):
        solution[col] = augmented[row_index][columns]
    return tuple(solution)
