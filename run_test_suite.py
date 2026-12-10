import time
import pandas as pd
from engine.validator import validate_payload
from engine.sentiment_model import analyze_headline


def run_evaluation(csv_path: str = "data/sample_energy_wires.csv"):
    print("=" * 95)
    print("ENERGY FUTURES NLP SENTIMENT ANALYZER — 10-CASE PROOF-OF-CONCEPT TEST SUITE")
    print("=" * 95)

    df = pd.read_csv(csv_path)
    results = []

    for _, row in df.iterrows():
        start_time = time.perf_counter()
        record = row.to_dict()

        # Step 1: Deterministic Rule-Based Validation (Non-AI Guardrail)
        is_valid, val_reason = validate_payload(record)

        if not is_valid:
            elapsed_ms = (time.perf_counter() - start_time) * 1000
            results.append({
                "Case": row["case_id"],
                "Category": row["case_type"],
                "Tickers": "N/A",
                "Score": 0.00,
                "Conf (%)": 0.0,
                "System Output": f"FALLBACK ({val_reason})",
                "Expected": row["expected_behavior"],
                "Latency (ms)": round(elapsed_ms, 1),
            })
            continue

        # Step 2: FinBERT Inference & Entity Tagging
        ai_out = analyze_headline(
            headline=record["headline"],
            credibility_weight=float(record["credibility_weight"]),
        )
        elapsed_ms = (time.perf_counter() - start_time) * 1000

        tickers = ai_out["tickers"]
        if not tickers:
            system_output = "IGNORED (Out-of-Domain Noise)"
            ticker_str = "NONE"
            score_val = 0.00
        else:
            ticker_str = ", ".join(tickers)
            score_val = ai_out["net_score"]
            system_output = f"{ai_out['status']} ({ticker_str})"

        results.append({
            "Case": row["case_id"],
            "Category": row["case_type"],
            "Tickers": ticker_str,
            "Score": f"{score_val:+.2f}",
            "Conf (%)": ai_out["confidence"],
            "System Output": system_output,
            "Expected": row["expected_behavior"],
            "Latency (ms)": round(elapsed_ms, 1),
        })

    results_df = pd.DataFrame(results)

    # Display formatted console table
    print(results_df.to_string(index=False))
    print("-" * 95)

    # Summary Metrics for Final Presentation (Question 5 & Question 7)
    avg_latency_sec = (results_df["Latency (ms)"].mean()) / 1000.0
    fallback_count = results_df["System Output"].str.startswith("FALLBACK").sum()
    ignored_count = results_df["System Output"].str.startswith("IGNORED").sum()

    print(f"Total Test Cases Evaluated : {len(results_df)}")
    print(f"Fallback Guardrails Fired  : {fallback_count} / 2 missing-data cases caught")
    print(f"Noise Filtering Verified   : {ignored_count} / 2 non-energy wires suppressed")
    print(f"Avg Turnaround Latency     : {avg_latency_sec:.3f}s (Target: < 30.0s vs. 5-min manual baseline)")
    print("=" * 95)

    # Export results for slides / documentation
    output_csv = "test_suite_results.csv"
    results_df.to_csv(output_csv, index=False)
    print(f"Saved detailed test log to: {output_csv}")


if __name__ == "__main__":
    run_evaluation()
