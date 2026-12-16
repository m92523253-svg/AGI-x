from fractions import Fraction

import pytest

from agix_xat.prometheus.identifiability import (
    BinarySCM,
    CounterfactualQuery,
    evaluate_counterfactual_identifiability,
)


def test_observational_and_interventional_equivalence_do_not_identify_individual_counterfactual():
    models = (
        BinarySCM("mechanism-a", "xor_coupling", parameter=0),
        BinarySCM("mechanism-b", "xor_coupling", parameter=1),
    )
    query = CounterfactualQuery(
        factual_x=0,
        factual_y=0,
        intervention_x=1,
    )
    report = evaluate_counterfactual_identifiability(models, query)

    assert report.observationally_equivalent is True
    assert report.interventionally_equivalent is True
    assert report.estimand_identified_within_class is False
    assert report.counterfactual_values == {
        "mechanism-a": Fraction(0, 1),
        "mechanism-b": Fraction(1, 1),
    }


def test_interventions_distinguish_latent_confounding_from_direct_cause():
    confounded = BinarySCM("latent-confounder", "latent_confounding")
    direct = BinarySCM("direct-cause", "direct_cause")

    assert confounded.observational_distribution() == direct.observational_distribution()
    assert confounded.interventional_distribution(0) == {
        0: Fraction(1, 2), 1: Fraction(1, 2)
    }
    assert direct.interventional_distribution(0) == {
        0: Fraction(4, 5), 1: Fraction(1, 5)
    }
    report = evaluate_counterfactual_identifiability(
        (confounded, direct),
        CounterfactualQuery(0, 0, 1),
    )
    assert report.observationally_equivalent is True
    assert report.interventionally_equivalent is False
    assert report.estimand_identified_within_class is False


def test_query_identification_is_relative_to_the_declared_model_class():
    model = BinarySCM("only-model", "xor_coupling", parameter=0)
    report = evaluate_counterfactual_identifiability(
        (model,),
        CounterfactualQuery(0, 0, 1),
    )
    assert report.estimand_identified_within_class is True
    assert report.counterfactual_values["only-model"] == Fraction(0, 1)


def test_impossible_factual_event_is_not_reported_as_identified():
    model = BinarySCM("only-model", "xor_coupling", parameter=0)
    report = evaluate_counterfactual_identifiability(
        (model,),
        CounterfactualQuery(0, 1, 1),
    )
    assert report.counterfactual_values["only-model"] is None
    assert report.estimand_identified_within_class is False


def test_binary_scm_rejects_invalid_query_and_intervention_values():
    with pytest.raises(ValueError, match="integer 0 or 1"):
        CounterfactualQuery(True, 0, 1)
    model = BinarySCM("only-model", "xor_coupling", parameter=0)
    with pytest.raises(ValueError, match="binary"):
        model.interventional_distribution(2)
    with pytest.raises(ValueError, match="non-empty binary"):
        evaluate_counterfactual_identifiability(
            (model,), CounterfactualQuery(0, 0, 1),
            permitted_interventions=(2,),
        )


def test_model_ids_must_be_unique():
    model = BinarySCM("duplicate", "xor_coupling", parameter=0)
    with pytest.raises(ValueError, match="unique"):
        evaluate_counterfactual_identifiability(
            (model, model), CounterfactualQuery(0, 0, 1)
        )
