import streamlit as st
import pandas as pd
import numpy as np
from decimal import Decimal, ROUND_HALF_UP
import json
import uuid
import math

# ==============================================================================
# CONFIGURATION & CONSTANTS (PATHWAY NUR-4: AP STATISTICS | NURSING, ADVANCED)
# ==============================================================================
TEAM_ID = "RachelNursing"
COURSE = "AP Statistics"
PATHWAY_ID = "NUR-4"
DEFAULT_LEVEL = "Advanced"

OFFERINGS = [
    {"offering_id": "OFF-1", "name": "General wellness education workshop", "is_primary": True},
    {"offering_id": "OFF-2", "name": "Caregiver information session", "is_primary": False},
    {"offering_id": "OFF-3", "name": "First-aid awareness demonstration", "is_primary": False},
]

def to_dec(val) -> Decimal:
    return Decimal(str(val)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

def fmt_usd(val: Decimal) -> str:
    return f"${val:,.2f}"

def norm_cdf(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))

# ==============================================================================
# DETERMINISTIC ALGORITHM & LEDGER ENGINE
# ==============================================================================
def get_default_state() -> dict:
    return {
        "team_id": TEAM_ID,
        "course": COURSE,
        "pathway_id": PATHWAY_ID,
        "snapshot_id": f"SNAP-{uuid.uuid4().hex[:8].upper()}",
        "state_version": 1,
        "simulation_date": "2027-01-31",
        "base_period": "monthly",
        "working_days": 20,
        "currency": "USD",
        "level_by_skill": {
            "Study Design & Experimental Inference": DEFAULT_LEVEL
        },
        "random_seed": 2027,
        "parameters": {
            "base_price": "25.00",
            "D0": 80,
            "staff_hours": 30.0,
            "hours_per_unit": 0.5,
            "venue_seats": 60,
            "no_show_rate": 0.0,
            "satisfaction_mean": 4.0,
            "ad_cost": "0.00",
            "refund_amount": "0.00",
            "loan_principal": "0.00",
            "interest": "0.00",
            "additional_capex": "0.00",
            "extra_accessibility": "0.00",
        },
        "startup_financing": {
            "owner_contribution": "6000.00",
            "equipment_assets": "1500.00",
            "pre_opening_expense": "500.00",
            "opening_inventory": "0.00",
            "opening_cash": "4000.00",
            "opening_retained_earnings": "-500.00",
            "loan_balance": "0.00",
        },
        "variable_cost_lines": {
            "educator_delivery": "2.00",
            "materials": "2.00",
            "cleaning_consumables": "1.00",
        },
        "fixed_cost_lines": {
            "venue": "250.00",
            "scheduling_software": "100.00",
            "accessibility_support": "200.00",
            "admin_insurance_assumption": "150.00",
        },
        "assumptions": [
            "Fictional nonclinical health education simulation only; no medical diagnosis or clinical treatment.",
            "Revenue and per-seat variable costs apply strictly to attended seats (sold = attended).",
            "Unmet demand is lost demand (no backlog carried over).",
            "Simplified accrual basis with immediate customer payment; taxes and depreciation excluded at baseline."
        ],
        "sources": [
            {"id": "SRC-1", "title": "Career Venture Lab Student Handbook (Nov 2026) - Pathway NUR-4", "type": "supplied"}
        ],
        "offerings": OFFERINGS,
        "ledger": [],
        "processed_run_ids": [],
        "campaigns": [],
        "decisions": [],
        "ai_recommendations": []
    }

