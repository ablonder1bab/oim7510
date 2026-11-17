import marimo

__generated_with = "0.25.2"
app = marimo.App(width="medium")


@app.cell
def _():
    import marimo as mo

    return (mo,)


@app.cell
def _():
    import duckdb

    return (duckdb,)


@app.cell
def _():
    import polars as pl

    return (pl,)


@app.cell
def _():
    from datetime import date

    return (date,)


@app.cell
def _(duckdb, mo):
    database = mo.notebook_dir() / "database.duckdb"

    def ask(sql):
        with duckdb.connect(database, read_only=True) as _con:
            return _con.sql(sql).pl()

    return (ask,)


@app.cell
def _(date):
    as_of = date(2026, 11, 8)
    return (as_of,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Reading It Back
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    I would do a left join with all 300 patients to preserve in the result. Every patient in this dataset has at most 1 referral. R is either 0 or 1. There is no fan out multiplication blowing up the row count (1xA=A). All 3200 Appointments each produce exactly 1 row 3200 rows total, with referral data attached where available or null where a patient has zero referrals. 20 patients with 0 appointments (who each have 1 referral) are kept in the dataset with the left join with null appointment values, adding 20 rows
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## How many completed appointments and how much revenue did each therapist bring in last month?
    """)
    return


@app.cell
def _(as_of, ask, date):
    this_month_start = date(as_of.year, as_of.month, 1)
    _prev_month = as_of.month - 1 or 12
    _prev_year = as_of.year if as_of.month > 1 else as_of.year - 1
    last_month_start = date(_prev_year, _prev_month, 1)

    question_1 = ask(f"""
        SELECT therapists.therapist_id,
               therapists.first_name || ' ' || therapists.last_name AS therapist_name,
               COUNT(DISTINCT appointments.appointment_id) AS completed_appointments,
               COALESCE(SUM(appointment_treatments.price_charged), 0) AS revenue
        FROM therapists
        LEFT JOIN appointments
            ON therapists.therapist_id = appointments.therapist_id
           AND appointments.status = 'completed'
           AND appointments.start_datetime >= DATE '{last_month_start}'
           AND appointments.start_datetime < DATE '{this_month_start}'
        LEFT JOIN appointment_treatments
            ON appointments.appointment_id = appointment_treatments.appointment_id
        GROUP BY therapists.therapist_id, therapists.first_name, therapists.last_name
        ORDER BY therapists.therapist_id
    """)
    question_1
    return (question_1,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Jessica Anderson generated the most revenue last month at $3,466.71 across 40 completed appointments, leading all six therapists whose earnings ranged down to Linda Johnson's $2,376.35 across 24 appointments
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## What's the no-show rate for each therapist, and for each day of the week?
    """)
    return


@app.cell
def _(ask):
    question_2_by_therapist = ask("""
        SELECT therapists.therapist_id,
               therapists.first_name || ' ' || therapists.last_name AS therapist_name,
               COUNT(*) FILTER (WHERE appointments.status = 'no-show') AS no_shows,
               COUNT(*) FILTER (WHERE appointments.status IN ('completed', 'no-show')) AS completed_or_no_show,
               ROUND(
                   COUNT(*) FILTER (WHERE appointments.status = 'no-show') * 1.0
                   / NULLIF(COUNT(*) FILTER (WHERE appointments.status IN ('completed', 'no-show')), 0),
                   3
               ) AS no_show_rate
        FROM therapists
        JOIN appointments ON therapists.therapist_id = appointments.therapist_id
        GROUP BY therapists.therapist_id, therapists.first_name, therapists.last_name
        ORDER BY therapists.therapist_id
    """)
    question_2_by_therapist
    return


