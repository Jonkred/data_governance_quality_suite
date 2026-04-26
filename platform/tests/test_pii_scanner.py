import pandas as pd

from governance_suite.compliance.pii_scanner import scan_dataframe_for_pii


def test_pii_scanner_detects_email_and_phone():
    df = pd.DataFrame(
        {
            "customer_name": ["Alice Smith"],
            "customer_email": ["alice.smith@example.org"],
            "customer_phone": ["+1-202-555-0188"],
        }
    )
    findings = scan_dataframe_for_pii(df, "raw_orders")
    entity_types = {f.entity_type for f in findings}
    assert "EMAIL_ADDRESS" in entity_types
    assert "PHONE_NUMBER" in entity_types