def compute_monthly_step(
    params: dict,
    var_lines: dict,
    fix_lines: dict,
    requested: int,
    opening_cash: Decimal,
    loan_balance: Decimal,
    equipment_assets: Decimal,
    retained_earnings: Decimal,
    fixture_mode: bool = False,
    capacity_override: int | None = None
) -> dict:
    """Deterministic NUR-4 monthly calculation engine using Decimal precision."""
    price = to_dec(params["base_price"])
    staff_hours = float(params["staff_hours"])
    hours_per_unit = float(params["hours_per_unit"])
    venue_seats = int(params["venue_seats"])
    no_show_rate = float(params["no_show_rate"])

    if fixture_mode and capacity_override is not None:
        educator_cap = capacity_override
        venue_cap = capacity_override
        raw_capacity = capacity_override
        bottleneck = "Fixture Capacity Override"
    else:
        educator_cap = math.floor(staff_hours / hours_per_unit) if hours_per_unit > 0 else 0
        venue_cap = venue_seats
        raw_capacity = min(educator_cap, venue_cap)
        if educator_cap < venue_cap:
            bottleneck = f"Educator Hours ({educator_cap} seats)"
        elif venue_cap < educator_cap:
            bottleneck = f"Venue Seats ({venue_cap} seats)"
        else:
            bottleneck = f"Balanced ({raw_capacity} seats)"

    booked = min(int(requested), raw_capacity)
    attended = math.floor(booked * (1.0 - no_show_rate))
    sold = attended
    lost_demand = max(0, int(requested) - sold)

    var_per_unit = sum(to_dec(v) for v in var_lines.values())
    fix_total = sum(to_dec(v) for v in fix_lines.values()) + to_dec(params.get("extra_accessibility", "0.00"))
    ad_cost = to_dec(params.get("ad_cost", "0.00"))
    refunds = to_dec(params.get("refund_amount", "0.00"))
    interest = to_dec(params.get("interest", "0.00"))
    principal = to_dec(params.get("loan_principal", "0.00"))
    capex = to_dec(params.get("additional_capex", "0.00"))

    gross_revenue = (price * Decimal(sold)).quantize(Decimal("0.01"))
    net_revenue = gross_revenue - refunds
    variable_expense = (var_per_unit * Decimal(sold)).quantize(Decimal("0.01"))
    operating_profit = net_revenue - variable_expense - fix_total - ad_cost
    net_profit = operating_profit - interest

    closing_cash = (
        opening_cash
        + net_revenue
        - variable_expense
        - fix_total
        - ad_cost
        - interest
        - principal
        - capex
    )
    closing_loan = max(Decimal("0.00"), loan_balance - principal)
    closing_equipment = equipment_assets + capex
    closing_retained_earnings = retained_earnings + net_profit

    utilization = (booked / raw_capacity * 100.0) if raw_capacity > 0 else 0.0

    return {
        "requested": int(requested),
        "educator_cap": educator_cap,
        "venue_cap": venue_cap,
        "capacity": raw_capacity,
        "bottleneck": bottleneck,
        "booked": booked,
        "attended": attended,
        "sold": sold,
        "lost_demand": lost_demand,
        "utilization_pct": round(utilization, 2),
        "var_per_unit": var_per_unit,
        "gross_revenue": gross_revenue,
        "refunds": refunds,
        "net_revenue": net_revenue,
        "variable_expense": variable_expense,
        "fixed_expense": fix_total,
        "ad_cost": ad_cost,
        "total_operating_expense": variable_expense + fix_total + ad_cost,
        "operating_profit": operating_profit,
        "interest": interest,
        "principal": principal,
        "capex": capex,
        "net_profit": net_profit,
        "opening_cash": opening_cash,
        "closing_cash": closing_cash,
        "closing_loan": closing_loan,
        "closing_equipment": closing_equipment,
        "closing_retained_earnings": closing_retained_earnings,
    }

def get_current_balances(state: dict) -> dict:
    fin = state["startup_financing"]
    cash = to_dec(fin["opening_cash"])
    equipment = to_dec(fin["equipment_assets"])
    debt = to_dec(fin.get("loan_balance", "0.00"))
    equity = to_dec(fin["owner_contribution"])
    retained = to_dec(fin["opening_retained_earnings"])

    for t in state["ledger"]:
        amt = to_dec(t["amount"])
        etype = t["event_type"]
        cash += amt
        if etype in ("revenue", "refund", "variable_expense", "fixed_expense", "marketing_expense", "interest_expense"):
            retained += amt
        elif etype == "principal_repayment":
            debt = max(Decimal("0.00"), debt + amt)
        elif etype == "capex":
            equipment += (-amt)
        elif etype == "loan_proceeds":
            debt += amt
        elif etype == "owner_contribution":
            equity += amt

    return {
        "cash": cash,
        "equipment": equipment,
        "debt": debt,
        "equity": equity,
        "retained_earnings": retained,
        "total_assets": cash + equipment,
        "total_liabilities_and_equity": debt + equity + retained
    }

def commit_simulation_period(state: dict, sim_date: str, requested: int, run_id: str, fixture_mode: bool = False, capacity_override: int | None = None) -> tuple[bool, str]:
    """Commits one simulation step to the dated ledger with duplicate run_id protection."""
    if run_id in state["processed_run_ids"]:
        return False, f"Rejected duplicate run_id '{run_id}'. No duplicate transactions recorded."

    balances = get_current_balances(state)
    res = compute_monthly_step(
        params=state["parameters"],
        var_lines=state["variable_cost_lines"],
        fix_lines=state["fixed_cost_lines"],
        requested=requested,
        opening_cash=balances["cash"],
        loan_balance=balances["debt"],
        equipment_assets=balances["equipment"],
        retained_earnings=balances["retained_earnings"],
        fixture_mode=fixture_mode,
        capacity_override=capacity_override
    )

    v_next = state["state_version"] + 1
    txns = []

    def add_txn(event_type: str, category: str, amount: Decimal, qty: int = 0, unit_price: Decimal = Decimal("0.00"), campaign_id: str = "", financing_type: str = ""):
        if amount == Decimal("0.00") and event_type != "zero_activity_marker":
            return
        txns.append({
            "transaction_id": f"TXN-{uuid.uuid4().hex[:8].upper()}",
            "run_id": run_id,
            "date": sim_date,
            "event_type": event_type,
            "category": category,
            "amount": str(amount),
            "quantity": qty,
            "unit_price": str(unit_price),
            "offering_id": "OFF-1",
            "campaign_id": campaign_id,
            "financing_type": financing_type,
            "state_version": v_next,
            "meta": {
                "requested": res["requested"],
                "booked": res["booked"],
                "attended": res["attended"],
                "capacity": res["capacity"],
                "fixture_mode": fixture_mode
            }
        })

    add_txn("revenue", "Workshop Seat Sales", res["gross_revenue"], res["sold"], to_dec(state["parameters"]["base_price"]))
    if res["refunds"] > Decimal("0.00"):
        add_txn("refund", "Customer Refunds", -res["refunds"], 0, Decimal("0.00"))
    add_txn("variable_expense", "Per-Seat Delivery & Materials", -res["variable_expense"], res["sold"], res["var_per_unit"])
    add_txn("fixed_expense", "Monthly Operating Fixed Costs", -res["fixed_expense"], 1, res["fixed_expense"])
    if res["ad_cost"] > Decimal("0.00"):
        add_txn("marketing_expense", "Own-Business Advertising", -res["ad_cost"], 1, res["ad_cost"], campaign_id=f"CMP-{sim_date}")
    if res["interest"] > Decimal("0.00"):
        add_txn("interest_expense", "Loan Interest Expense", -res["interest"], 0, Decimal("0.00"), financing_type="interest")
    if res["principal"] > Decimal("0.00"):
        add_txn("principal_repayment", "Loan Principal Repayment", -res["principal"], 0, Decimal("0.00"), financing_type="principal")
    if res["capex"] > Decimal("0.00"):
        add_txn("capex", "Equipment Capital Outflow", -res["capex"], 0, Decimal("0.00"), financing_type="capex")
    if not txns:
        add_txn("zero_activity_marker", "Zero Activity Period", Decimal("0.00"), 0, Decimal("0.00"))

    state["ledger"].extend(txns)
    state["processed_run_ids"].append(run_id)
    state["state_version"] = v_next
    state["simulation_date"] = sim_date
    state["snapshot_id"] = f"SNAP-{uuid.uuid4().hex[:8].upper()}"
    return True, f"Committed period {sim_date} (run_id={run_id}) -> state_version v{v_next}."

