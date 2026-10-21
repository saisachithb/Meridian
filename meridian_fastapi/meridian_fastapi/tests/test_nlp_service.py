import unittest

from app.schemas import ReferralAnalysisRequest
from app.services.nlp_service import analyze_referral


class ReferralUrgencyExtractionTests(unittest.TestCase):
    def get_urgency(self, text: str) -> str:
        return analyze_referral(
            ReferralAnalysisRequest(referral_text=text)
        ).urgency

    def test_explicit_medium_overrides_severe_symptoms(self) -> None:
        analysis = analyze_referral(
            ReferralAnalysisRequest(
                referral_text=(
                    "Urgency:\nMedium\n"
                    "Clinical summary: severe chest pain."
                )
            )
        )

        self.assertEqual(analysis.urgency, "Medium")

    def test_explicit_high_is_used(self) -> None:
        self.assertEqual(self.get_urgency("Urgency: High"), "High")

    def test_explicit_low_is_used(self) -> None:
        self.assertEqual(self.get_urgency("Urgency - Low"), "Low")

    def test_severe_symptoms_infer_high_without_explicit_urgency(self) -> None:
        self.assertEqual(self.get_urgency("Clinical summary: severe symptoms."), "High")

    def test_missing_urgency_remains_unknown(self) -> None:
        self.assertEqual(self.get_urgency("Clinical summary: stable symptoms."), "Unknown")


if __name__ == "__main__":
    unittest.main()
