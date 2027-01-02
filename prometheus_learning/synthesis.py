"""Deterministic exact-rational mechanism induction from observed affine data.

This is a deliberately narrow, auditable learning primitive: it infers a
single-input affine rule only when at least three exact observations agree.
The result is always a CANDIDATE and still needs held-out/falsification tests.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from fractions import Fraction
from typing import Mapping, Sequence

from .mechanisms import RationalExpression, RationalMechanism, _fraction, fraction_text


class SynthesisError(ValueError):
    pass


@dataclass(frozen=True)
class AffineSynthesisResult:
    mechanism: RationalMechanism
    slope: str
    intercept: str
    sample_count: int
    sample_digest: str


def synthesize_affine_mechanism(
    mechanism_id: str,
    samples: Sequence[Mapping[str, object]],
    *,
    input_name: str = "x",
    output_name: str = "y",
    provenance: Mapping[str, str] | None = None,
) -> AffineSynthesisResult:
    if len(samples) < 3:
        raise SynthesisError("at least three observations are required to test affine consistency")
    if len(samples) > 256:
        raise SynthesisError("affine synthesis is limited to 256 observations")
    if not isinstance(input_name, str) or not input_name or not isinstance(output_name, str) or not output_name:
        raise SynthesisError("input_name and output_name must be non-empty strings")
    if input_name == output_name:
        raise SynthesisError("input_name and output_name must be distinct")

    normalized: list[tuple[Fraction, Fraction]] = []
    for index, sample in enumerate(samples):
        if not isinstance(sample, Mapping) or set(sample) != {input_name, output_name}:
            raise SynthesisError(
                f"sample[{index}] must contain exactly {input_name} and {output_name}"
            )
        try:
            normalized.append((_fraction(sample[input_name]), _fraction(sample[output_name])))
        except (KeyError, TypeError, ValueError) as exc:
            raise SynthesisError(f"sample[{index}] is not an exact rational observation") from exc
    if len({x for x, _ in normalized}) != len(normalized):
        raise SynthesisError("affine synthesis requires distinct input observations")
    x0, y0 = normalized[0]
    x1, y1 = normalized[1]
    slope = (y1 - y0) / (x1 - x0)
    intercept = y0 - slope * x0
    mismatches = [
        index for index, (x, y) in enumerate(normalized)
        if slope * x + intercept != y
    ]
    if mismatches:
        raise SynthesisError(f"observations are not exactly affine; inconsistent sample indices: {mismatches}")

    canonical_samples = [
        {input_name: fraction_text(x), output_name: fraction_text(y)}
        for x, y in normalized
    ]
    sample_digest = hashlib.sha256(
        json.dumps(canonical_samples, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    source = dict(provenance or {})
    source.update({
        "discovery_method": "exact_affine_interpolation_v1",
        "sample_count": str(len(normalized)),
        "sample_sha256": sample_digest,
    })
    x_expr = RationalExpression.input(input_name)
    expression = RationalExpression.binary(
        "add",
        RationalExpression.binary("mul", RationalExpression.constant(slope), x_expr),
        RationalExpression.constant(intercept),
    )
    mechanism = RationalMechanism(
        mechanism_id=mechanism_id,
        inputs=(input_name,),
        outputs={output_name: expression},
        assumptions=(f"observed {output_name}({input_name}) relation is affine over the declared domain",),
        invariants=(
            f"all supplied discovery observations satisfy {output_name} = a*{input_name} + b exactly",
        ),
        failure_boundaries=(
            "unseen inputs are not validated by discovery observations alone",
        ),
        provenance=source,
    )
    return AffineSynthesisResult(
        mechanism=mechanism,
        slope=fraction_text(slope),
        intercept=fraction_text(intercept),
        sample_count=len(normalized),
        sample_digest=sample_digest,
    )