# ==============================================================================
# AP STATISTICS SYNTHETIC EXPERIMENT & INFERENCE ENGINE (SHARED GENERATOR)
# ==============================================================================
@st.cache_data
def generate_synthetic_experiment(seed: int = 2027) -> pd.DataFrame:
    """Exact shared generator from Student Handbook p. 72."""
    rng = np.random.default_rng(seed)
    group = np.array(["A"] * 40 + ["B"] * 40)
    success = np.r_[
        rng.permutation([1] * 12 + [0] * 28),
        rng.permutation([1] * 20 + [0] * 20)
    ]
    experiment = pd.DataFrame({
        "prospect_id": [f"P{i:03d}" for i in range(1, 81)],
        "message": group,
        "converted": success
    })
    experiment = experiment.iloc[rng.permutation(80)].reset_index(drop=True)
    return experiment

def compute_two_prop_inference(df: pd.DataFrame) -> dict:
    nA = int((df["message"] == "A").sum())
    xA = int(df.loc[df["message"] == "A", "converted"].sum())
    nB = int((df["message"] == "B").sum())
    xB = int(df.loc[df["message"] == "B", "converted"].sum())

    pA = xA / nA
    pB = xB / nB
    diff = pB - pA

    unpooled_se = math.sqrt((pA * (1 - pA) / nA) + (pB * (1 - pB) / nB))
    z_crit = 1.959963984540054  # 95% two-sided normal critical value
    ci_low = diff - z_crit * unpooled_se
    ci_high = diff + z_crit * unpooled_se

    p_pool = (xA + xB) / (nA + nB)
    pooled_se = math.sqrt(p_pool * (1 - p_pool) * (1 / nA + 1 / nB))
    z_stat = diff / pooled_se if pooled_se > 0 else 0.0
    p_val = 2.0 * (1.0 - norm_cdf(abs(z_stat)))

    return {
        "nA": nA, "xA": xA, "pA": pA,
        "nB": nB, "xB": xB, "pB": pB,
        "diff": diff,
        "unpooled_se": unpooled_se,
        "ci_95": (ci_low, ci_high),
        "p_pool": p_pool,
        "pooled_se": pooled_se,
        "z_stat": z_stat,
        "p_val": p_val,
        "large_counts_ok": all(v >= 10 for v in [xA, nA - xA, xB, nB - xB])
    }

def run_power_simulation(pA: float, pB_true: float, n_per_group: int, alpha: float = 0.05, n_sims: int = 2000, seed: int = 2027) -> float:
    rng = np.random.default_rng(seed)
    xA = rng.binomial(n_per_group, pA, size=n_sims)
    xB = rng.binomial(n_per_group, pB_true, size=n_sims)
    pA_hat = xA / n_per_group
    pB_hat = xB / n_per_group
    p_pool = (xA + xB) / (2 * n_per_group)
    valid = (p_pool > 0) & (p_pool < 1)
    se = np.zeros(n_sims)
    se[valid] = np.sqrt(p_pool[valid] * (1 - p_pool[valid]) * (2 / n_per_group))
    z = np.zeros(n_sims)
    z[valid] = (pB_hat[valid] - pA_hat[valid]) / se[valid]
    z_crit_map = {0.01: 2.575829, 0.05: 1.959964, 0.10: 1.644854}
    z_crit = z_crit_map.get(alpha, 1.959964)
    rejections = np.abs(z) >= z_crit
    return float(np.mean(rejections))

# ==============================================================================
# STREAMLIT APP INITIALIZATION & SIDEBAR STATE PERSISTENCE
# ==============================================================================
st.set_page_config(
    page_title="Career Venture Lab | RachelNursing (NUR-4)",
    layout="wide",
    initial_sidebar_state="expanded"
)

