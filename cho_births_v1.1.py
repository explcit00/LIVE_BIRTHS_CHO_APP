import streamlit as st
import pandas as pd
import io
import re
import base64

# ----------------------------
# 1. REFERENCE DATA
# ----------------------------
CDO_BARANGAYS = [
    "AGUSAN","BAIKINGON","BALUBAL","BALULANG","BAYABAS","BAYANGA","BESIGAN",
    "BONBON","BUGO","BUHUAWEN","BULUA","CAMAMAN-AN","CANITOAN","CARMEN",
    "CONSOLACION","CUGMAN","DANSOLIHON","FS CATANICO","GUSA","INDAHAG",
    "IPONAN","KAUSWAGAN","LAPASAN","LUMBAMBIA","LUMBIA","MACABALAN",
    "MACASANDIG","MAMBUAYA","NAZARETH","PAGALUNGAN","PAGATPAT",
    "PATAG","PIGSAG-AN","PUERTO","PUNTOD","SAN SIMON","TABLON","TAGLIMAO",
    "TAGPANGI","TIGNAPOLOAN","TUBURAN","TUMPAGON"
]

SUB_BRGY_MAP = {
    "CALAANAN": "CANITOAN",
    "PASIL": "KAUSWAGAN",
    "AGORA": "LAPASAN",
    "MACANHAN": "CARMEN",
    "ORO HABITAT": "CANITOAN"
}

CDO_POB = {
    "Barangay 1", "Barangay 2", "Barangay 3", "Barangay 4", "Barangay 5",
    "Barangay 6", "Barangay 7", "Barangay 8", "Barangay 9", "Barangay 10",
    "Barangay 11", "Barangay 12", "Barangay 13", "Barangay 14", "Barangay 15",
    "Barangay 16", "Barangay 17", "Barangay 18", "Barangay 19", "Barangay 20",
    "Barangay 21", "Barangay 22", "Barangay 23", "Barangay 24", "Barangay 25",
    "Barangay 26", "Barangay 27", "Barangay 28", "Barangay 29", "Barangay 30",
    "Barangay 31", "Barangay 32", "Barangay 33", "Barangay 34", "Barangay 35",
    "Barangay 36", "Barangay 37", "Barangay 38", "Barangay 39", "Barangay 40","POB"
}

# ----------------------------
# 2. HELPERS / ENGINES
# ----------------------------

def standardize_barangay(row):
    # .get() is safe, but row['COLUMN'] is often better if you're sure they exist
    addr = str(row.get("ADDRESS", "")).upper()
    spec = str(row.get("SPECIFIC ADDRESS", "")).upper()
    text = f"{addr} {spec}".strip()

    # 1. Handle Empty Data
    if not text or text in ["NAN", "NONE"]:
        return None

    # 2. Check for Sitio/Sub-Barangay first (Most Specific)
    for sitio, parent in SUB_BRGY_MAP.items():
        if sitio.upper() in text:
            return parent

    # 3. Check for general CDO Barangays (Carmen, Balulang, etc.)
    for brgy in CDO_BARANGAYS:
        if brgy.upper() in text:
            return brgy

    # 4. Check for Poblacion Barangays (The 1-40 list)
    # We use .upper() here to match your 'text' variable
    for pob in CDO_POB:
        if pob.upper() in text:
            return "POBLACION"

    # 5. Default Fallback
    return "TRANSIENT"


def generate_health_summary(df, group_col):
    rows = []
    
    if group_col not in df.columns:
        return pd.DataFrame()

    for grp in sorted(df[group_col].dropna().unique()):
        sub = df[df[group_col] == grp]
        total = len(sub)
        if total == 0:
            continue

        # --- GENDER ---
        g = sub["GENDER"].astype(str).str.upper().str.strip()
        male = (g == "M").sum()
        female = (g == "F").sum()

        # --- WEIGHT (FIXED TO CATCH TEXT AND NUMBERS) ---
        # 1. Try numeric first
        w_numeric = pd.to_numeric(sub["WGT. IN GRAMS"], errors="coerce")
        gt2500_num = (w_numeric > 2500).sum()
        lt2500_num = (w_numeric <= 2500).sum()

        # 2. Try text keywords (if your file uses "Greater than 2500")
        w_text = sub["WGT. IN GRAMS"].astype(str).str.upper()
        gt2500_txt = w_text.str.contains("GREATER|>|GT").sum()
        lt2500_txt = w_text.str.contains("LESS|<|LT").sum()

        # Use whichever found more data
        gt2500 = max(gt2500_num, gt2500_txt)
        lt2500 = max(lt2500_num, lt2500_txt)

        # --- REST OF THE CALCULATIONS ---
        pod = sub["PLACE_OF_DELIVERY"].astype(str).str.upper()
        facility = pod.str.contains("HOSP|HOS|HSOP|HEALTH CENTER|HC|LYING").sum()
        home = total - facility

        att = sub["ATTENDANT"].astype(str).str.upper()
        skilled = att.str.contains("MD|PHYSICIAN|MIDWIFE|RHM|PHN|NURSE|MFD").sum()
        nonskilled = att.str.contains("T-HILOT").sum()

        age = pd.to_numeric(sub["AGE"], errors="coerce")
        a1 = ((age >= 10) & (age <= 14)).sum()
        a2 = ((age >= 15) & (age <= 19)).sum()
        a3 = ((age >= 20) & (age <= 24)).sum()
        a4 = (age >= 25).sum()

        prov = sub["GOV/PRI"].astype(str).str.upper()
        gov = prov.str.contains("GOV").sum()
        pri = prov.str.contains("PRI").sum()

        rows.append([
            grp, male, female, total,
            gt2500, lt2500, total,
            facility, home, total, facility / total if total else 0,
            skilled, nonskilled, total, skilled / total if total else 0,
            a1, a2, a3, a4, total, (a1 + a2) / total if total else 0,
            gov, pri, total
        ])

    return pd.DataFrame(rows, columns=[
        "Barangay", "Male", "Female", "Total Count",
        ">2500g", "<2500g", "Total W",
        "Total Facility", "Home", "Total P", "% FBD",
        "Skilled", "Non-Skilled", "Total A", "% SBA",
        "10-14", "15-19", "20-24", "25+",
        "Total Age", "% Teenage",
        "Govt", "Private", "Total G"
    ])
    
