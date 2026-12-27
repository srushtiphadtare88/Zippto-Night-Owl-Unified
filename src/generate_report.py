
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import (
    ParagraphStyle,
    getSampleStyleSheet,
)
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    PageBreak,
    KeepTogether,
)
from datetime import date
# ============================================================
# 1. PROJECT PATHS
# ============================================================

PROJECT_DIR = Path(__file__).resolve().parents[1]
OUT_PDF = PROJECT_DIR / "reports" / "final_report.pdf"

OUT_PDF.parent.mkdir(parents=True, exist_ok=True)

# ============================================================
# 2. DESIGN THEME
# ============================================================

NAVY = colors.HexColor("#0F172A")
BLUE = colors.HexColor("#1D4ED8")
SLATE = colors.HexColor("#475569")
LIGHT_BG = colors.HexColor("#F8FAFC")
BORDER = colors.HexColor("#CBD5E1")
ACCENT_BG = colors.HexColor("#EFF6FF")
DARK_TEXT = colors.HexColor("#1E293B")
WHITE = colors.white

PAGE_WIDTH, PAGE_HEIGHT = A4
CONTENT_WIDTH = 178 * mm

# ============================================================
# 3. TABLE HELPER
# ============================================================


def make_table(data, col_widths, highlight_last_row=False):
    """Create a formatted table with wrapped text and repeating headers."""

    header_style = ParagraphStyle(
        "TableHeader",
        fontName="Helvetica-Bold",
        fontSize=7.5,
        leading=9,
        textColor=WHITE,
    )

    cell_style = ParagraphStyle(
        "TableCell",
        fontName="Helvetica",
        fontSize=7.2,
        leading=9,
        textColor=DARK_TEXT,
    )

    formatted_data = []

    for row_index, row in enumerate(data):
        formatted_row = []

        for cell in row:
            if isinstance(cell, Paragraph):
                formatted_row.append(cell)
            else:
                style = header_style if row_index == 0 else cell_style
                formatted_row.append(
                    Paragraph(str(cell), style)
                )

        formatted_data.append(formatted_row)

    tbl = Table(
        formatted_data,
        colWidths=col_widths,
        repeatRows=1,
        hAlign="LEFT",
    )

    commands = [
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, LIGHT_BG]),
        ("GRID", (0, 0), (-1, -1), 0.4, BORDER),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
    ]

    if highlight_last_row:
        commands.append(
            ("BACKGROUND", (0, -1), (-1, -1), ACCENT_BG)
        )

    tbl.setStyle(TableStyle(commands))

    return tbl

# ============================================================
# 4. PDF HEADER AND FOOTER
# ============================================================

def add_page_number(canvas, document):
    canvas.saveState()

    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(SLATE)

    canvas.drawString(
        16 * mm,
        9 * mm,
        "ZIPPTO NIGHT OWL | BUSINESS ANALYTICS REPORT",
    )

    canvas.drawRightString(
        PAGE_WIDTH - 16 * mm,
        9 * mm,
        f"Page {document.page}",
    )

    canvas.setStrokeColor(BORDER)
    canvas.line(
        16 * mm,
        13 * mm,
        PAGE_WIDTH - 16 * mm,
        13 * mm,
    )

    canvas.restoreState()


# ============================================================
# 5. MAIN PDF BUILDER
# ============================================================