if "sim_state" not in st.session_state:
    st.session_state.sim_state = get_default_state()

state = st.session_state.sim_state

with st.sidebar:
    st.title("Career Venture Lab")
    st.caption(f"Team: **{state['team_id']}** | Pathway: **{state['pathway_id']}**")
    st.markdown(f"**Course:** {state['course']}")
    selected_level = st.selectbox(
        "Challenge Level (Teacher-Approved)",
        ["Foundation", "Applied", "Advanced"],
        index=["Foundation", "Applied", "Advanced"].index(state["level_by_skill"]["Study Design & Experimental Inference"])
    )
    if selected_level != state["level_by_skill"]["Study Design & Experimental Inference"]:
        state["level_by_skill"]["Study Design & Experimental Inference"] = selected_level
        state["state_version"] += 1
        state["snapshot_id"] = f"SNAP-{uuid.uuid4().hex[:8].upper()}"

    st.divider()
    st.subheader("State & Persistence (Stage 1)")
    st.text(f"Snapshot: {state['snapshot_id']}")
    st.text(f"Version:  v{state['state_version']}")
    st.text(f"Sim Date: {state['simulation_date']}")

    snapshot_json = json.dumps(state, indent=2)
    st.download_button(
        label="Export Snapshot JSON",
        data=snapshot_json,
        file_name=f"{state['team_id']}_{state['pathway_id']}_v{state['state_version']}.json",
        mime="application/json",
        use_container_width=True
    )

    uploaded_json = st.file_uploader("Restore / Import Snapshot JSON", type=["json"])
    if uploaded_json is not None:
        try:
            imported = json.load(uploaded_json)
            required_keys = {"team_id", "course", "pathway_id", "snapshot_id", "state_version", "parameters", "ledger"}
            if not required_keys.issubset(imported.keys()):
                st.error("Import Rejected: Missing required schema fields.")
            elif imported.get("team_id") != TEAM_ID:
                st.error(f"Import Rejected: Team ID mismatch ('{imported.get('team_id')}' != '{TEAM_ID}').")
            elif imported.get("pathway_id") != PATHWAY_ID:
                st.error(f"Import Rejected: Pathway mismatch ('{imported.get('pathway_id')}' != '{PATHWAY_ID}').")
            else:
                if st.button("Confirm Restore State", type="primary", use_container_width=True):
                    st.session_state.sim_state = imported
                    st.success(f"Restored snapshot {imported['snapshot_id']} (v{imported['state_version']}).")
                    st.rerun()
        except Exception as e:
            st.error(f"Invalid JSON file: {e}")

    if st.button("Reset to Baseline Defaults", use_container_width=True):
        st.session_state.sim_state = get_default_state()
        st.rerun()

# ==============================================================================
# HEADER & PERSISTENT MATH SKILLS PANEL
# ==============================================================================
st.header("Nurse-Led Health Education Simulation — `RachelNursing` (`NUR-4`)")
st.info(
    "**Simulation Guardrail:** Fictional nonclinical health education venture only. "
    "Do not diagnose, recommend medical treatment, infer health outcomes from attendance/satisfaction, "
    "or enter real patient/student data."
)

with st.expander(f"Persistent Math Skills & Challenge Level Panel — {COURSE} ({selected_level} Level)", expanded=True):
    mcol1, mcol2, mcol3 = st.columns([1.2, 1.5, 1.3])
    with mcol1:
        st.markdown("**Selected Course & Skill**")
        st.write(f"- **Course:** {COURSE}")
        st.write("- **Named Skill:** Study Design, Two-Proportion Inference & Sensitivity Simulation")
        st.write(f"- **Approved Level:** `{selected_level}`")
        st.write("- **Primary Offering:** General wellness education workshop ($25/seat)")
    with mcol2:
        st.markdown("**Equations, Units & Domain**")
        st.latex(r"\text{booked} = \min\left(\text{req}, \left\lfloor\frac{\text{staff\_hours}}{0.5}\right\rfloor, \text{venue\_seats}\right)")
        st.latex(r"\text{attended} = \lfloor \text{booked} \times (1 - \text{no\_show\_rate}) \rfloor, \quad \hat{p}_B - \hat{p}_A")
        st.write("- **Units:** Seats/month; USD ($); conversion proportion $p \in [0, 1]$.")
    with mcol3:
        st.markdown("**Level Task & Statistical Conditions**")
        if selected_level == "Foundation":
            st.write("Analyze 80 synthetic invitation records ($n_A=40, n_B=40$); compute counts, proportions, and $\hat{p}_B - \hat{p}_A$.")
        elif selected_level == "Applied":
            st.write("Construct 95% two-proportion $z$-interval and pooled $z$-test for $H_0: p_B = p_A$; check random assignment, independence, and large counts ($n\hat{p} \ge 10, n(1-\hat{p}) \ge 10$).")
        else:
            st.write("Run Monte Carlo power/sample-size sensitivity simulations and compare confidence-bound conversion economics without conflating CIs with sales forecast bands.")

# ==============================================================================
# NAVIGATION TABS (STAGE 1 COMPLETE + HONEST STAGE 2-4 ROADMAP)
# ==============================================================================
tabs = st.tabs([
    "1. Overview & Linked Visuals",
    "2. Inputs, Financing & Ledger",
    "3. AP Statistics Lab (Advanced)",
    "4. Fixture & Acceptance Tests",
    "5. Stages 2-4 Roadmap"
])

