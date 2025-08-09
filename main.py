import streamlit as st
import pandas as pd
import plotly.express as px
import networkx as nx
import matplotlib.pyplot as plt
from io import BytesIO
import sqlite3
from sqlite3 import OperationalError

# Custom CSS for minimalist Apple/Google-like theme: Clean, white, subtle shadows, sans-serif
st.markdown("""
    <style>
    body { font-family: 'Helvetica Neue', sans-serif; background-color: #f8f9fa; }
    .stApp { background-color: #ffffff; }
    .block-container { padding: 2rem; box-shadow: 0 4px 12px rgba(0,0,0,0.1); border-radius: 12px; }
    .stButton > button { background-color: #007bff; color: white; border: none; border-radius: 8px; padding: 0.5rem 1rem; }
    .stExpander { border: 1px solid #dee2e6; border-radius: 8px; }
    h1, h2, h3 { color: #333; }
    .tile { background-color: #ffffff; border: 1px solid #dee2e6; border-radius: 12px; padding: 1rem; text-align: center; cursor: pointer; box-shadow: 0 2px 4px rgba(0,0,0,0.05); transition: transform 0.2s; }
    .tile:hover { transform: scale(1.05); }
    </style>
""", unsafe_allow_html=True)

# Sample data generation (from attached doc + AWS landscape). Expandable dict of categories/subcategories/points.
categories = {
    "1. LANDSCAPE ARCHITECTURE": {
        "subcategories": {
            "1.1 System Architecture": [
                {"point": "System Inventory", "question": "Complete inventory of all SAP systems, versions, patch levels.", "weightage": 12, "risk": "High", "score": 8},  # Sample score 1-10
                {"point": "Instance Types & Roles", "question": "Map system roles (DEV, QAS, PRD).", "weightage": 10, "risk": "High", "score": 7},
                # Add more discrete points from doc...
            ],
            # Add other subcats...
        }
    },
    "2. TECHOPS": {
        "subcategories": {
            "2.1 Delivery Playbook": [
                {"point": "Operations Documentation", "question": "Runbooks completeness, incident procedures.", "weightage": 7, "risk": "Medium", "score": 6},
                # ...
            ],
            # ...
        }
    },
    "3. OBSERVABILITY": {},  # Fill similarly
    "4. BUSINESS RESILIENCY": {},
    "5. SECURITY COMPLIANCE": {},
    # Added categories
    "6. CLOUD INTEGRATION & OPTIMIZATION": {
        "subcategories": {
            "6.1 AWS Specific": [
                {"point": "EC2 Sizing", "question": "SAP sizing on AWS EC2.", "weightage": 8, "risk": "Medium", "score": 9},
                # ...
            ]
        }
    },
    "7. COST & RESOURCE OPTIMIZATION": {}  # Expand as needed
}

# Sample landscape systems for visual
systems = ["SAP ECC on AWS EC2", "SAP S/4HANA", "SAP BW/HANA", "SAP PO", "SAP SolMan"]
connections = [("SAP ECC on AWS EC2", "SAP S/4HANA"), ("SAP S/4HANA", "SAP BW/HANA"), ("SAP BW/HANA", "SAP PO"), ("SAP PO", "SAP SolMan")]

# SQLite for data storage (modular, persistent)
conn = sqlite3.connect(':memory:')  # Use file for prod: 'data.db'
try:
    df = pd.DataFrame(columns=['category', 'subcategory', 'point', 'question', 'weightage', 'risk', 'score'])
    df.to_sql('assessments', conn, if_exists='replace', index=False)
except OperationalError:
    pass

# Function to generate sample data (AWS landscape)
def generate_sample_data():
    sample_df = pd.DataFrame([
        # Flatten categories into DF rows
        {"category": "1. LANDSCAPE ARCHITECTURE", "subcategory": "1.1 System Architecture", "point": "System Inventory", "question": "...", "weightage": 12, "risk": "High", "score": 8, "gaps": "Missing docs", "suggestions": "Query SLD for inventory."},
        # Add ~150 rows from doc, but sample for brevity
    ] * 10)  # Repeat for demo
    sample_df.to_sql('assessments', conn, if_exists='append', index=False)
    return sample_df

# Function for color-coding health (green >80%, yellow 50-80%, red <50%)
def get_health_color(score_pct):
    if score_pct > 80: return "#4CAF50"
    elif score_pct > 50: return "#FFC107"
    else: return "#F44336"

# Function to draw landscape graph
def draw_landscape_graph():
    G = nx.Graph()
    G.add_nodes_from(systems)
    G.add_edges_from(connections)
    pos = nx.spring_layout(G)
    fig, ax = plt.subplots()
    nx.draw(G, pos, with_labels=True, node_color='skyblue', node_size=2000, edge_color='gray', ax=ax)
    buf = BytesIO()
    fig.savefig(buf, format="png")
    buf.seek(0)
    return buf