@app.cell
def _(ask):
    question_2_by_weekday = ask("""
        SELECT dayname(start_datetime) AS day_of_week,
               COUNT(*) FILTER (WHERE status = 'no-show') AS no_shows,
               COUNT(*) FILTER (WHERE status IN ('completed', 'no-show')) AS completed_or_no_show,
               ROUND(
                   COUNT(*) FILTER (WHERE status = 'no-show') * 1.0
                   / NULLIF(COUNT(*) FILTER (WHERE status IN ('completed', 'no-show')), 0),
                   3
               ) AS no_show_rate
        FROM appointments
        GROUP BY dayname(start_datetime), dayofweek(start_datetime)
        ORDER BY dayofweek(start_datetime)
    """)
    question_2_by_weekday
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Across all six therapists, no-show rates range from a low of 13.3% for Donna Ramirez (63 of 472) and 13.4% for Michael Wright (58 of 434) up to a high of 17.4% for Linda Johnson (83 of 476), with Joseph Allen (14.1%), Jessica Anderson (15.8%), and Mary Garcia (16.2%) falling in between. By day of the week, no-shows peak on Thursday at 17.4% (99 of 568) and Friday at 15.5% (91 of 586), compared to lower rates on Monday (15.1%), Wednesday (13.7%), and Tuesday (13.5%).
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Which patients haven't been seen in over 90 days and have nothing on the books?
    """)
    return


@app.cell
def _(as_of, ask):
    question_3 = ask(f"""
        WITH last_completed AS (
            SELECT patient_id, MAX(start_datetime) AS last_completed_at
            FROM appointments
            WHERE status = 'completed'
            GROUP BY patient_id
        ),
        has_booked AS (
            SELECT DISTINCT patient_id
            FROM appointments
            WHERE status = 'booked'
        )
        SELECT patients.patient_id,
               patients.first_name || ' ' || patients.last_name AS patient_name,
               patients.phone,
               last_completed.last_completed_at
        FROM patients
        JOIN last_completed ON patients.patient_id = last_completed.patient_id
        LEFT JOIN has_booked ON patients.patient_id = has_booked.patient_id
        WHERE last_completed.last_completed_at < DATE '{as_of}' - INTERVAL 90 DAY
          AND has_booked.patient_id IS NULL
        ORDER BY last_completed.last_completed_at
    """)
    question_3
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    There are 13 patients who have not been seen in over 90 days and currently have no upcoming appointments booked, led by Charles Nguyen and Paul King, who were both last seen on May 18, 2026
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## What's the revenue, cost, and margin for each treatment — including ones never given?
    """)
    return


@app.cell
def _(ask):
    question_4 = ask("""
        SELECT treatments.treatment_id,
               treatments.name,
               COUNT(appointment_treatments.appointment_id) AS times_given,
               COALESCE(SUM(appointment_treatments.price_charged), 0) AS revenue,
               treatments.cost * COUNT(appointment_treatments.appointment_id) AS total_cost,
               COALESCE(SUM(appointment_treatments.price_charged), 0)
                   - treatments.cost * COUNT(appointment_treatments.appointment_id) AS margin
        FROM treatments
        LEFT JOIN appointment_treatments ON treatments.treatment_id = appointment_treatments.treatment_id
        GROUP BY treatments.treatment_id, treatments.name, treatments.cost
        ORDER BY margin DESC
    """)
    question_4
    return (question_4,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Dry Needling generated the highest profit margin at $25,015.07 ($37,490.07 revenue minus $12,475.00 cost across 499 sessions), while Post-Surgical Rehab and Sports Injury Rehab have never been given and stand at $0.00 across revenue, cost, and margin.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Which referred patients have never had an appointment?
    """)
    return


@app.cell
def _(ask):
    question_5 = ask("""
        SELECT DISTINCT patients.patient_id,
               patients.first_name || ' ' || patients.last_name AS patient_name
        FROM patients
        JOIN referrals ON patients.patient_id = referrals.patient_id
        LEFT JOIN appointments ON patients.patient_id = appointments.patient_id
        WHERE appointments.appointment_id IS NULL
        ORDER BY patients.patient_id
    """)
    question_5
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    There are 20 referred patients who have never had an appointment, starting with Mary Scott (patient_id 1), Sandra White (patient_id 9), and John Brown (patient_id 33)
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## How many referrals and appointments does each patient have, verified against counting each table on its own?
    """)
    return


@app.cell
def _(ask):
    question_6_raw_join_count = ask("""
        SELECT COUNT(*) AS raw_row_count
        FROM patients
        LEFT JOIN referrals ON patients.patient_id = referrals.patient_id
        LEFT JOIN appointments ON patients.patient_id = appointments.patient_id
    """)
    question_6_raw_join_count
    return