balances = get_current_balances(state)
params = state["parameters"]
preview_step = compute_monthly_step(
    params=params,
    var_lines=state["variable_cost_lines"],
    fix_lines=state["fixed_cost_lines"],
    requested=int(params["D0"]),
    opening_cash=balances["cash"],
    loan_balance=balances["debt"],
    equipment_assets=balances["equipment"],
    retained_earnings=balances["retained_earnings"],
    fixture_mode=False
)

# ------------------------------------------------------------------------------
# TAB 1: OVERVIEW & LINKED VISUALS
# ------------------------------------------------------------------------------
with tabs[0]:
    st.subheader("Current Business Snapshot & Balance Reconciliation")
    k1, k2, k3, k4, k5 = st.columns(5)
    k1.metric("Spendable Cash", fmt_usd(balances["cash"]), delta="Warning < $800" if balances["cash"] < Decimal("800") else "Healthy Reserve")
    k2.metric("Monthly Capacity", f"{preview_step['capacity']} seats", delta=preview_step["bottleneck"])
    k3.metric("Baseline Attended/Sold", f"{preview_step['sold']} seats", delta=f"-{preview_step['lost_demand']} unserved")
    k4.metric("Projected Monthly Profit", fmt_usd(preview_step["net_profit"]))
    k5.metric("Ledger Entries", len(state["ledger"]), delta=f"State v{state['state_version']}")

    st.divider()
    st.subheader("Linked Cost-Volume-Profit & Capacity Analysis (Projected Scenario)")
    sc_col1, sc_col2 = st.columns([1, 2])
    with sc_col1:
        sim_price = st.slider("Scenario Ticket Price ($/seat)", min_value=5, max_value=60, value=int(float(params["base_price"])), step=1)
        sim_noshow = st.slider("Scenario No-Show Rate", min_value=0.0, max_value=0.50, value=float(params["no_show_rate"]), step=0.05)
        sim_venue = st.slider("Scenario Venue Seats (Disruption = 48)", min_value=20, max_value=100, value=int(params["venue_seats"]), step=2)

        temp_params = dict(params)
        temp_params["base_price"] = str(sim_price)
        temp_params["no_show_rate"] = sim_noshow
        temp_params["venue_seats"] = sim_venue

        q_grid = list(range(0, 101, 5))
        rows = []
        for q in q_grid:
            r = compute_monthly_step(
                temp_params, state["variable_cost_lines"], state["fixed_cost_lines"],
                requested=q, opening_cash=balances["cash"], loan_balance=balances["debt"],
                equipment_assets=balances["equipment"], retained_earnings=balances["retained_earnings"]
            )
            rows.append({
                "Requested Seats": q,
                "Booked Seats": r["booked"],
                "Attended (Sold)": r["sold"],
                "Capacity Cap": r["capacity"],
                "Revenue ($)": float(r["net_revenue"]),
                "Total Expense ($)": float(r["total_operating_expense"]),
                "Operating Profit ($)": float(r["operating_profit"]),
                "Feasible?": "Yes" if q <= r["capacity"] else "Capped"
            })
        cvp_df = pd.DataFrame(rows)
        st.dataframe(cvp_df, use_container_width=True, height=340)

    with sc_col2:
        chart_df = cvp_df.set_index("Requested Seats")[["Revenue ($)", "Total Expense ($)", "Operating Profit ($)"]]
        st.line_chart(chart_df, height=400)
        cap_val = cvp_df["Capacity Cap"].iloc[0]
        st.caption(
            f"Assumptions: Price=${sim_price}/seat, Variable=${preview_step['var_per_unit']}/attended seat, "
            f"Fixed=${preview_step['fixed_expense']}/mo, No-Show={sim_noshow:.0%}, Capacity Cap={cap_val} seats, Break-Even Line = $0. "
            "Projections do not alter the actual ledger."
        )