# Multi-page app
st.sidebar.title("Navigation")
page = st.sidebar.radio("Go to", ["Home", "Data Collection", "Analysis", "Dashboard"])

if page == "Home":
    st.title("SAP Landscape Analyzer")
    st.markdown("AI-Powered Tool for Gap Analysis & Suggestions. Built by Grok.")
    st.markdown("How to use: Collect data, analyze, view dashboard.")

    # 3 Tiles
    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown('<div class="tile">Data Collection</div>', unsafe_allow_html=True)
    with col2:
        st.markdown('<div class="tile">Run Analysis</div>', unsafe_allow_html=True)
    with col3:
        st.markdown('<div class="tile">View Dashboard</div>', unsafe_allow_html=True)

elif page == "Data Collection":
    st.title("Data Collection")
    # Manual/Automated options
    option = st.selectbox("Method", ["Manual Upload", "Automated (Describe RFC)"])
    if option == "Manual Upload":
        uploaded_file = st.file_uploader("Upload Excel/CSV (e.g., exports from SLD, STMS)", type=['xlsx', 'csv'])
        if uploaded_file:
            df_upload = pd.read_excel(uploaded_file) if 'xlsx' in uploaded_file.name else pd.read_csv(uploaded_file)
            # Validation (simple AI-like: check columns, logic)
            if 'score' not in df_upload.columns:
                st.error("Logical error: Missing 'score' column. Add scores 1-10.")
            else:
                df_upload.to_sql('assessments', conn, if_exists='append', index=False)
                st.success("Data uploaded and validated.")
    else:
        st.markdown("Automated: Use RFC to query e.g., RFCDES. Paste JSON output below.")
        json_input = st.text_area("Paste JSON")
        if json_input:
            try:
                data = pd.read_json(json_input)
                # Simple validation
                if data.empty:
                    st.error("Error: Empty data. Ensure valid JSON from RFC.")
                else:
                    data.to_sql('assessments', conn, if_exists='append', index=False)
                    st.success("Automated data loaded.")
            except ValueError:
                st.error("Syntax error: Invalid JSON. Correct format.")

    # Sample gen button
    if st.button("Generate Sample Data (AWS Landscape)"):
        generate_sample_data()
        st.success("Sample data loaded for testing.")

elif page == "Analysis":
    st.title("Run Analysis")
    if st.button("Analyze"):
        df = pd.read_sql('SELECT * FROM assessments', conn)
        if df.empty:
            st.warning("No data. Collect first.")
        else:
            # Compute weighted scores, gaps, suggestions (tailored)
            df['weighted_score'] = df['score'] * df['weightage'] / 100  # Sample calc
            grouped = df.groupby('category').agg({'weighted_score': 'mean', 'score': 'mean'})
            grouped['health_pct'] = grouped['score'] / 10 * 100
            st.dataframe(grouped)
            # Suggestions: Templated
            for idx, row in df.iterrows():
                if row['score'] < 5:
                    st.write(f"Gap in {row['point']}: {row['gaps']}. Suggestion: {row['suggestions']} Tailored for AWS: Use EC2 auto-scaling.")

elif page == "Dashboard":
    st.title("SAP Landscape Dashboard")
    df = pd.read_sql('SELECT * FROM assessments', conn)
    if df.empty:
        st.warning("Analyze data first.")
    else:
        # Overview: Color-coded category cards
        cols = st.columns(len(categories))
        for i, cat in enumerate(categories):
            with cols[i]:
                score_pct = df[df['category'] == cat]['score'].mean() / 10 * 100
                color = get_health_color(score_pct)
                st.markdown(f'<div class="tile" style="background-color: {color};">{cat}<br>{score_pct:.1f}% Health</div>', unsafe_allow_html=True)

        # Visual: Landscape graph
        st.subheader("Pictorial Landscape Representation")
        graph_buf = draw_landscape_graph()
        st.image(graph_buf)

        # Charts: Interactive
        st.subheader("Category Scores")
        fig_bar = px.bar(df, x='category', y='score', color='risk', title="Scores by Category")
        st.plotly_chart(fig_bar)

        # Drill-down: Expanders per category
        for cat in categories:
            with st.expander(cat):
                sub_df = df[df['category'] == cat]
                st.dataframe(sub_df)
                fig_pie = px.pie(sub_df, values='weightage', names='point', title="Weightage Distribution")
                st.plotly_chart(fig_pie)
                # More visuals: Heatmap for gaps
                fig_heat = px.density_heatmap(sub_df, x='point', y='score', title="Gap Heatmap")
                st.plotly_chart(fig_heat)

# Close DB
conn.close()