def format_annual_summary(df):
    if df.empty: return df
    
    return df.rename(columns={
        "Male": "Male Total",
        "Female": "Female Total",
        "Total Count": "Grand Total",
        ">2500g": ">2500 grams",
        "<2500g": "<2500 grams",
        "Total W": "TOTAL WGT",
        "Total Facility": "FACILITY BASED",
        "Home": "NON FACILITY BASED",
        "Total P": "TOTAL POD",
        "% FBD": "% FACILITY BASED DELIVERY",
        "Skilled": "Skilled Birth Attendant",
        "Non-Skilled": "Non-Skilled Birth Attendant",
        "Total A": "TOTAL SBA",
        "% SBA": "% Skilled Birth Delivery",
        "10-14": "10-14 Y Old",
        "15-19": "15-19 Y Old",
        "20-24": "20-24 Y Old",
        "25+": "25 Y Old and Above",
        "Total Age": "TOTAL AGE",
        "% Teenage": "% Teenage Pregnancy",
        "Govt": "Gov't",
        "Total G": "TOTAL"
    })[[
        "Barangay",
        "Male Total", "Female Total", "Grand Total",
        ">2500 grams", "<2500 grams", "TOTAL WGT",
        "FACILITY BASED", "NON FACILITY BASED", "TOTAL POD",
        "% FACILITY BASED DELIVERY",
        "Skilled Birth Attendant", "Non-Skilled Birth Attendant", "TOTAL SBA",
        "% Skilled Birth Delivery",
        "10-14 Y Old", "15-19 Y Old", "20-24 Y Old",
        "25 Y Old and Above", "TOTAL AGE",
        "% Teenage Pregnancy",
        "Gov't", "Private", "TOTAL"
    ]]

# ----------------------------
# 3. STREAMLIT APP CONFIG
# ----------------------------
st.set_page_config("CHO Births", layout="wide")

def get_base64(path):
    try:
        with open(path, "rb") as f: return base64.b64encode(f.read()).decode()
    except: return ""

bg_img = get_base64("app_bg.png")
logo_img = get_base64("images.png")

st.markdown(f"""
    <style>
    /* 1. Background image for the app - Updated for movement/zoom */
    [data-testid="stApp"] {{
        background-image: url("data:image/jpeg;base64,{bg_img}");
        
        /* 'cover' ensures the image stretches to fill the space without gaps */
        background-size: cover;
        
        /* 'center' ensures the zoom originates from the middle of the image */
        background-position: center center;
        
        /* 'fixed' keeps the image in place while content scrolls over it */
        background-attachment: fixed;
        
        background-repeat: no-repeat;
    }}

    /* Hide default Streamlit header */
    [data-testid="stHeader"] {{
        visibility: hidden;
    }}

    /* 2. Main container (Centered) */
    [data-testid="stAppViewBlockContainer"] {{
        width: 95%; /* Ensures it doesn't hit screen edges when zoomed */
        max-width: 850px;
        margin-left: auto;
        margin-right: auto;
        padding-top: 12rem;
        padding-bottom: 5rem;
        
        /* Box background */
        background-color: rgba(255, 255, 255, 0.9); 
        padding-left: 40px;
        padding-right: 40px;
        border-radius: 20px;
        box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.2);
        margin-top: 50px;
        margin-bottom: 50px;
        
        color: black !important;
    }}

    /* Target all headers, labels, and standard text to be BLACK */
    h1, h2, h3, p, label, .stMarkdown, [data-testid="stMarkdownContainer"] p {{
        color: black !important;
    }}

    /* 3. Top corner header styling */
    .top-header {{
        position: fixed;
        top: 0;
        left: 0;
        width: 100%;
        height: 70px;
        background-color: white;
        display: flex;
        align-items: center;
        padding: 0 40px;
        border-bottom: 3px solid #87b97b;
        z-index: 9999;
        box-shadow: 0 2px 10px rgba(0,0,0,0.1);
    }}

    .logo-img {{
        height: 45px;
        margin-right: 20px;
    }}

    .header-label {{
        font-weight: bold;
        color: black !important;
        font-family: 'Segoe UI', sans-serif;
        font-size: 1.2rem;
    }}

    .main-title {{ 
        font-size: 28px; 
        font-weight: bold; 
        color: black !important; 
        text-align: center; 
        margin-bottom: 30px; 
    }}
    
    .stFileUploader {{
        text-align: center;
        color: black !important;
    }}

    [data-testid="stFileUploadDropzone"] div {{
        color: black !important;
    }}

    /* Table styling */
    th {{
        background-color: #1E3A8A !important;
        color: white !important; 
        font-weight: bold !important;
        text-align: center !important;
    }}
    
    td {{
        color: black !important;
    }}
    
    /* Button styling */
    .stButton>button {{ 
        background-color: #1E3A8A; 
        color: white !important; 
        border-radius: 10px; 
        font-weight: bold; 
    }}
    </style>

    <div class="top-header">
        <img src="data:image/png;base64,{logo_img}" class="logo-img">
        <div class="header-label"><h4>City Health Office | Birth Records Standardizer</h4></div>
    </div>
    """, unsafe_allow_html=True)