# ------------------------------------------------------------------------------
# TAB 2: INPUTS, FINANCING & LEDGER
# ------------------------------------------------------------------------------
with tabs[1]:
    st.subheader("Startup Financing & Editable Operational Parameters")
    col_a, col_b, col_c = st.columns(3)

    with col_a:
        st.markdown("**Startup Balance Sheet (Fictional Defaults)**")
        fin = state["startup_financing"]
        st.write(f"- Owner Contribution: **{fmt_usd(to_dec(fin['owner_contribution']))}**")
        st.write(f"- Equipment Assets: **{fmt_usd(to_dec(fin['equipment_assets']))}** (Capitalized)")
        st.write(f"- Pre-Opening Expense: **{fmt_usd(to_dec(fin['pre_opening_expense']))}**")
        st.write(f"- Post-Startup Opening Cash: **{fmt_usd(to_dec(fin['opening_cash']))}**")
        st.write(f"- Opening Retained Earnings: **{fmt_usd(to_dec(fin['opening_retained_earnings']))}**")
        st.markdown("**Current Live Balance Sheet Check**")
        st.write(f"- Cash + Equipment = **{fmt_usd(balances['total_assets'])}**")
        st.write(f"- Debt + Equity + Retained = **{fmt_usd(balances['total_liabilities_and_equity'])}**")

    with col_b:
        st.markdown("**Operational & Demand Parameters**")
        new_price = st.number_input("Base Price ($/attended seat)", min_value=1.0, value=float(params["base_price"]), step=1.0)
        new_d0 = st.number_input("Baseline Requested Demand D0 (seats/mo)", min_value=0, value=int(params["D0"]), step=5)
        new_staff_hrs = st.number_input("Educator Staff Hours/Month", min_value=0.0, value=float(params["staff_hours"]), step=1.0)
        new_hrs_unit = st.number_input("Hours per Workshop Seat", min_value=0.1, value=float(params["hours_per_unit"]), step=0.1)
        new_venue = st.number_input("Venue Seats/Month", min_value=0, value=int(params["venue_seats"]), step=5)
        new_noshow = st.number_input("No-Show Rate [0.0 to 1.0]", min_value=0.0, max_value=1.0, value=float(params["no_show_rate"]), step=0.05)

    with col_c:
        st.markdown("**Unit Variable & Monthly Fixed Costs**")
        v_edu = st.number_input("Variable: Educator Delivery ($/seat)", min_value=0.0, value=float(state["variable_cost_lines"]["educator_delivery"]), step=0.5)
        v_mat = st.number_input("Variable: Materials ($/seat)", min_value=0.0, value=float(state["variable_cost_lines"]["materials"]), step=0.5)
        v_cln = st.number_input("Variable: Cleaning Consumables ($/seat)", min_value=0.0, value=float(state["variable_cost_lines"]["cleaning_consumables"]), step=0.5)
        f_ven = st.number_input("Fixed: Venue ($/mo)", min_value=0.0, value=float(state["fixed_cost_lines"]["venue"]), step=10.0)
        f_sw = st.number_input("Fixed: Scheduling Software ($/mo)", min_value=0.0, value=float(state["fixed_cost_lines"]["scheduling_software"]), step=10.0)
        f_acc = st.number_input("Fixed: Accessibility Support ($/mo)", min_value=0.0, value=float(state["fixed_cost_lines"]["accessibility_support"]), step=10.0)
        f_adm = st.number_input("Fixed: Admin & Insurance ($/mo)", min_value=0.0, value=float(state["fixed_cost_lines"]["admin_insurance_assumption"]), step=10.0)
        new_ad = st.number_input("Period Advertising Cost ($)", min_value=0.0, value=float(params["ad_cost"]), step=25.0)

    if st.button("Save Parameter Changes (Updates Scenario State)", type="secondary"):
        params["base_price"] = str(to_dec(new_price))
        params["D0"] = int(new_d0)
        params["staff_hours"] = float(new_staff_hrs)
        params["hours_per_unit"] = float(new_hrs_unit)
        params["venue_seats"] = int(new_venue)
        params["no_show_rate"] = float(new_noshow)
        params["ad_cost"] = str(to_dec(new_ad))
        state["variable_cost_lines"] = {
            "educator_delivery": str(to_dec(v_edu)),
            "materials": str(to_dec(v_mat)),
            "cleaning_consumables": str(to_dec(v_cln)),
        }
        state["fixed_cost_lines"] = {
            "venue": str(to_dec(f_ven)),
            "scheduling_software": str(to_dec(f_sw)),
            "accessibility_support": str(to_dec(f_acc)),
            "admin_insurance_assumption": str(to_dec(f_adm)),
        }
        state["state_version"] += 1
        state["snapshot_id"] = f"SNAP-{uuid.uuid4().hex[:8].upper()}"
        st.success("Parameters updated in state.")
        st.rerun()

    st.divider()
    st.subheader("Advance Simulation One Period (Commit to Dated Ledger)")
    c1, c2, c3, c4 = st.columns(4)
    step_date = c1.text_input("Period End Date (YYYY-MM-DD)", value="2027-01-31")
    step_req = c2.number_input("Requested Workshop Seats", min_value=0, value=int(params["D0"]), step=1)
    step_run_id = c3.text_input("Unique Run ID (Duplicate Protection)", value=f"RUN-{step_date}-01")
    if c4.button("Approve & Commit Period to Ledger", type="primary"):
        ok, msg = commit_simulation_period(state, step_date, int(step_req), step_run_id.strip())
        if ok:
            st.success(msg)
            st.rerun()
        else:
            st.error(msg)

    st.subheader("Dated Event Ledger")
    if state["ledger"]:
        ledger_df = pd.DataFrame(state["ledger"])
        st.dataframe(ledger_df.drop(columns=["meta"]), use_container_width=True)
        csv_data = ledger_df.drop(columns=["meta"]).to_csv(index=False)
        st.download_button("Download Ledger CSV", data=csv_data, file_name=f"{TEAM_ID}_ledger_v{state['state_version']}.csv", mime="text/csv")
    else:
        st.info("No transactions committed yet. Use 'Approve & Commit Period to Ledger' above or run the Fixture Suite in Tab 4.")

