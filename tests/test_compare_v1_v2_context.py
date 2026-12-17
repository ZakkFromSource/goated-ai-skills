"""Release-level checks for representative V1/V2 instruction comparisons."""

from __future__ import annotations

import unittest

from scripts.compare_v1_v2_context import (
    MATERIAL_REDUCTION_PERCENT,
    ROUTER_WORD_CAP,
    compare_routes,
    router_words,
)


class ContextComparisonTests(unittest.TestCase):
    def test_all_required_routes_are_materially_smaller_than_v1(self) -> None:
        comparisons = compare_routes()

        self.assertEqual(4, len(comparisons))
        for comparison in comparisons:
            with self.subTest(comparison.identifier):
                self.assertGreaterEqual(
                    comparison.reduction_percent,
                    MATERIAL_REDUCTION_PERCENT,
                )

    def test_routes_leave_out_the_router_on_both_sides(self) -> None:
        # ADR 0008: the router loads on every route, so it is measured on its
        # own, like the shared policy, and never inside one route's sum.
        by_id = {c.identifier: c for c in compare_routes()}

        # Only this V1 list names the router; without its 1,541 words the
        # V1 route is 5,846 words instead of 7,387.
        self.assertEqual(
            5846, by_id["existing-codebase-to-proportional-onboarding"].v1_words
        )
        for comparison in by_id.values():
            with self.subTest(comparison.identifier):
                self.assertEqual(router_words(), comparison.router_words)
                self.assertEqual(
                    comparison.v2_route_words
                    + comparison.router_words
                    + comparison.shared_policy_words,
                    comparison.v2_integrated_words,
                )

    def test_router_file_stays_within_its_word_cap(self) -> None:
        self.assertLessEqual(router_words(), ROUTER_WORD_CAP)


if __name__ == "__main__":
    unittest.main()