@app.cell
def _(ask):
    question_6 = ask("""
        SELECT patients.patient_id,
               patients.first_name || ' ' || patients.last_name AS patient_name,
               COUNT(DISTINCT referrals.referral_id) AS referral_count,
               COUNT(DISTINCT appointments.appointment_id) AS appointment_count
        FROM patients
        LEFT JOIN referrals ON patients.patient_id = referrals.patient_id
        LEFT JOIN appointments ON patients.patient_id = appointments.patient_id
        GROUP BY patients.patient_id, patients.first_name, patients.last_name
        ORDER BY patients.patient_id
    """)
    question_6
    return (question_6,)


@app.cell
def _(ask):
    question_6_check = ask("""
        WITH joined AS (
            SELECT patients.patient_id,
                   COUNT(DISTINCT referrals.referral_id) AS joined_referral_count,
                   COUNT(DISTINCT appointments.appointment_id) AS joined_appointment_count
            FROM patients
            LEFT JOIN referrals ON patients.patient_id = referrals.patient_id
            LEFT JOIN appointments ON patients.patient_id = appointments.patient_id
            GROUP BY patients.patient_id
        ),
        standalone_referrals AS (
            SELECT patient_id, COUNT(*) AS referral_count FROM referrals GROUP BY patient_id
        ),
        standalone_appointments AS (
            SELECT patient_id, COUNT(*) AS appointment_count FROM appointments GROUP BY patient_id
        )
        SELECT joined.patient_id,
               joined.joined_referral_count,
               COALESCE(standalone_referrals.referral_count, 0) AS standalone_referral_count,
               joined.joined_appointment_count,
               COALESCE(standalone_appointments.appointment_count, 0) AS standalone_appointment_count
        FROM joined
        LEFT JOIN standalone_referrals ON joined.patient_id = standalone_referrals.patient_id
        LEFT JOIN standalone_appointments ON joined.patient_id = standalone_appointments.patient_id
        WHERE joined.joined_referral_count != COALESCE(standalone_referrals.referral_count, 0)
           OR joined.joined_appointment_count != COALESCE(standalone_appointments.appointment_count, 0)
    """)
    question_6_check
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Which completed appointments have more treatment minutes charged than their scheduled length?
    """)
    return


@app.cell
def _(ask):
    question_7 = ask("""
        SELECT appointments.appointment_id,
               appointments.length_minutes,
               SUM(appointment_treatments.minutes_spent) AS total_minutes_spent
        FROM appointments
        JOIN appointment_treatments ON appointments.appointment_id = appointment_treatments.appointment_id
        WHERE appointments.status = 'completed'
        GROUP BY appointments.appointment_id, appointments.length_minutes
        HAVING SUM(appointment_treatments.minutes_spent) > appointments.length_minutes
        ORDER BY appointments.appointment_id
    """)
    question_7
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Are any therapists double-booked with overlapping appointments, even when they don't start at the exact same time?
    """)
    return