# ------------------------------------------------------------------------------
# TAB 3: AP STATISTICS LAB (ADVANCED LEVEL)
# ------------------------------------------------------------------------------
with tabs[2]:
    st.subheader("AP Statistics: Synthetic Invitation Experiment & Power Sensitivity (Advanced)")
    st.warning(
        "**Synthetic Data Disclosure:** This dataset (`experiment.csv`, seed `2027`, $N=80$) is a fictional randomized invitation experiment "
        "where conversion = an invited learner attending a workshop. It is **not** actual market evidence and does **not** automatically change ledger sales."
    )

    exp_df = generate_synthetic_experiment(2027)
    inf = compute_two_prop_inference(exp_df)

    s1, s2, s3, s4 = st.columns(4)
    s1.metric("Message A Attendance", f"{inf['xA']}/{inf['nA']} ({inf['pA']:.2%})")
    s2.metric("Message B Attendance", f"{inf['xB']}/{inf['nB']} ({inf['pB']:.2%})")
    s3.metric("Observed Effect (pB - pA)", f"{inf['diff']:+.4f}", delta=f"95% CI [{inf['ci_95'][0]:.4f}, {inf['ci_95'][1]:.4f}]")
    s4.metric("Two-Sided Pooled z-Test", f"z = {inf['z_stat']:.4f}", delta=f"p = {inf['p_val']:.5f}")

    st.markdown(
        f"**Condition Check:** Random assignment enforced via RNG seed `2027` ($n_A=40, n_B=40$). "
        f"Large counts satisfied: $x_A={inf['xA']} \ge 10$, $n_A-x_A={inf['nA']-inf['xA']} \ge 10$, "
        f"$x_B={inf['xB']} \ge 10$, $n_B-x_B={inf['nB']-inf['xB']} \ge 10$ (`{inf['large_counts_ok']}`). "
        "Because treatments were randomly assigned to the 80 synthetic prospects (not randomly sampled from a larger population), "
        "design supports **causal inference within the experiment**, not broad population generalization."
    )

    st.divider()
    st.markdown("### Advanced Task: Monte Carlo Power & Sample-Size Sensitivity Simulation")
    pcol1, pcol2 = st.columns([1, 2])
    with pcol1:
        true_lift = st.slider("Assumed True Lift (pB - pA)", min_value=0.05, max_value=0.35, value=0.20, step=0.01)
        alpha_level = st.selectbox("Significance Level (alpha)", [0.01, 0.05, 0.10], index=1)
        target_n = st.slider("Inspect Sample Size per Group (n)", min_value=20, max_value=250, value=40, step=10)
        est_power = run_power_simulation(0.30, 0.30 + true_lift, target_n, alpha=alpha_level, n_sims=1500, seed=2027)
        st.metric(f"Simulated Power at n={target_n}/group", f"{est_power:.1%}")
        st.caption("Confidence intervals estimate the plausible range for the treatment effect $p_B - p_A$, NOT a monthly sales forecast band.")

    with pcol2:
        n_grid = list(range(20, 221, 20))
        powers = [run_power_simulation(0.30, 0.30 + true_lift, n_val, alpha=alpha_level, n_sims=1000, seed=2027) for n_val in n_grid]
        pow_df = pd.DataFrame({
            "Sample Size per Group (n)": n_grid,
            "Simulated Power": powers,
            "80% Target Benchmark": [0.80] * len(n_grid)
        }).set_index("Sample Size per Group (n)")
        st.line_chart(pow_df, height=340)

    with st.expander("View & Export Synthetic experiment.csv (80 Rows)"):
        st.dataframe(exp_df, use_container_width=True, height=250)
        st.download_button("Download experiment.csv", data=exp_df.to_csv(index=False), file_name="experiment.csv", mime="text/csv")

