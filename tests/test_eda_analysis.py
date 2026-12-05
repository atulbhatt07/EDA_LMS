import io
import unittest

import numpy as np
import pandas as pd

from modules.analysis_utils import MAX_CHART_ROWS, classify_columns, numeric_values, sample_frame
from modules.insights import generate_rule_based_insights
from modules.multivariate import calculate_categorical_association, calculate_numeric_relationship
from modules.univariate import calculate_categorical_summary, calculate_numeric_summary
from modules.upload import _excel_sheets, _load_dataframe
from utils.validation import validate_data_file


class AnalysisHelpersTests(unittest.TestCase):
    def test_classifies_numeric_categorical_datetime_and_empty_columns(self):
        df = pd.DataFrame({
            "amount": [1.0, 2.0, 3.0],
            "segment": ["a", "b", "a"],
            "date": ["2025-01-01", "2025-01-02", "2025-01-03"],
            "flag": [True, False, True],
            "empty": [None, None, None],
        })

        result = classify_columns(df)

        self.assertEqual(result["numerical"], ["amount"])
        self.assertEqual(result["categorical"], ["segment", "flag"])
        self.assertEqual(result["datetime"], ["date"])
        self.assertEqual(result["other"], ["empty"])

    def test_numeric_summary_excludes_non_finite_and_invalid_values(self):
        series = pd.Series([1, 2, "bad", np.inf, None])

        result = calculate_numeric_summary(series)

        self.assertEqual(result["Count"], 2)
        self.assertEqual(result["Mean"], 1.5)
        self.assertEqual(result["Non-finite values"], 1)
        self.assertEqual(numeric_values(series).tolist(), [1, 2])

    def test_categorical_summary_counts_missing_values(self):
        summary, frequency = calculate_categorical_summary(
            pd.Series(["red", None, "blue", "red"])
        )

        self.assertEqual(summary["Total records"], 4)
        self.assertEqual(summary["Missing values"], 1)
        self.assertEqual(int(frequency["Count"].sum()), 4)
        self.assertIn("(Missing)", frequency["Category"].tolist())

    def test_numeric_relationship_and_categorical_association(self):
        df = pd.DataFrame({
            "x": [1, 2, 3, 4],
            "y": [3, 5, 7, 9],
        })
        relationship = calculate_numeric_relationship(df, "x", "y")
        table, association = calculate_categorical_association(
            pd.Series(["a", "a", "b", "b"]),
            pd.Series(["x", "x", "y", "y"]),
        )

        self.assertAlmostEqual(relationship["pearson"], 1.0)
        self.assertAlmostEqual(relationship["slope"], 2.0)
        self.assertEqual(relationship["n"], 4)
        self.assertEqual(table.shape, (2, 2))
        self.assertIsNotNone(association["p_value"])

        one_row = calculate_numeric_relationship(
            pd.DataFrame({"x": [1], "y": [2]}),
            "x",
            "y",
        )
        self.assertEqual(one_row["n"], 1)
        self.assertIsNone(one_row["pearson"])

    def test_insights_handle_constant_and_missing_numeric_data(self):
        df = pd.DataFrame({
            "constant": [1, 1, 1, 1],
            "empty_numeric": [np.nan, np.nan, np.nan, np.nan],
            "single_group": ["only"] * 4,
        })

        insights = generate_rule_based_insights(df)

        self.assertEqual(len(insights), 1)
        self.assertEqual(insights[0]["title"], "Missingness in empty_numeric")

    def test_numeric_only_categorical_only_and_high_cardinality_data(self):
        numeric_only = pd.DataFrame({"value": range(100)})
        categorical_only = pd.DataFrame({"group": ["a", "b"] * 50})
        high_cardinality = pd.DataFrame({
            "group": [f"level-{index}" for index in range(500)],
        })

        self.assertEqual(classify_columns(numeric_only)["numerical"], ["value"])
        self.assertEqual(classify_columns(categorical_only)["categorical"], ["group"])
        self.assertEqual(classify_columns(high_cardinality)["categorical"], ["group"])
        self.assertEqual(generate_rule_based_insights(high_cardinality), [])

    def test_large_data_sampling_is_bounded_and_deterministic(self):
        frame = pd.DataFrame({"value": range(MAX_CHART_ROWS + 100)})

        first = sample_frame(frame)
        second = sample_frame(frame)

        self.assertEqual(len(first), MAX_CHART_ROWS)
        pd.testing.assert_frame_equal(first, second)


class UploadTests(unittest.TestCase):
    def test_excel_sheet_selection_and_loading(self):
        raw_file = io.BytesIO()
        with pd.ExcelWriter(raw_file, engine="openpyxl") as writer:
            pd.DataFrame({"value": [1, 2]}).to_excel(
                writer,
                sheet_name="Data",
                index=False,
            )
            pd.DataFrame({"name": ["a"]}).to_excel(
                writer,
                sheet_name="Notes",
                index=False,
            )
        raw = raw_file.getvalue()

        self.assertEqual(_excel_sheets(raw), ("Data", "Notes"))
        loaded = _load_dataframe(raw, ".xlsx", "Data")
        self.assertEqual(loaded.to_dict(orient="list"), {"value": [1, 2]})

    def test_file_validation_rejects_unsupported_and_binary_csv(self):
        class FakeUpload:
            def __init__(self, name, content):
                self.name = name
                self.size = len(content)
                self._content = content

            def getvalue(self):
                return self._content

        with self.assertRaisesRegex(ValueError, "CSV, XLSX, or XLS"):
            validate_data_file(FakeUpload("data.txt", b"hello"))
        with self.assertRaisesRegex(ValueError, "text CSV"):
            validate_data_file(FakeUpload("data.csv", b"a\x00b"))


if __name__ == "__main__":
    unittest.main()