def build_pdf():

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "TitleCustom",
        parent=styles["Title"],
        fontName="Helvetica-Bold",
        fontSize=23,
        leading=29,
        textColor=NAVY,
        alignment=TA_CENTER,
        spaceAfter=12,
    )

    subtitle_style = ParagraphStyle(
        "SubtitleCustom",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=10,
        leading=15,
        textColor=SLATE,
        alignment=TA_CENTER,
        spaceAfter=8,
    )

    h1_style = ParagraphStyle(
        "H1Custom",
        parent=styles["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=14,
        leading=18,
        textColor=BLUE,
        spaceBefore=8,
        spaceAfter=7,
        keepWithNext=True,
    )

    h2_style = ParagraphStyle(
        "H2Custom",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=10.5,
        leading=14,
        textColor=NAVY,
        spaceBefore=6,
        spaceAfter=4,
        keepWithNext=True,
    )

    body_style = ParagraphStyle(
        "BodyCustom",
        parent=styles["BodyText"],
        fontName="Helvetica",
        fontSize=8.8,
        leading=12.5,
        textColor=DARK_TEXT,
        spaceAfter=6,
    )

    bullet_style = ParagraphStyle(
        "BulletCustom",
        parent=body_style,
        leftIndent=12,
        firstLineIndent=-8,
        spaceAfter=5,
    )

    callout_style = ParagraphStyle(
        "CalloutCustom",
        parent=body_style,
        backColor=ACCENT_BG,
        borderColor=BLUE,
        borderWidth=0.7,
        borderPadding=8,
        spaceBefore=5,
        spaceAfter=9,
    )

    small_style = ParagraphStyle(
        "SmallCustom",
        parent=body_style,
        fontSize=7.8,
        leading=10,
    )

    def P(text, style=body_style):
        return Paragraph(text, style)

    def add_bullet(text):
        return P("• " + text, bullet_style)

    story = []

    # ========================================================
    # COVER
    # ========================================================

    story.append(Spacer(1, 35 * mm))

    story.append(
        P("ZIPPTO NIGHT OWL", title_style)
    )

    story.append(
        P(
            "Are Late-Night Orders Making or Losing Money?",
            subtitle_style,
        )
    )

    story.append(Spacer(1, 12 * mm))

    story.append(
        P(
            "<b>BUSINESS ANALYTICS &amp; EXPERIMENT ANALYSIS REPORT</b>",
            subtitle_style,
        )
    )

    story.append(Spacer(1, 12 * mm))

    story.append(
        P(
            "Prepared for the Zippto Night Owl Analytics Challenge",
            subtitle_style,
        )
    )

    story.append(
        P(
            "Analysis period: 28 September – 22 November 2026",
            subtitle_style,
        )
    )

    story.append(
    P(
        f"Report date: {date.today().strftime('%d %B %Y')}",
        subtitle_style,
    )
)
    story.append(Spacer(1, 25 * mm))

    story.append(
        P(
            "This report evaluates late-night order performance, "
            "data quality, unit economics, customer behaviour, and "
            "the free-delivery experiment. It uses analytical "
            "evidence to support business decisions.",
            callout_style,
        )
    )

    story.append(PageBreak())

    
    # ========================================================
    # M1 DATA QUALITY
    # ========================================================

    story.append(
        P("M1 — Data Quality Audit and Cleaning Pipeline", h1_style)
    )

    story.append(
        P(
            "The raw order dataset contained 340,249 rows. "
            "The cleaning pipeline standardized timestamps and city "
            "names, removed duplicates and test records, and linked "
            "refund rows to their original delivered orders.",
            body_style,
        )
    )

    m1_data = [
        [
            "Data Quality Item",
            "Records",
            "Cleaning Rule / Result",
        ],
        [
            "Raw order rows",
            "340,249",
            "Initial source dataset.",
        ],
        [
            "Duplicate rows",
            "3,702",
            "Duplicate order IDs resolved and removed.",
        ],
        [
            "Test orders",
            "900",
            "Unique test rows excluded after deduplication.",
        ],
        [
            "Clean delivered",
            "316,981",
            "Delivered orders retained for order analysis.",
        ],
        [
            "Clean cancelled",
            "8,661",
            "Cancelled orders retained in clean all-order data.",
        ],
        [
            "Refund rows",
            "10,005",
            "Refunds linked to their original delivered orders.",
        ],
        [
            "Clean all rows",
            "335,647",
            "316,981 + 8,661 + 10,005.",
        ],
        [
            "UTC timestamp rows",
            "102,224",
            "UTC timestamps converted to IST.",
        ],
    ]

    story.append(
        make_table(
            m1_data,
            [38 * mm, 25 * mm, 115 * mm],
        )
    )

    story.append(Spacer(1, 4 * mm))

    story.append(
        P("Important Cleaning Rules", h2_style)
    )

    story.append(
        P(
            "• <b>Timezone:</b> App timestamps were interpreted as IST "
            "and legacy UTC timestamps were converted to IST.<br/>"
            "• <b>City normalization:</b> Variants such as Bombay, "
            "Bangalore, BLR, Gurgaon, and Hyd were standardized "
            "to the four reporting cities.<br/>"
            "• <b>Duplicate resolution:</b> Duplicate order IDs were "
            "checked for conflicting field values before selecting "
            "the preferred source record.<br/>"
            "• <b>Test data:</b> Records marked is_test = TRUE were "
            "excluded from business metrics.<br/>"
            "• <b>Refund linkage:</b> Refund rows were joined to their "
            "parent delivered orders so that refund impact followed "
            "the original order date and city.",
            body_style,
        )
    )

    story.append(
        P("Business Definitions", h2_style)
    )

    story.append(
        P(
            "<b>Night:</b> 00:00–03:59 IST.<br/>"
            "<b>Launch cutoff:</b> 28 September 2026 at 00:00 IST.<br/>"
            "<b>Clean delivered analysis:</b> Delivered orders, with "
            "refund impact linked separately to the original order.",
            body_style,
        )
    )

    story.append(PageBreak())

    # ========================================================
    # M2 UNIT ECONOMICS
    # ========================================================

    story.append(
        P("M2 — Night Unit Economics", h1_style)
    )

    story.append(
        P(
            "Net revenue is calculated as 22% of "
            "(GMV + refund GMV - discount) plus delivery fee. "
            "The night fixed store cost assumption is Rs. 2,300 "
            "per night-enabled store per night.",
            body_style,
        )
    )

    m2_data = [
        ["Night Metric", "Per Order"],
        ["Net revenue after refund", "Rs. 110.87"],
        ["Rider cost", "Rs. 58.00"],
        ["Packaging cost", "Rs. 7.00"],
        ["Variable contribution", "Rs. 45.87"],
        ["Allocated fixed store cost", "Rs. 70.23"],
        ["Final contribution", "-Rs. 24.36"],
    ]

    story.append(
        make_table(
            m2_data,
            [100 * mm, 78 * mm],
            highlight_last_row=True,
        )
    )

    story.append(Spacer(1, 3 * mm))

    story.append(
        P("City-wise Night Contribution", h2_style)
    )

    city_data = [
        ["City", "Night Orders", "Final CM / Order"],
        ["Bengaluru", "10,070", "-Rs. 4.69"],
        ["Mumbai", "8,973", "-Rs. 12.34"],
        ["Gurugram", "5,239", "-Rs. 53.49"],
        ["Hyderabad", "5,061", "-Rs. 54.67"],
        ["Total", "29,343", "-Rs. 24.36"],
    ]

    story.append(
        make_table(
            city_data,
            [70 * mm, 45 * mm, 63 * mm],
            highlight_last_row=True,
        )
    )

    story.append(
        P(
            "Fixed cost calculation: 16 night-enabled stores × "
            "Rs. 2,300 × 56 nights = Rs. 20,60,800. "
            "The resulting allocation is approximately Rs. 70.23 "
            "per night order.",
            small_style,
        )
    )

    story.append(PageBreak())

    # ========================================================
    # M3 OFFICIAL QUESTIONS
    # ========================================================

    story.append(
        P("M3 — Official 12 Business Questions and Answers", h1_style)
    )

    story.append(
        P(
            "The following answers summarize the project's "
            "cleaned-data analysis. Monetary amounts are shown "
            "in Indian Rupees.",
            body_style,
        )
    )

    m3_data = [
        ["Q#", "Business Question", "Verified Answer"],

        [
            "Q1",
            "Total cleaned delivered orders (all 16 weeks).",
            "316,981 delivered orders.",
        ],

        [
            "Q2",
            "Net GMV by city since launch (ranked).",
            "1. Bengaluru: Rs. 3,21,23,771.74<br/>"
            "2. Mumbai: Rs. 2,91,64,027.49<br/>"
            "3. Gurugram: Rs. 1,70,17,372.66<br/>"
            "4. Hyderabad: Rs. 1,68,15,852.52",
        ],

        [
            "Q3",
            "Night order share since launch (%).",
            "16.89% (29,343 of 173,726 delivered orders).",
        ],

        [
            "Q4",
            "Night vs. day average order value (GMV).",
            "Night: Rs. 475.08<br/>Day: Rs. 575.30.",
        ],

        [
            "Q5",
            "Night vs. day on-time delivery (%).",
            "Night: 80.31%<br/>Day: 66.58%.",
        ],

        [
            "Q6",
            "Night vs. day contribution margin per order.",
            "Night: -Rs. 24.36<br/>Day: Rs. 94.88.",
        ],

        [
            "Q7",
            "City-wise night contribution margin.",
            "Hyderabad: -Rs. 54.67<br/>"
            "Gurugram: -Rs. 53.49<br/>"
            "Mumbai: -Rs. 12.34<br/>"
            "Bengaluru: -Rs. 4.69 per order.",
        ],

        [
            "Q8",
            "Night repeat customer rate.",
            "85.72% (7,687 of 8,968 night buyers).",
        ],

        [
            "Q9",
            "Night vs. day refund value rate.",
            "Night: 2.72%<br/>Day: 1.81%.",
        ],

        [
            "Q10",
            "Duplicate rows removed.",
            "3,702 rows.",
        ],

        [
            "Q11",
            "Raw rows with UTC timestamps.",
            "102,224 rows.",
        ],

        [
            "Q12",
            "Free-delivery experiment since launch.",
            "Night orders per assigned user: "
            "0.6501 control vs. 0.7467 treatment; "
            "+14.85% lift.",
        ],
    ]

    story.append(
        make_table(
            m3_data,
            [12 * mm, 72 * mm, 94 * mm],
        )
    )

    story.append(
        Spacer(1, 3 * mm)
    )

    story.append(
    P(
        "<b>Verification:</b> All 12 official business-question answers "
        "were reconciled against the cleaned DuckDB database, raw-data "
        "cleaning audit, and experiment assignment data. Q2 city-wise "
        "net GMV and Q12 experiment lift were independently verified.",
        small_style,
    )
)

    story.append(PageBreak())

    # ========================================================
    # M4 EXPERIMENT
    # ========================================================

    story.append(
        P("M4 — Free-Delivery Experiment Readout", h1_style)
    )

    story.append(
        P(
            "The randomized experiment compared users assigned to "
            "the Control group with users assigned to the Free Delivery "
            "group. The intent-to-treat denominator includes all "
            "42,000 assigned users, including users who placed no orders.",
            body_style,
        )
    )

    experiment_data = [
        [
            "Metric",
            "Control",
            "Free Delivery",
            "Difference",
        ],

        [
            "Assigned users",
            "20,902",
            "21,098",
            "-",
        ],

        [
            "Night orders",
            "13,589",
            "15,754",
            "+2,165",
        ],

        [
            "Night orders / assigned user",
            "0.6501",
            "0.7467",
            "+14.85%",
        ],

        [
            "Night conversion",
            "21.18%",
            "21.53%",
            "+0.35 pp",
        ],

        [
            "Night orders / active buyer",
            "3.0703",
            "3.4685",
            "+12.97%",
        ],

        [
            "Night AOV",
            "Rs. 474.34",
            "Rs. 473.89",
            "-Rs. 0.45",
        ],

        [
            "Variable CM / night order",
            "Rs. 59.11",
            "Rs. 34.13",
            "-Rs. 24.97",
        ],

        [
            "Variable CM / assigned user",
            "Rs. 38.44",
            "Rs. 25.71",
            "-Rs. 12.73",
        ],
    ]

    story.append(
        make_table(
            experiment_data,
            [51 * mm, 35 * mm, 39 * mm, 53 * mm],
        )
    )

    story.append(
        P("Statistical Evidence", h2_style)
    )

    stats_data = [
        ["Metric", "p-value", "Interpretation"],

        [
            "Night orders / assigned user",
            "1.661e-10",
            "Statistically significant increase.",
        ],

        [
            "Night conversion",
            "0.37728",
            "Not statistically significant.",
        ],

        [
            "Night orders / active buyer",
            "2.171e-29",
            "Statistically significant increase.",
        ],

        [
            "Night AOV",
            "0.8845",
            "No significant difference.",
        ],

        [
            "Variable CM / assigned user",
            "7.309e-54",
            "Statistically significant decline.",
        ],
    ]

    story.append(
        make_table(
            stats_data,
            [55 * mm, 35 * mm, 88 * mm],
        )
    )

    story.append(
        P("Novelty Decay", h2_style)
    )

    story.append(
        P(
            "The observed night order lift declined over the experiment: "
            "Week 1: +36.57%; Week 2: +27.19%; Week 3: +12.05%; "
            "Week 4: +14.42%; Week 5: +10.19%; Week 6: +12.51%; "
            "Week 7: +7.47%; Week 8: -0.03%. "
            "The treatment effect was therefore not sustained "
            "at its initial level.",
            body_style,
        )
    )

    story.append(
        P("Experiment Interpretation", h2_style)
    )

    story.append(
        P(
            "Free delivery increased night order frequency among "
            "assigned users, but did not produce a statistically "
            "significant conversion improvement. At the same time, "
            "contribution per assigned user fell by Rs. 12.73. "
            "This indicates that increased order frequency did not "
            "translate into better contribution economics.",
            callout_style,
        )
    )

    story.append(PageBreak())



    # ========================================================
    # M5 — INTERACTIVE ANALYTICS DASHBOARD
    # ========================================================

   

    story.append(
        P("M5 — Interactive Analytics Dashboard", h1_style)
    )

    story.append(
        P(
            "The project includes an interactive Streamlit analytics "
            "dashboard designed to help business stakeholders explore "
            "late-night order performance, unit economics, and the "
            "free-delivery experiment. Plotly is used to present "
            "interactive visualizations, while DuckDB provides the "
            "underlying analytical data.",
            body_style,
        )
    )

    story.append(
        P("Dashboard Structure", h2_style)
    )

    dashboard_data = [
        ["Dashboard Section", "Purpose and Features"],
        [
            "1. Business & Unit Economics",
            "Presents night versus day performance, order trends, "
            "hourly margin, city-wise contribution, and unit economics. "
            "Includes interactive filters for exploring the results.",
        ],
        [
            "2. Free-Delivery Experiment",
            "Compares control and free-delivery groups using order "
            "frequency, conversion, contribution margin, and statistical "
            "evidence. Includes the weekly novelty-decay chart.",
        ],
        [
            "3. Official 12 Questions",
            "Displays the answers to all 12 business questions using "
            "the cleaned analytical dataset.",
        ],
        [
            "4. Ask the Data",
            "Provides a natural-language chatbot interface for asking "
            "business questions and receiving answers based on "
            "analytical SQL results.",
        ],
    ]

    story.append(
        make_table(
            dashboard_data,
            [48 * mm, 130 * mm],
        )
    )

    story.append(Spacer(1, 3 * mm))

    story.append(
        P("Key Visualizations", h2_style)
    )

    visualization_data = [
        ["Visualization", "Business Purpose"],
        [
            "Unit Economics Waterfall",
            "Explains how revenue, rider cost, packaging cost, "
            "and allocated store overhead lead to final contribution.",
        ],
        [
            "Hourly Margin and Orders",
            "Shows how order volume and contribution vary by hour "
            "during the late-night operating window.",
        ],
        [
            "City-wise Contribution",
            "Compares night contribution across Bengaluru, Mumbai, "
            "Gurugram, and Hyderabad.",
        ],
        [
            "Weekly Novelty Curve",
            "Tracks how the free-delivery order-frequency lift "
            "changes over the experiment period.",
        ],
    ]

    story.append(
        make_table(
            visualization_data,
            [48 * mm, 130 * mm],
        )
    )

    story.append(Spacer(1, 3 * mm))

    story.append(
        P("Dashboard Findings", h2_style)
    )

    story.append(
        P(
            "• The dashboard highlights 29,343 delivered night orders "
            "in the post-launch analysis period.<br/>"
            "• Night orders represent 16.89% of post-launch delivered "
            "orders.<br/>"
            "• Fully allocated night contribution is approximately "
            "-Rs. 24.36 per order.<br/>"
            "• Bengaluru has the strongest city-level night contribution "
            "at -Rs. 4.69 per order, while Hyderabad has the weakest "
            "at -Rs. 54.67 per order.<br/>"
            "• Free delivery increased night orders per assigned user "
            "by 14.85%, but contribution per assigned user declined.",
            body_style,
        )
    )

    story.append(
        P("Interactive Exploration", h2_style)
    )

    story.append(
        P(
            "Users can explore the dashboard through its filters and "
            "interactive charts instead of relying only on static "
            "tables. The Ask the Data feature further supports "
            "exploration by allowing users to submit natural-language "
            "questions and inspect data-driven answers.",
            body_style,
        )
    )

    story.append(
        P("Business Value", h2_style)
    )

    story.append(
        P(
            "The dashboard brings data quality, financial performance, "
            "city comparisons, and experiment findings into one "
            "interface. It helps stakeholders identify where night "
            "operations face contribution pressure and why order growth "
            "alone is not sufficient evidence of profitable growth.",
            callout_style,
        )
    )


    story.append(PageBreak())


    # ========================================================
    # M6 EXECUTIVE CFO MEMO
    # ========================================================
    
    

    story.append(
        P("M6 — Executive CFO Recommendation Memo", h1_style)
    )

    story.append(
        P(
            "<b>TO:</b> Chief Financial Officer<br/>"
            "<b>FROM:</b> Data Analytics Team<br/>"
            f"<b>DATE:</b> {date.today().strftime('%d %B %Y')}<br/>"
            "<b>SUBJECT:</b> Financial assessment of Night Owl operations "
            "and free-delivery experiment",
            body_style,
        )
    )

    story.append(
        P(
            "<b>EXECUTIVE RECOMMENDATION:</b> Retain the opportunity "
            "to serve late-night customers, but do not introduce blanket "
            "free delivery. Prioritize city-level profitability analysis "
            "and targeted experiments with contribution-margin "
            "guardrails before expanding or changing store operations.",
            callout_style,
        )
    )

    story.append(
        P("1. Core Financial and Behavioural Evidence", h2_style)
    )

    story.append(
        add_bullet(
            "<b>Night demand is meaningful:</b> The post-launch period "
            "recorded 29,343 night orders, representing 16.89% of "
            "delivered orders. There were 8,968 night buyers, of whom "
            "7,687 placed at least two night orders, giving an "
            "85.72% repeat customer rate."
        )
    )

    story.append(
        add_bullet(
            "<b>Night unit economics are challenging:</b> Average "
            "night revenue after refunds is Rs. 110.87 per order. "
            "After Rs. 58 rider cost and Rs. 7 packaging cost, "
            "variable contribution is approximately Rs. 45.87. "
            "Allocated fixed store cost of Rs. 70.23 per order "
            "results in final contribution of -Rs. 24.36."
        )
    )

    story.append(
        add_bullet(
            "<b>City performance differs:</b> Bengaluru has the "
            "strongest night contribution at -Rs. 4.69 per order, "
            "followed by Mumbai at -Rs. 12.34. Gurugram records "
            "-Rs. 53.49 and Hyderabad -Rs. 54.67 per order. "
            "This supports city-specific investigation rather than "
            "a uniform operational decision."
        )
    )

    story.append(
        add_bullet(
            "<b>Free delivery increases order frequency but reduces "
            "economics:</b> Night orders per assigned user increased "
            "14.85%, while contribution per assigned user declined "
            "from Rs. 38.44 to Rs. 25.71."
        )
    )

    story.append(
        P("2. Key Risks and Mitigations", h2_style)
    )

    story.append(
        add_bullet(
            "<b>Fixed-cost pressure:</b> Review night store utilization "
            "and the distribution of orders across enabled stores. "
            "Evaluate alternatives using actual store-level demand "
            "and service coverage before making capacity changes."
        )
    )

    story.append(
        add_bullet(
            "<b>Higher night refund value rate:</b> The night refund value rate "
            "is 2.72%, compared with 1.81% during the day. Investigate "
            "stock availability, order accuracy, and refund reasons."
        )
    )

    story.append(
        add_bullet(
            "<b>Subsidy dependency:</b> The treatment group showed "
            "higher order frequency but lower contribution per user. "
            "Any future promotion should be evaluated on incremental "
            "profitability, not order volume alone."
        )
    )

    story.append(
        P("3. Recommended Actions", h2_style)
    )

    story.append(
        P(
            "1. Avoid blanket free-delivery subsidies.<br/>"
            "2. Test targeted offers with clear profitability thresholds.<br/>"
            "3. Review city-wise and store-wise night contribution.<br/>"
            "4. Monitor night refunds, delivery performance, and repeat behaviour.<br/>"
            "5. Require incremental contribution evidence before scaling incentives.",
            body_style,
        )
    )

    story.append(PageBreak())
    

    # ========================================================
    # M7 AI JUDGMENT
    # ========================================================

    story.append(
        P("M7 — AI Judgment, Verification and Chatbot Architecture", h1_style)
    )

    story.append(
        P(
            "The project includes an Ask the Data assistant that "
            "allows users to ask analytical questions in natural "
            "language and receive explanations based on the "
            "cleaned DuckDB dataset.",
            body_style,
        )
    )

    story.append(
        P("Chatbot Workflow", h2_style)
    )

    story.append(
        P(
            "1. The user submits a natural-language business question.<br/>"
            "2. Gemini interprets the question and generates a SQL query.<br/>"
            "3. SQLGlot parses and validates the generated SQL.<br/>"
            "4. DuckDB executes the permitted query in read-only mode.<br/>"
            "5. The query result is passed for a concise business explanation.",
            body_style,
        )
    )

    story.append(
        P("Technology Stack", h2_style)
    )

    story.append(
        P(
            "<b>Python:</b> data processing and application logic.<br/>"
            "<b>Pandas:</b> data cleaning and analysis.<br/>"
            "<b>DuckDB:</b> analytical database and SQL execution.<br/>"
            "<b>SQLGlot:</b> SQL parsing and validation.<br/>"
            "<b>Streamlit:</b> interactive dashboard and chatbot interface.<br/>"
            "<b>Plotly:</b> interactive visualizations.<br/>"
            "<b>Gemini:</b> natural-language interpretation and explanations.<br/>"
            "<b>SciPy:</b> statistical experiment testing.",
            body_style,
        )
    )

    story.append(
        P("Verification and Security Safeguards", h2_style)
    )

    story.append(
        P(
            "The chatbot uses approved analytical tables, SQL parsing "
            "and validation, read-only DuckDB execution, a 30-second "
            "query timeout, and a maximum result limit of 500 rows. "
            "The application should keep API credentials in environment "
            "variables or Streamlit secrets rather than public source code.",
            body_style,
        )
    )

    story.append(
        P("Concrete AI Error Caught and Corrected", h2_style)
    )

    story.append(
        P(
            "An initial AI-assisted check treated 23 November 2026 "
            "as a possible 57th operational night because the raw "
            "timestamps extended to 05:03:47 IST on that date. "
            "However, the business analysis window ended on "
            "22 November 2026. Auditing the records by "
            "order_date_ist showed zero delivered or cancelled orders "
            "on 23 November; the 36 relevant late-arriving records "
            "were REFUNDED (-R) rows linked to 22 November orders. "
            "These refund timestamps did not represent a new night "
            "of operations.",
            body_style,
        )
    )

    story.append(
        P(
            "<b>Correction:</b> The operational window was kept at "
            "56 nights, resulting in fixed store overhead of "
            "Rs. 20,60,800 rather than Rs. 20,97,600. This prevented "
            "an overstatement of fixed store cost by Rs. 36,800.",
            callout_style,
        )
    )

    story.append(
        P("Human Judgment", h2_style)
    )

    story.append(
        P(
            "This example demonstrates that AI-generated interpretations "
            "must be checked against source records, timestamps, and "
            "business definitions. AI accelerated analysis, but the "
            "final decision depended on independent data validation.",
            body_style,
        )
    )

    # ========================================================
    # FINAL — LIMITATIONS AND CONCLUSION
    # ========================================================

    story.append(PageBreak())

    story.append(
        P("Limitations and Validation Notes", h1_style)
    )

    story.append(
        P(
            "• Fixed store costs are allocated across night-enabled "
            "stores and the 56-night analysis window. Different "
            "allocation assumptions may change final contribution.<br/>"
            "• City-wise Q2 Net GMV figures were checked against the "
            "cleaned database output.<br/>"
            "• Experiment findings describe the supplied randomized "
            "assignment and observation period.<br/>"
            "• The report distinguishes variable contribution from "
            "contribution after fixed store costs.<br/>"
            "• AI-generated explanations should be checked against "
            "the executed SQL results.",
            body_style,
        )
    )

    story.append(
        P("Final Conclusion", h1_style)
    )

    story.append(
        P(
            "The analysis shows that Zippto has meaningful late-night "
            "customer demand and strong repeat behaviour. However, "
            "current fully allocated night contribution is negative "
            "at Rs. 24.36 per order. The free-delivery experiment "
            "increased order frequency by 14.85%, but contribution "
            "per assigned user declined significantly and conversion "
            "did not improve significantly.",
            body_style,
        )
    )

    story.append(
        P(
            "The recommended strategy is to avoid blanket subsidies, "
            "investigate city-specific unit economics, and run targeted "
            "experiments that demonstrate profitable incremental "
            "growth before scaling.",
            callout_style,
        )
    )

    story.append(Spacer(1, 10 * mm))

    story.append(
        P("END OF REPORT", subtitle_style)
    )

    # ========================================================
    # 6. BUILD PDF
    # ========================================================

    doc = SimpleDocTemplate(
        str(OUT_PDF),
        pagesize=A4,
        leftMargin=16 * mm,
        rightMargin=16 * mm,
        topMargin=14 * mm,
        bottomMargin=18 * mm,
        title="Zippto Night Owl - Final Business Analytics Report",
        author="Zippto Night Owl Analytics Team",
        subject="Night operations and free-delivery experiment",
    )

    doc.build(
        story,
        onFirstPage=add_page_number,
        onLaterPages=add_page_number,
    )

    print("\n======================================")
    print("PDF REPORT GENERATED SUCCESSFULLY")
    print("======================================")
    print(f"Location: {OUT_PDF}")
    print(f"File size: {OUT_PDF.stat().st_size:,} bytes")
    print("======================================\n")


if __name__ == "__main__":
    build_pdf()