# ------------------------------------------------------------------------------
# TAB 4: FIXTURE & ACCEPTANCE TESTS
# ------------------------------------------------------------------------------
with tabs[3]:
    st.subheader("NUR-4 Package Fixture & Acceptance Verification")
    st.markdown(
        "Replays `monthly_fixture.csv` in **Fixture-Test Mode** (using `capacity_override` from a clean `$4,000` opening cash reset) "
        "and verifies all handbook numerical checks."
    )

    fixture_rows = [
        {"month": "2027-01", "requested": 80, "capacity_override": 60, "ad_cost": "0.00", "exp_sold": 60, "exp_rev": "1500.00", "exp_exp": "1000.00", "exp_prof": "500.00", "exp_cash": "4500.00"},
        {"month": "2027-02", "requested": 88, "capacity_override": 60, "ad_cost": "100.00", "exp_sold": 60, "exp_rev": "1500.00", "exp_exp": "1100.00", "exp_prof": "400.00", "exp_cash": "4900.00"},
        {"month": "2027-03", "requested": 72, "capacity_override": 45, "ad_cost": "0.00", "exp_sold": 45, "exp_rev": "1125.00", "exp_exp": "925.00", "exp_prof": "200.00", "exp_cash": "5100.00"},
    ]

    if st.button("Run All NUR-4 Verification Checks", type="primary"):
        base = get_default_state()
        cash = to_dec(base["startup_financing"]["opening_cash"])
        debt = Decimal("0.00")
        equip = to_dec(base["startup_financing"]["equipment_assets"])
        ret = to_dec(base["startup_financing"]["opening_retained_earnings"])

        results_table = []
        all_passed = True

        for r in fixture_rows:
            p = dict(base["parameters"])
            p["ad_cost"] = r["ad_cost"]
            out = compute_monthly_step(
                p, base["variable_cost_lines"], base["fixed_cost_lines"],
                requested=r["requested"], opening_cash=cash, loan_balance=debt,
                equipment_assets=equip, retained_earnings=ret,
                fixture_mode=True, capacity_override=r["capacity_override"]
            )
            cash = out["closing_cash"]
            ret = out["closing_retained_earnings"]

            passed = (
                out["sold"] == r["exp_sold"]
                and out["net_revenue"] == to_dec(r["exp_rev"])
                and out["total_operating_expense"] == to_dec(r["exp_exp"])
                and out["operating_profit"] == to_dec(r["exp_prof"])
                and out["closing_cash"] == to_dec(r["exp_cash"])
            )
            all_passed = all_passed and passed
            results_table.append({
                "Test Case": f"Fixture {r['month']}",
                "Sold": f"{out['sold']} (exp {r['exp_sold']})",
                "Revenue": f"{fmt_usd(out['net_revenue'])} (exp ${r['exp_rev']})",
                "Total Expense": f"{fmt_usd(out['total_operating_expense'])} (exp ${r['exp_exp']})",
                "Profit": f"{fmt_usd(out['operating_profit'])} (exp ${r['exp_prof']})",
                "Closing Cash": f"{fmt_usd(out['closing_cash'])} (exp ${r['exp_cash']})",
                "Status": "PASS" if passed else "FAIL"
            })

        p_ns = dict(base["parameters"])
        p_ns["no_show_rate"] = 0.20
        out_ns = compute_monthly_step(
            p_ns, base["variable_cost_lines"], base["fixed_cost_lines"],
            requested=80, opening_cash=Decimal("4000.00"), loan_balance=Decimal("0.00"),
            equipment_assets=Decimal("1500.00"), retained_earnings=Decimal("-500.00"), fixture_mode=False
        )
        ns_pass = (
            out_ns["booked"] == 60
            and out_ns["attended"] == 48
            and out_ns["net_revenue"] == Decimal("1200.00")
            and out_ns["variable_expense"] == Decimal("240.00")
            and out_ns["operating_profit"] == Decimal("260.00")
        )
        all_passed = all_passed and ns_pass
        results_table.append({
            "Test Case": "No-Show Rate = 20%",
            "Sold": f"{out_ns['attended']} attended / {out_ns['booked']} booked",
            "Revenue": f"{fmt_usd(out_ns['net_revenue'])} (exp $1,200.00)",
            "Total Expense": f"{fmt_usd(out_ns['total_operating_expense'])} (exp $940.00)",
            "Profit": f"{fmt_usd(out_ns['operating_profit'])} (exp $260.00)",
            "Closing Cash": fmt_usd(out_ns["closing_cash"]),
            "Status": "PASS" if ns_pass else "FAIL"
        })

        out_zero = compute_monthly_step(
            base["parameters"], base["variable_cost_lines"], base["fixed_cost_lines"],
            requested=0, opening_cash=Decimal("4000.00"), loan_balance=Decimal("0.00"),
            equipment_assets=Decimal("1500.00"), retained_earnings=Decimal("-500.00"), fixture_mode=False
        )
        zero_pass = (out_zero["net_revenue"] == Decimal("0.00") and out_zero["operating_profit"] == Decimal("-700.00"))
        all_passed = all_passed and zero_pass
        results_table.append({
            "Test Case": "Zero Sales Edge Case",
            "Sold": "0",
            "Revenue": "$0.00",
            "Total Expense": "$700.00",
            "Profit": f"{fmt_usd(out_zero['operating_profit'])} (exp -$700.00)",
            "Closing Cash": fmt_usd(out_zero["closing_cash"]),
            "Status": "PASS" if zero_pass else "FAIL"
        })

        st.dataframe(pd.DataFrame(results_table), use_container_width=True)
        if all_passed:
            st.success("All NUR-4 deterministic fixture and acceptance tests PASSED.")
        else:
            st.error("One or more acceptance checks FAILED.")

# ------------------------------------------------------------------------------
# TAB 5: HONEST IMPLEMENTATION STATUS (STAGES 2-4)
# ------------------------------------------------------------------------------
with tabs[4]:
    st.subheader("Staged Delivery Status (Career Venture Lab Protocol)")
    st.markdown("""
    - **Stage 1 (IMPLEMENTED & ACTIVE):** NUR-4 baseline inputs, startup balance sheet, deterministic monthly ledger with `Decimal` precision, duplicate `run_id` guard, JSON Save/Restore with `team_id`/`pathway_id` validation, linked CVP chart/table, AP Statistics synthetic experiment + Monte Carlo power simulation, and automated fixture checks.
    - **Stage 2 (NOT YET IMPLEMENTED — Planned):** Departmental AI Recommendation import/approval queue (Finance, Operations, Market/Marketing, Independent Reviewer), multi-report PDF export center (Income Statement, Cash Flow, Budget Variance, Balance Sheet), and Costed Marketing Studio with A/B variant expense logging.
    - **Stage 3 (NOT YET IMPLEMENTED — Planned):** Frozen-snapshot Practice Assessment generator with private server-side teacher keys and Cross-Course Connections evidence panel.
    - **Stage 4 (OPTIONAL EXTENSION — Not Started):** Fictional demonstration storefront with simulated test orders and no real payments.
    """)
