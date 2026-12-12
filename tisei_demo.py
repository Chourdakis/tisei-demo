import streamlit as st
import pandas as pd

# ---------------------------------------------------------
# PAGE CONFIG & MODERN WHITE NEO-BANK STYLING
# ---------------------------------------------------------
st.set_page_config(
    page_title="TisEi | Intelligent Pre-Approval Hub",
    page_icon="🏦",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

    html, body, [class*="css"] {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
        color: #0F172A;
    }

    .stApp {
        background-color: #F8FAFC;
    }

    section[data-testid="stSidebar"] {
        background-color: #FFFFFF;
        border-right: 1px solid #E2E8F0;
    }

    /* Native Streamlit bordered container polish */
    div[data-testid="stVerticalBlockBorderWrapper"] {
        background-color: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 16px;
        padding: 20px 24px;
        box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
    }

    .nb-hero {
        background-color: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-left: 5px solid #2563EB;
        border-radius: 16px;
        padding: 24px 28px;
        margin-bottom: 20px;
        box-shadow: 0 2px 6px rgba(15, 23, 42, 0.04);
    }

    .nb-title {
        font-size: 25px;
        font-weight: 700;
        color: #0F172A;
        margin: 0 0 6px 0;
        letter-spacing: -0.02em;
    }

    .nb-subtitle {
        font-size: 14px;
        color: #64748B;
        margin: 0;
    }

    .badge {
        display: inline-block;
        padding: 4px 12px;
        border-radius: 999px;
        font-size: 12px;
        font-weight: 600;
    }
    .badge-blue { background-color: #EFF6FF; color: #1D4ED8; border: 1px solid #BFDBFE; }
    .badge-amber { background-color: #FFFBEB; color: #B45309; border: 1px solid #FDE68A; }
    .badge-green { background-color: #ECFDF5; color: #047857; border: 1px solid #A7F3D0; }
    .badge-slate { background-color: #F1F5F9; color: #334155; border: 1px solid #CBD5E1; }

    .limit-box {
        background-color: #F8FAFC;
        border: 1px solid #E2E8F0;
        border-radius: 12px;
        padding: 12px 18px;
        text-align: right;
    }
    .limit-label {
        font-size: 11px;
        color: #64748B;
        text-transform: uppercase;
        letter-spacing: 0.04em;
        font-weight: 600;
    }
    .limit-value {
        font-size: 22px;
        font-weight: 700;
        color: #0F172A;
        margin-top: 2px;
    }

    .stProgress > div > div > div > div {
        background-color: #2563EB;
        border-radius: 999px;
    }

    .stButton > button[kind="primary"] {
        background-color: #2563EB;
        color: #FFFFFF;
        border: none;
        border-radius: 10px;
        font-weight: 600;
    }
    .stButton > button[kind="primary"]:hover {
        background-color: #1D4ED8;
    }
    .stButton > button[kind="secondary"] {
        background-color: #FFFFFF;
        color: #0F172A;
        border: 1px solid #CBD5E1;
        border-radius: 10px;
        font-weight: 500;
    }
</style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------
# SESSION STATE INITIALIZATION & RESET LOGIC
# ---------------------------------------------------------
DEFAULT_STATE = {
    "onboarded": False,
    "selected_product": None,
    "home_shield_activated": False,
    # Data streams consent
    "consent_core": True,
    "consent_open_banking": True,
    "consent_teiresias": True,
    "consent_intent": True,
    # Mortgage interactive variables (Base score = 81.0%)
    "deposits": 15000,               # +1.5% per +€5,000 above €15,000 (up to +6.0%)
    "smart_goal_active": False,      # Smart Goal Vault inside Mortgage -> +2.0%
    "teiresias_cleared": False,      # Clearing €70 overdue card -> +1.5%
    "external_card_zeroed": False,   # Zeroing €3,500 external credit card -> +4.5%
    # Motorcycle loan interactive variables (Base score = 86.0%)
    "moto_teiresias_cleared": False, # Clearing €70 overdue card -> +1.5%
    "moto_auto_debit": False,        # Direct debit -> +3.5%
    # Admin 90% -> 100% Document Verification Checkboxes (2.5% each = 10% total)
    "doc_contract": False,
    "doc_technical": False,
    "doc_legal": False,
    "doc_valuation": False,
}

def init_state():
    for k, v in DEFAULT_STATE.items():
        if k not in st.session_state:
            st.session_state[k] = v

def reset_demo():
    for k, v in DEFAULT_STATE.items():
        st.session_state[k] = v

init_state()

# ---------------------------------------------------------
# SCORE CALCULATION HELPERS
# ---------------------------------------------------------
def calculate_mortgage_progress():
    base_score = 81.0

    extra_deposits = max(0, st.session_state.deposits - 15000)
    deposit_bonus = min(6.0, (extra_deposits / 5000.0) * 1.5)
    smart_goal_bonus = 2.0 if st.session_state.smart_goal_active else 0.0
    teiresias_bonus = 1.5 if st.session_state.teiresias_cleared else 0.0
    card_bonus = 4.5 if st.session_state.external_card_zeroed else 0.0

    # Financial readiness caps at 90.0% (Pre-Approval Threshold)
    financial_score = min(
        90.0,
        round(base_score + deposit_bonus + smart_goal_bonus + teiresias_bonus + card_bonus, 1)
    )

    # Document stage (90% -> 100%) unlocks only once 90% financial threshold is reached
    docs_completed = sum([
        st.session_state.doc_contract,
        st.session_state.doc_technical,
        st.session_state.doc_legal,
        st.session_state.doc_valuation,
    ])
    doc_bonus = (docs_completed * 2.5) if financial_score >= 90.0 else 0.0

    total_score = min(100.0, round(financial_score + doc_bonus, 1))
    return financial_score, total_score, docs_completed

def calculate_moto_progress():
    score = 86.0
    if st.session_state.moto_teiresias_cleared:
        score += 1.5
    if st.session_state.moto_auto_debit:
        score += 3.5
    return min(90.0, round(score, 1))

fin_score, total_mortgage_score, docs_done = calculate_mortgage_progress()
moto_score = calculate_moto_progress()
mortgage_100_complete = total_mortgage_score >= 100.0

# ---------------------------------------------------------
# SIDEBAR: DEMO NAVIGATION & LIVE TELEMETRY
# ---------------------------------------------------------
with st.sidebar:
    st.markdown("### 🏦 TisEi Engine")
    st.caption("Pre-Qualification & Intent Layer • Core & KYC Compliant")
    st.divider()

    view_mode = st.radio(
        "Workspace View",
        ["Customer e-Banking Hub", "Bank Admin & Auditor Console"],
        index=0
    )

    st.divider()
    st.markdown("**Live Case Telemetry**")
    st.caption("Customer: **Alexandros Papadopoulos** (ID #48291)")
    st.caption("KYC / AML Status: **Verified (BoG Compliant)**")
    st.metric(
        label="Mortgage Readiness",
        value=f"{total_mortgage_score:.1f}%",
        delta="100% Approved" if mortgage_100_complete else ("Pre-Approved (≥90%)" if fin_score >= 90.0 else f"{90.0 - fin_score:.1f}% to 90%")
    )

    st.divider()
    if st.button("🔄 Reset Demo Scenario", use_container_width=True):
        reset_demo()
        st.rerun()

# ---------------------------------------------------------
# VIEW 1: CUSTOMER E-BANKING HUB
# ---------------------------------------------------------
if view_mode == "Customer e-Banking Hub":

    # STEP 1: EXPLICIT CONSENT ENTRY PAGE
    if not st.session_state.onboarded:
        st.markdown("""
        <div class="nb-hero">
            <span class="badge badge-blue">e-Banking Smart Hub • Consent & Privacy Gate</span>
            <h1 class="nb-title" style="margin-top: 10px;">Welcome to TisEi — Zero Irrelevant Ads. Real Pre-Approvals.</h1>
            <p class="nb-subtitle">
                Operates strictly beneath Bank KYC/AML governance, PSD2 Open Banking rules, and Bank of Greece regulatory standards.
            </p>
        </div>
        """, unsafe_allow_html=True)

        col1, col2 = st.columns([1.3, 1], gap="large")

        with col1:
            with st.container(border=True):
                st.markdown("### How TisEi Works For You")
                st.markdown(
                    "Instead of generic promotional banners, TisEi analyzes your verified financial profile and intent signals "
                    "**exclusively inside the bank's pre-qualification engine**."
                )
                st.markdown(
                    "- **Intent-Matched Products Only:** You see products aligned with real intent—no random loan clutter.\n"
                    "- **Pre-Screened Upfront:** Income, DSTI limits, and bureau checks are evaluated before you submit a formal application.\n"
                    "- **Actionable Path to 90%:** Instead of rejecting you, TisEi shows concrete steps to reach pre-approval."
                )

        with col2:
            with st.container(border=True):
                st.markdown("### Explicit Data Consent")
                st.caption("Select the data streams authorized solely for product pre-qualification:")

                st.session_state.consent_core = st.checkbox(
                    "Core Banking & Verified Salary Profile (DSTI Limit)",
                    value=st.session_state.consent_core
                )
                st.session_state.consent_open_banking = st.checkbox(
                    "PSD2 Open Banking (External Bank Accounts & Cards)",
                    value=st.session_state.consent_open_banking
                )
                st.session_state.consent_teiresias = st.checkbox(
                    "Credit Bureau (Teiresias) Pre-Screening",
                    value=st.session_state.consent_teiresias
                )
                st.session_state.consent_intent = st.checkbox(
                    "Opt-in Search & Browsing Intent Signals",
                    value=st.session_state.consent_intent
                )

                st.write("")
                if st.button("Agree & Enter My TisEi Hub →", type="primary", use_container_width=True):
                    st.session_state.onboarded = True
                    st.rerun()

    # STEP 2: INTENT-MATCHED PRODUCT FEED
    elif st.session_state.selected_product is None:
        st.markdown("""
        <div class="nb-hero">
            <span class="badge badge-green">● Active Under KYC & Open Banking</span>
            <h1 class="nb-title" style="margin-top: 8px;">Your Personalized Pre-Qualification Hub</h1>
            <p class="nb-subtitle">
                Only products matched to your intent & profile financing limit are displayed. Zero generic ads.
            </p>
        </div>
        """, unsafe_allow_html=True)

        # CARD 1: RESIDENTIAL MORTGAGE LOAN
        with st.container(border=True):
            top_l, top_r = st.columns([3, 1], vertical_alignment="center")
            with top_l:
                st.markdown('<span class="badge badge-blue">Intent: Property Search (Spitogatos)</span>', unsafe_allow_html=True)
                st.markdown("### Residential Mortgage Loan")
                st.caption("Pre-screened against your verified income & DSTI capacity. 90% = Financial Pre-Approval • 100% = Approved.")
            with top_r:
                st.markdown("""
                <div class="limit-box">
                    <div class="limit-label">Profile Financing Limit</div>
                    <div class="limit-value">€150,000</div>
                </div>
                """, unsafe_allow_html=True)

            st.write("")
            b_col, s_col, a_col = st.columns([3, 1.3, 1.1], vertical_alignment="center")
            with b_col:
                st.progress(int(total_mortgage_score))
            with s_col:
                if mortgage_100_complete:
                    st.markdown(f"**{total_mortgage_score:.1f}%** — :green[100% Approved]")
                elif fin_score >= 90.0:
                    st.markdown(f"**{total_mortgage_score:.1f}%** — :green[Pre-Approved (≥90%)]")
                else:
                    st.markdown(f"**{total_mortgage_score:.1f}%** — :orange[{90.0 - fin_score:.1f}% to 90%]")
            with a_col:
                if st.button("Open Simulator →", key="btn_mortgage", type="primary", use_container_width=True):
                    st.session_state.selected_product = "mortgage"
                    st.rerun()

        st.write("")

        # CARD 2: MOTORCYCLE PURCHASE LOAN
        with st.container(border=True):
            top_l, top_r = st.columns([3, 1], vertical_alignment="center")
            with top_l:
                st.markdown('<span class="badge badge-blue">Intent: Motorcycle Browsing</span>', unsafe_allow_html=True)
                st.markdown("### Motorcycle Purchase Loan")
                st.caption("Dedicated two-wheeler financing—no generic consumer loan clutter.")
            with top_r:
                st.markdown("""
                <div class="limit-box">
                    <div class="limit-label">Profile Financing Limit</div>
                    <div class="limit-value">€11,500</div>
                </div>
                """, unsafe_allow_html=True)

            st.write("")
            b_col, s_col, a_col = st.columns([3, 1.3, 1.1], vertical_alignment="center")
            with b_col:
                st.progress(int(moto_score))
            with s_col:
                if moto_score >= 90.0:
                    st.markdown(f"**{moto_score:.1f}%** — :green[Pre-Approved (≥90%)]")
                else:
                    st.markdown(f"**{moto_score:.1f}%** — :orange[{90.0 - moto_score:.1f}% to 90%]")
            with a_col:
                if st.button("Open Simulator →", key="btn_moto", type="secondary", use_container_width=True):
                    st.session_state.selected_product = "moto"
                    st.rerun()

        # CARD 3: HOME PROTECTION (UNLOCKED ONLY AFTER 100% MORTGAGE APPROVAL)
        if mortgage_100_complete:
            st.write("")
            with st.container(border=True):
                top_l, top_r = st.columns([3, 1], vertical_alignment="center")
                with top_l:
                    st.markdown('<span class="badge badge-green">Unlocked Post-100% Mortgage Approval</span>', unsafe_allow_html=True)
                    st.markdown("### Home & Mortgage Protection Insurance")
                    st.caption("Offered now that your mortgage approval is 100% complete—protecting the financed property.")
                with top_r:
                    st.markdown("""
                    <div class="limit-box">
                        <div class="limit-label">Insured Property Value</div>
                        <div class="limit-value">€180,000</div>
                    </div>
                    """, unsafe_allow_html=True)

                st.write("")
                info_c, btn_c = st.columns([4, 1.2], vertical_alignment="center")
                with info_c:
                    if st.session_state.home_shield_activated:
                        st.markdown(":green[**✓ Home Protection Policy Active & Linked to Mortgage**]")
                    else:
                        st.markdown("**Tailored Post-Approval Coverage** — Ready for 1-click activation.")
                with btn_c:
                    if st.button("Activate Policy", key="btn_home_shield", type="primary", disabled=st.session_state.home_shield_activated, use_container_width=True):
                        st.session_state.home_shield_activated = True
                        st.rerun()

    # STEP 3A: MORTGAGE LOAN INTERACTIVE SIMULATOR & 90% -> 100% TRACKER
    elif st.session_state.selected_product == "mortgage":
        if st.button("← Back to Personalized Hub"):
            st.session_state.selected_product = None
            st.rerun()

        st.markdown(f"""
        <div class="nb-hero">
            <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:16px;">
                <div>
                    <span class="badge badge-blue">Intent: Property Search (Spitogatos)</span>
                    <h1 class="nb-title" style="margin-top:8px;">Residential Mortgage Loan</h1>
                    <p class="nb-subtitle">
                        Pre-screened financing capacity based on verified salary, DSTI ratio, Open Banking & Teiresias.
                    </p>
                </div>
                <div class="limit-box">
                    <div class="limit-label">Profile Financing Limit</div>
                    <div class="limit-value">€150,000</div>
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)

        with st.container(border=True):
            st.markdown("### Readiness & Approval Progress")
            st.progress(int(total_mortgage_score))
            m1, m2, m3 = st.columns(3)
            m1.metric("Current Total Progress", f"{total_mortgage_score:.1f}%", "90% Pre-Approval • 100% Approved")
            m2.metric("Financial Profile Score", f"{fin_score:.1f}% / 90.0%", "Unlocked" if fin_score >= 90.0 else f"Need +{90.0 - fin_score:.1f}%")
            m3.metric("Property & Legal File", f"{docs_done} / 4 Verified", "Active" if fin_score >= 90.0 else "Unlocks at 90%")

        st.write("")
        left_col, right_col = st.columns([1.15, 1], gap="large")

        # LEFT: ACTIONABLE NUDGES (INCLUDING SMART GOAL PROPOSAL) TO REACH 90%
        with left_col:
            with st.container(border=True):
                st.markdown("#### Phase 1: Financial Readiness (Up to 90% Pre-Approval)")
                st.caption("Actionable steps inside the Mortgage product to reach 90% pre-approval:")

                # Nudge 1: Live Deposit Box
                st.markdown("**1. Bank Deposit Balance (Own Contribution)**")
                st.caption("Each +€5,000 above €15,000 adds +1.5% (up to +6.0%).")
                new_dep = st.number_input(
                    "Current Bank Deposit Balance (€)",
                    min_value=15000,
                    max_value=50000,
                    step=2500,
                    value=st.session_state.deposits
                )
                if new_dep != st.session_state.deposits:
                    st.session_state.deposits = new_dep
                    st.rerun()

                st.divider()

                # Nudge 2: Smart Goal High-Yield Vault Proposal (Inside Mortgage)
                st.markdown("**2. Proposal: Smart Goal High-Yield Vault (3.40% APY)**")
                st.caption("Automated liquidity build-up proposal to strengthen your mortgage readiness by +2.0%.")
                if not st.session_state.smart_goal_active:
                    if st.button("Activate Smart Goal Vault Proposal (+2.0%)", type="primary", use_container_width=True):
                        st.session_state.smart_goal_active = True
                        st.rerun()
                else:
                    st.success("✓ Smart Goal High-Yield Vault Active (+2.0% Applied)")

                st.divider()

                # Nudge 3: Teiresias €70 Overdue Card
                st.markdown("**3. Teiresias Alert: €70 Overdue Card Balance**")
                st.caption("Instead of auto-rejection, settle the €70 past-due amount to gain +1.5%.")
                if not st.session_state.teiresias_cleared:
                    if st.button("Simulate Settling €70 Overdue Balance (+1.5%)", type="primary", use_container_width=True):
                        st.session_state.teiresias_cleared = True
                        st.rerun()
                else:
                    st.success("✓ Teiresias €70 Overdue Settled (+1.5% Applied)")

                st.divider()

                # Nudge 4: Open Banking €3,500 Performing External Credit Card
                st.markdown("**4. Open Banking: €3,500 Performing External Credit Card**")
                st.caption("Zeroing this active balance improves your DSTI ratio and adds +4.5%.")
                if not st.session_state.external_card_zeroed:
                    if st.button("Simulate Zeroing €3,500 External Card (+4.5%)", type="primary", use_container_width=True):
                        st.session_state.external_card_zeroed = True
                        st.rerun()
                else:
                    st.success("✓ €3,500 External Credit Card Zeroed (+4.5% Applied)")

        # RIGHT: 90% -> 100% PROPERTY & LEGAL TRACKER (ADMIN-DRIVEN)
        with right_col:
            with st.container(border=True):
                st.markdown("#### Phase 2: Property & Legal Verification (90% → 100%)")

                if fin_score < 90.0:
                    st.warning(
                        f"**Locked at {fin_score:.1f}%.** Once financial readiness reaches **90.0%**, "
                        "your €150,000 limit is financially pre-approved and the document verification tracker opens."
                    )
                else:
                    st.success("**90.0% Financial Pre-Approval Unlocked (€150,000 limit).**")
                    st.caption(
                        "No customer action needed here. The Bank Officer checks off submitted property documents "
                        "in the Admin Console, advancing the bar from 90% to 100%."
                    )

                    doc_items = [
                        ("Property Title Deed & Preliminary Contract", st.session_state.doc_contract),
                        ("Architectural Floor Plan & Technical Inspection", st.session_state.doc_technical),
                        ("Legal Due Diligence & Encumbrance Check", st.session_state.doc_legal),
                        ("Certified Property Valuation & Pre-Notation", st.session_state.doc_valuation),
                    ]

                    for label, status in doc_items:
                        icon = "✅" if status else "⏳"
                        state_txt = "Verified (+2.5%)" if status else "Awaiting Bank Review"
                        st.markdown(f"- {icon} **{label}** — *{state_txt}*")

                    if mortgage_100_complete:
                        st.success("🎉 **100% Approved!** Return to the Hub to view your newly unlocked **Home Protection** offer.")

    # STEP 3B: MOTORCYCLE LOAN INTENT VIEW
    elif st.session_state.selected_product == "moto":
        if st.button("← Back to Personalized Hub"):
            st.session_state.selected_product = None
            st.rerun()

        st.markdown("""
        <div class="nb-hero">
            <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:16px;">
                <div>
                    <span class="badge badge-blue">Intent: Motorcycle Browsing</span>
                    <h1 class="nb-title" style="margin-top:8px;">Motorcycle Purchase Loan</h1>
                    <p class="nb-subtitle">
                        Tailored strictly to your motorcycle purchase intent—no generic consumer loan spam.
                    </p>
                </div>
                <div class="limit-box">
                    <div class="limit-label">Profile Financing Limit</div>
                    <div class="limit-value">€11,500</div>
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)

        with st.container(border=True):
            st.progress(int(moto_score))
            st.metric("Motorcycle Loan Readiness", f"{moto_score:.1f}%", "Pre-Approved (≥90%)" if moto_score >= 90.0 else f"{90.0 - moto_score:.1f}% to 90%")
            st.write("")
            c1, c2 = st.columns(2)
            with c1:
                if not st.session_state.moto_teiresias_cleared:
                    if st.button("Settle €70 Teiresias Card Balance (+1.5%)", type="primary", use_container_width=True):
                        st.session_state.moto_teiresias_cleared = True
                        st.rerun()
                else:
                    st.success("✓ €70 Teiresias Balance Cleared (+1.5%)")
            with c2:
                if not st.session_state.moto_auto_debit:
                    if st.button("Activate Direct Debit Repayment (+3.5%)", type="primary", use_container_width=True):
                        st.session_state.moto_auto_debit = True
                        st.rerun()
                else:
                    st.success("✓ Direct Debit Activated (+3.5%)")

# ---------------------------------------------------------
# VIEW 2: BANK ADMIN & AUDITOR CONSOLE
# ---------------------------------------------------------
else:
    st.markdown("""
    <div class="nb-hero">
        <span class="badge badge-slate">Internal Bank Operations • Audit & File Verification</span>
        <h1 class="nb-title" style="margin-top:8px;">Bank Admin & Auditor Console</h1>
        <p class="nb-subtitle">
            Consolidated customer portfolio view, consent audit, and post-90% document verification workflow.
        </p>
    </div>
    """, unsafe_allow_html=True)

    a1, a2, a3, a4 = st.columns(4)
    a1.metric("Customer ID", "#48291", "KYC / AML Verified")
    a2.metric("Bank Deposits", f"€{st.session_state.deposits:,.0f}", "Core Banking")
    a3.metric("Mortgage Progress", f"{total_mortgage_score:.1f}%", "100% Approved" if mortgage_100_complete else ("≥90% Pre-Approved" if fin_score >= 90.0 else "Under 90%"))
    a4.metric("Est. Turnaround", "6 Days", "-90% vs 60-Day Legacy")

    st.write("")
    col_left, col_right = st.columns([1.15, 1], gap="large")

    with col_left:
        with st.container(border=True):
            st.markdown("#### Consolidated Customer Holdings & Data Feeds")
            holdings_df = pd.DataFrame([
                {"Source": "Core Bank", "Product / Account": "Payroll & Savings Account", "Balance / Limit": f"€{st.session_state.deposits:,.2f}", "Status": "Active"},
                {"Source": "Core Bank", "Product / Account": "Smart Goal High-Yield Vault", "Balance / Limit": "Active (3.40% APY)" if st.session_state.smart_goal_active else "Proposed", "Status": "Enrolled" if st.session_state.smart_goal_active else "Pending"},
                {"Source": "Core Bank", "Product / Account": "Classic Visa Credit Card", "Balance / Limit": "€420.00 / €3,000", "Status": "Performing"},
                {
                    "Source": "Open Banking (PSD2)",
                    "Product / Account": "External Bank Credit Card",
                    "Balance / Limit": "€0.00" if st.session_state.external_card_zeroed else "€3,500.00",
                    "Status": "Zeroed" if st.session_state.external_card_zeroed else "Performing (Affects DSTI)"
                },
                {
                    "Source": "Teiresias Bureau",
                    "Product / Account": "Legacy Card Arrears",
                    "Balance / Limit": "€0.00" if st.session_state.teiresias_cleared else "€70.00",
                    "Status": "Cleared" if st.session_state.teiresias_cleared else "Overdue Action Required"
                },
            ])
            st.dataframe(holdings_df, use_container_width=True, hide_index=True)

    with col_right:
        with st.container(border=True):
            st.markdown("#### Post-90% Document Verification (Mortgage #48291)")
            st.progress(int(total_mortgage_score))

            if fin_score < 90.0:
                st.warning(
                    f"Customer is at **{fin_score:.1f}%** financial readiness. "
                    "Document checks unlock automatically once the customer crosses **90.0%**."
                )
            else:
                st.success("Customer reached **90.0%** Financial Pre-Approval (€150,000 limit). Check verified items:")
                st.session_state.doc_contract = st.checkbox(
                    "1. Property Title Deed & Preliminary Contract (+2.5%)",
                    value=st.session_state.doc_contract
                )
                st.session_state.doc_technical = st.checkbox(
                    "2. Architectural Floor Plan & Technical Inspection (+2.5%)",
                    value=st.session_state.doc_technical
                )
                st.session_state.doc_legal = st.checkbox(
                    "3. Legal Due Diligence & Encumbrance Check (+2.5%)",
                    value=st.session_state.doc_legal
                )
                st.session_state.doc_valuation = st.checkbox(
                    "4. Certified Property Valuation & Pre-Notation (+2.5%)",
                    value=st.session_state.doc_valuation
                )

                if mortgage_100_complete:
                    st.success("✅ **100% Completed** — Approved for final disbursement & Home Protection offer.")