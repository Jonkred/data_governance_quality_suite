from sqlalchemy import text

from governance_suite.compliance.gdpr import run_retention_policy, update_gdpr_controls


def test_update_gdpr_controls(conn):
    posture = update_gdpr_controls(conn, pii_findings_count=10, quality_score=0.95)
    assert posture["overall_score"] >= 0.9
    count = conn.execute(text("SELECT COUNT(*) FROM compliance_controls")).scalar()
    assert int(count or 0) >= 3


def test_retention_policy_runs(conn, settings):
    conn.execute(
        text(
            """
            INSERT INTO raw_orders (
                order_id, order_date, ship_date, customer_name, customer_email, customer_phone, customer_id, segment,
                country, city, state, postal_code, region, category, sub_category, product_name, sales, quantity, discount, profit
            ) VALUES (
                'R-1', '2019-01-01', '2019-01-02', 'Test User', 'test@example.org', '+1-202-555-0100', 'CUST-001',
                'Consumer', 'US', 'Seattle', 'WA', '98101', 'West', 'Technology', 'Phones', 'Phone', 100, 1, 0, 20
            )
            """
        )
    )
    result = run_retention_policy(conn, settings)
    assert "deleted_rows" in result