st.write("UPLOAD YOUR **RAW DATA** FILE. THE APP WILL AUTOMATICALLY MERGE AND CALCULATE SUMMARIES!")

files = st.file_uploader("*Please ensure the raw data file is properly formatted and columns are correctly labeled before uploading:*",type=["xlsx", "csv"], accept_multiple_files=True)

if files:
    frames = []
    for f in files:
        df = pd.read_csv(f) if f.name.endswith(".csv") else pd.read_excel(f)
        df.columns = df.columns.str.upper().str.strip()

        # UPDATED COLUMN MAP TO FIX WEIGHT ISSUE
        COLUMN_MAP = {
            "PLACE OF DELIVERY": "PLACE_OF_DELIVERY",
            "PLACE OF DEL.": "PLACE_OF_DELIVERY",
            "DELIVERY PLACE": "PLACE_OF_DELIVERY",
            "ATTENDANT AT BIRTH": "ATTENDANT",
            "BIRTH ATTENDANT": "ATTENDANT",
            "WGT (GRAMS)": "WGT. IN GRAMS",
            "WGT.(GRAMS)": "WGT. IN GRAMS",
            "WEIGHT": "WGT. IN GRAMS",
            "BIRTH WEIGHT": "WGT. IN GRAMS",
            "BARANGAY": "ADDRESS"
        }
        df = df.rename(columns=COLUMN_MAP)
        frames.append(df)

    raw = pd.concat(frames, ignore_index=True)
    raw["STD_ADDRESS"] = raw.apply(standardize_barangay, axis=1)
    
    raw_clean = raw.drop(columns=[c for c in ["NAME","MOTHER_NAME","SPECIFIC ADDRESS"] if c in raw.columns])

    # Calculations
    monthly = generate_health_summary(raw_clean, "MONTH")
    annual_raw = generate_health_summary(raw_clean, "STD_ADDRESS")
    annual = format_annual_summary(annual_raw)

    # UI Display
    st.success("Summary generated successfully.")
    
    # Grand Total Calculation for Annual
    numeric_cols = annual.select_dtypes(include=['number']).columns
    totals = annual[numeric_cols].sum()
    
    if "Grand Total" in totals and totals["Grand Total"] > 0:
        totals["% FACILITY BASED DELIVERY"] = totals["FACILITY BASED"] / totals["Grand Total"]
        totals["% Skilled Birth Delivery"] = totals["Skilled Birth Attendant"] / totals["TOTAL SBA"]
        totals["% Teenage Pregnancy"] = (totals["10-14 Y Old"] + totals["15-19 Y Old"]) / totals["TOTAL AGE"]

    total_row = pd.DataFrame(totals).T
    total_row["Barangay"] = "GRAND TOTAL"
    annual_display = pd.concat([annual, total_row], ignore_index=True)

    # 1. Show the Dataframe first
    st.subheader("Annual Health Records Summary")
    st.dataframe(annual_display, use_container_width=True)

    # 2. Add a separator
    #st.markdown("---")

    # 3. Create the Excel file in memory
    # IMPORTANT: Ensure this 'try' block is indented inside 'if files:'
    try:
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
            annual_display.to_excel(writer, index=False, sheet_name='Summary')
            # Optional: formatting can go here
        
        excel_data = output.getvalue()

        # 4. Display the Download Button
        st.download_button(
            label="Download Report",
            data=excel_data,
            file_name="CHO_Birth_Summary.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
    except Exception as e:
        st.error(f"Error generating Excel file: {e}")

  