@app.cell
def _(ask):
    question_8 = ask("""
        SELECT a.appointment_id AS appointment_1,
               b.appointment_id AS appointment_2,
               a.therapist_id,
               a.start_datetime AS start_1,
               a.start_datetime + (a.length_minutes || ' minutes')::INTERVAL AS end_1,
               b.start_datetime AS start_2
        FROM appointments a
        JOIN appointments b
            ON a.therapist_id = b.therapist_id
           AND a.appointment_id < b.appointment_id
           AND b.start_datetime < a.start_datetime + (a.length_minutes || ' minutes')::INTERVAL
           AND b.start_datetime > a.start_datetime
        ORDER BY a.therapist_id, a.start_datetime
    """)
    question_8
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    There are 177 overlapping appointment pairs across therapists that do not start at the exact same time, illustrating the exact schema limitation noted in the design choices: a standard UNIQUE constraint only blocks identical start-time duplicates and cannot prevent true time-range overlaps.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## How I Know These Numbers Are Right
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    To verify the accuracy of the query results, I cross-checked two separate answers using independent methods:

    1. **Question 4 (`times_given` vs. standalone `appointment_treatments` row count):** Summing the `times_given` column across all 10 treatments in `question_4` equals **4,470** ($499 + 539 + 493 + 655 + 524 + 485 + 631 + 644 + 0 + 0$), which matches a direct `SELECT COUNT(*) FROM appointment_treatments` query on the raw table—confirming the `LEFT JOIN` neither dropped treatments nor inflated counts.
    2. **Question 6 (`appointment_count` and `referral_count` vs. standalone table counts):** Summing `appointment_count` across all 300 patients in `question_6` equals **3,200**, and summing `referral_count` equals **113** (matching `question_6_check`, which returned 0 mismatches against standalone `GROUP BY` counts on `appointments` and `referrals`). This confirms that `COUNT(DISTINCT ...)` prevented any fan-out double-counting across the three-table join.
    """)
    return


@app.cell
def _(ask, question_4):
    question_4["times_given"].sum(), ask("SELECT COUNT(*) AS total FROM appointment_treatments")["total"][0]
    return


@app.cell
def _(question_6):
    question_6["referral_count"].sum(), question_6["appointment_count"].sum()
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Working with the Agent
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    When building the dataset in `make_data.py`, the AI originally generated treatment durations (`minutes_spent`) in `appointment_treatments` without checking them against each appointment's scheduled `length_minutes`. When I ran **Question 7** (`question_7` cell) to find completed appointments where charged treatment minutes exceeded the scheduled length, the query returned **1,039 rows** instead of the **2 intentional edge cases** designed into the dataset. I caught the discrepancy, had the agent update `make_data.py` to cap generated `minutes_spent` within the appointment's scheduled length (except for the 2 deliberate test cases), rebuilt `database.duckdb`, and re-ran `question_7` to verify that it returned **exactly 2 rows** (`appointment_id` 1 and 2, each with 50 minutes charged on a 30-minute appointment).
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Reading it Back
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    For this exercise, I selected **Question 6** ("How many referrals and appointments does each patient have, verified against counting each table on its own?").

    * **Prediction:** I predicted a raw row count of **3,220 rows** before grouping. My reasoning was that using a `LEFT JOIN` from `patients` to `referrals` and then to `appointments` preserves all 300 patients in the dataset. Because every patient in this database has at most 1 referral ($R$ is either 0 or 1), there is no fan-out multiplication blowing up the row count ($1 \times A = A$). Specifically, all 3,200 appointments produce exactly 1 row each (3,200 rows total), and the 20 patients with zero appointments (who each have 1 referral) are kept in the dataset via the `LEFT JOIN` with `NULL` appointment values, adding 20 rows ($3,200 + 20 = 3,220$).
    * **Verification:** When I ran the raw join without grouping (`SELECT COUNT(*) FROM patients LEFT JOIN referrals ON ... LEFT JOIN appointments ON ...`), it returned **exactly 3,220 rows**, confirming my prediction was spot on.
    * **Meaning of One Row:** One row in this raw pre-grouped result represents a single patient paired with either one of their appointments (along with their single referral record if present, or `NULL` if none) or, for patients with zero appointments, a single row representing their referral record paired with `NULL` appointment fields.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Going Further: Therapist Revenue Visualization
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    To make last month's therapist performance easier to compare visually, I built an interactive bar chart of completed-appointment revenue from **Question 1** with both axes titled and formatted tooltips. The chart highlights how Jessica Anderson ($3,466.71) and Joseph Allen ($3,237.93) led the clinic, while Linda Johnson ($2,376.35) trailed the group.
    """)
    return


@app.cell
def _(pl, question_1):
    question_1_for_chart = question_1.with_columns(pl.col("revenue").cast(pl.Float64)).to_pandas()
    return (question_1_for_chart,)


@app.cell
def _(mo, question_1_for_chart):
    import altair as alt

    revenue_chart = (
        alt.Chart(question_1_for_chart)
         .mark_bar(color="#2b6cb0")
        .encode(
            x=alt.X(
                "therapist_name:N",
                sort="-y",
                title="Therapist",
                axis=alt.Axis(labelAngle=0),
            ),
            y=alt.Y(
                "revenue:Q",
                title="Last Month Revenue ($)",
                axis=alt.Axis(format="$,.0f"),
            ),
            tooltip=[
                alt.Tooltip("therapist_name:N", title="Therapist"),
                alt.Tooltip("completed_appointments:Q", title="Completed Appointments"),
                alt.Tooltip("revenue:Q", title="Revenue", format="$,.2f"),
            ],
        )
        .properties(
            title="Completed Appointment Revenue by Therapist (Last Month)",
            width=600,
            height=350,
        )
    )

    mo.ui.altair_chart(revenue_chart)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Time Spent
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    This took a about 5-6 hours of work
    """)
    return


if __name__ == "__main__":
    app.run()
