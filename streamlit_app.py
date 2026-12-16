import io
import streamlit as st
import pandas as pd
import sqlite3
import os
import xml.etree.ElementTree as ET
from pathlib import Path
import plotly.express as px
import pypdfium2 as pdfium
import streamlit.components.v1 as components

ITPM_DIR = Path("itpm_docs")

MIME_TYPES = {
    ".pdf": "application/pdf",
    ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    ".xml": "application/xml",
}


@st.cache_data
def render_pdf_pages(pdf_path_str: str) -> list[bytes]:
    pdf = pdfium.PdfDocument(pdf_path_str)
    rendered_pages = []
    try:
        for page_index in range(len(pdf)):
            page = pdf[page_index]
            try:
                bitmap = page.render(scale=2)
                try:
                    image = bitmap.to_pil()
                    try:
                        with io.BytesIO() as image_bytes:
                            image.save(image_bytes, format="PNG")
                            rendered_pages.append(image_bytes.getvalue())
                    finally:
                        image.close()
                finally:
                    bitmap.close()
            finally:
                page.close()
    finally:
        pdf.close()
    return rendered_pages


@st.cache_data
def parse_ms_project_xml(xml_path_str: str) -> pd.DataFrame:
    tree = ET.parse(xml_path_str)
    root = tree.getroot()
    ns = {"ms": "http://schemas.microsoft.com/project"}

    rows = []
    for task in root.findall(".//ms:Task", ns):
        name = task.findtext("ms:Name", default="", namespaces=ns)
        start = task.findtext("ms:Start", default="", namespaces=ns)
        finish = task.findtext("ms:Finish", default="", namespaces=ns)
        summary = task.findtext("ms:Summary", default="0", namespaces=ns)
        critical = task.findtext("ms:Critical", default="0", namespaces=ns)
        outline = task.findtext("ms:OutlineNumber", default="", namespaces=ns)

        if start and finish and summary != "1" and start != finish:
            rows.append({
                "Task": f"{outline} {name}",
                "Start": pd.to_datetime(start),
                "Finish": pd.to_datetime(finish),
                "Path": "Critical Path" if critical == "1" else "Non-Critical",
            })

    return pd.DataFrame(rows, columns=["Task", "Start", "Finish", "Path"])


def display_artifact(filename: str, key: str):
    XLSX_CHARTS = {
        "Weighted Scoring Model.xlsx": "WeightedScoringModel.png",
        "Project Resource Histogram.xlsx": "ResourceHistogram.png",
        "Pareto Chart.xlsx": "ParetoChart.png",
        "Weighted Scoring Model- Vendor Proposals.xlsx": "VendorProposals.png",
    }

    file_path = ITPM_DIR / filename
    if not file_path.exists():
        alt_path = ITPM_DIR / f"{file_path.stem.rstrip()} {file_path.suffix}"
        if alt_path.exists():
            file_path = alt_path
        else:
            st.warning(f"Missing file: `{filename}`")
            return

    file_type = file_path.suffix.lower()
    if file_type == ".pdf":
        pages = render_pdf_pages(str(file_path))
        st.image(
            pages,
            caption=[f"Page {page_number}" for page_number in range(1, len(pages) + 1)],
            width="stretch",
        )
    elif file_type == ".xlsx":
        chart_filename = XLSX_CHARTS.get(file_path.name)
        if chart_filename:
            chart_path = ITPM_DIR / chart_filename
            if chart_path.exists():
                st.image(str(chart_path), use_container_width=True)
        workbook_data = pd.read_excel(file_path, dtype="string")
        st.dataframe(workbook_data, width="stretch")
    elif file_type == ".xml":
        st.info("The interactive project schedule is available in Tab 2: Scope & Schedule.")

    st.download_button(
        label=f"⬇️ Download {file_path.name}",
        data=file_path.read_bytes(),
        file_name=file_path.name,
        mime=MIME_TYPES.get(file_type, "application/octet-stream"),
        key=key,
    )


# 1. Page Configuration
st.set_page_config(page_title="Neal Kauffman | Professional Portfolio", page_icon="📊", layout="wide")

# --- CUSTOM CSS FOR HIGH-VISIBILITY TABS & HOME CARDS ---
st.markdown("""
    <style>
    /* Make the tab text much larger and bold (Adjusted to 18px to fit 5 tabs) */
    button[data-baseweb="tab"] {
        font-size: 18px !important;
        font-weight: bold !important;
        color: #555;
    }
    /* Highlight the active tab with a distinct color */
    button[data-baseweb="tab"][aria-selected="true"] {
        color: #ff4b4b !important;
    }
    /* Make the underline thicker */
    div[data-baseweb="tab-highlight"] {
        background-color: #ff4b4b !important;
        height: 4px !important;
    }
    /* Card layout for Home Directory */
    .nav-container {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
        gap: 16px;
        margin-top: 20px;
        margin-bottom: 25px;
    }
    .nav-card {
        background-color: var(--secondary-background-color, #1e2530);
        border: 1px solid rgba(128, 128, 128, 0.2);
        border-radius: 12px;
        padding: 20px;
        transition: transform 0.2s ease, border-color 0.2s ease, box-shadow 0.2s ease;
    }
    .nav-card:hover {
        transform: translateY(-4px);
        border-color: #ff4b4b;
        box-shadow: 0 6px 16px rgba(0, 0, 0, 0.25);
    }
    .nav-card-title {
        font-size: 1.15rem;
        font-weight: 700;
        margin-bottom: 8px;
        display: flex;
        align-items: center;
        gap: 8px;
        color: var(--text-color, #ffffff);
    }
    .nav-card-desc {
        font-size: 0.9rem;
        color: rgba(200, 200, 200, 0.85);
        line-height: 1.45;
        margin: 0;
    }
    .st-key-itpm_artifact_selector label {
        color: #ff4b4b !important;
        font-size: 1.3rem !important;
        font-weight: 800 !important;
    }
    </style>
""", unsafe_allow_html=True)

# --- INITIALIZE SESSION STATE FOR SCOREBOARD ---
if 'step' not in st.session_state:
    st.session_state.step = 1 
if 'num_teams' not in st.session_state:
    st.session_state.num_teams = 2
if 'teams' not in st.session_state:
    st.session_state.teams = []
if 'feedback_msg' not in st.session_state:
    st.session_state.feedback_msg = "READY TO PLAY"

# --- 2. DYNAMIC NAVIGATION SIDEBAR ---
st.sidebar.title("Navigation")

# Flipped the order of Case Studies and Games/Apps
category = st.sidebar.selectbox("Choose a Section:", 
    ["Main", "Case Studies", "Games/Apps", "Resources", "Site Architecture"]
)

if category == "Main":
    page = st.sidebar.radio("Go to:", ["Home", "About Me"])
elif category == "Case Studies":
    page = st.sidebar.radio("Go to:", [
        "IMDB Insights", 
        "ITPM Prioritization Business Case", 
        "Systems Analysis & Architecture", 
        "More Coming Soon!"
    ])
elif category == "Games/Apps":
    page = st.sidebar.radio("Go to:", ["Trivia Scoreboard", "Alien Invasion Game"])
elif category == "Resources":
    page = st.sidebar.radio("Go to:", ["Reference Guide"])
elif category == "Site Architecture":
    page = st.sidebar.radio("Go to:", ["System Health", "Tech Stack"])

# --- SYSTEM HEALTH TEASER (DYNAMIC VERSION) ---
st.sidebar.markdown("---")

# Default values
uptime_display = "99.9%"
status_icon = "🟢"

# Calculate Live Uptime from CSV
file_path = "app_performance_log.csv"
if os.path.exists(file_path):
    try:
        stats_df = pd.read_csv(file_path, names=["Timestamp", "App", "Load Time (s)", "Status"])
        if not stats_df.empty:
            total_pings = len(stats_df)
            successes = len(stats_df[stats_df["Status"] == "Success"])
            uptime_pct = (successes / total_pings) * 100
            uptime_display = f"{uptime_pct:.1f}%"
            
            # Change icon to yellow if uptime drops below 95%
            if uptime_pct < 95:
                status_icon = "🟡"
    except:
        pass

st.sidebar.markdown(f"{status_icon} **System Status:** All apps online")
st.sidebar.caption(f"CI/CD Pipeline: Active | Uptime: {uptime_display}")

if page == "Home":
    st.title("Welcome to My Professional Portfolio")
    st.markdown("""
    ### Hello! I’m Neal Kauffman, a Technology Management student at East Texas A&M University and a graduate of Collin College, where I earned an Associate of Applied Science in Computer Information Systems.

This portfolio began as a showcase for my data analytics work and is growing into a broader collection of projects across information technology, systems, data, and technology management.

Currently hosted: data analytics projects, SQL work, Python development, and data visualization.

Coming soon: systems administration, IT project management, Windows and Linux labs, networking, scripting, and IBM Z/mainframe-related work.
    """)
    
    st.markdown("""
    <p style="font-size: 1.05rem; opacity: 0.9;">
        Use the navigation menu on the left to explore:
    </p>

    <div class="nav-container">
        <div class="nav-card">
            <div class="nav-card-title">🎬 IMDB Insights</div>
            <p class="nav-card-desc">Full ETL pipeline extracting raw records into SQL and Power BI dashboards.</p>
        </div>
        <div class="nav-card">
            <div class="nav-card-title">📋 ITPM Business Case</div>
            <p class="nav-card-desc">Executive project prioritization matrix, financial ROI models, and cost-reduction analysis.</p>
        </div>
        <div class="nav-card">
            <div class="nav-card-title">🏗️ Systems Analysis & Arch</div>
            <p class="nav-card-desc">End-to-end SDLC order system case study: DFDs, UML models, 3NF SQL schema, and 3-tier AWS architecture.</p>
        </div>
        <div class="nav-card">
            <div class="nav-card-title">🛠️ Interactive Apps</div>
            <p class="nav-card-desc">Custom-built Python tools, game logic, and dynamic state engines like the Trivia Scoreboard.</p>
        </div>
        <div class="nav-card">
            <div class="nav-card-title">👾 Game Dev</div>
            <p class="nav-card-desc">Object-oriented architecture, collision logic, and loop engines for a Python space shooter.</p>
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    st.info("Select a project from the sidebar to get started!")

elif page == "About Me":
    st.title("About Me")
    
    # 1. ADD YOUR PHOTO HERE
    photo_filename = "495352114_10162816845657138_4891462490022732075_n.jpg"
    
    try:
        st.image(photo_filename, caption="Neal Kauffman", width=250)
    except FileNotFoundError:
        st.error(f"Image not found. Please place '{photo_filename}' in your VS Code folder.")
    st.markdown("""
    I am currently an Online Data Researcher with a strong foundation in Python and SQL. 
    
    Before pursuing my degree in Computer Systems and transitioning into data analytics, I spent several years managing fast-paced environments in the restaurant industry as a Front of House Manager and Bartender. 
    
    This background gave me a unique perspective on customer experience, daily operations, and the critical importance of making accurate, data-driven business decisions to improve efficiency.
                
                **Technical Toolbox:**
    - **Languages:** SQL (T-SQL, SQLite), Python
    - **Tools:** Excel (Power Query, VBA), Power BI, Streamlit, Git, AI
    - **Education:** Computer Information Systems at Collin College - Completion Summer 2026
    - **Certs:** Google Data Analytics Professional Certificate         
    """)

elif page == "System Health":
    st.title("⚙️ System Health (CI/CD)")
    st.subheader("Automated Performance Tracking")
    st.markdown("""
    As an analyst, I believe in tracking everything—including my own portfolio. 
    This live dashboard reads from a CSV generated daily by a custom **GitHub Actions CI/CD pipeline** that I built. It uses **Selenium** to test my apps, ensuring zero cold-starts and logging the server response times.
    """)
    
    # Point this to your new CSV file
    file_path = "app_performance_log.csv"
    
    if os.path.exists(file_path):
        try:
            # Load the data
            df = pd.read_csv(file_path, names=["Timestamp", "App", "Load Time (s)", "Status"])
            df['Timestamp'] = pd.to_datetime(df['Timestamp'])
            
            # Filter for successful loads to chart
            success_df = df[df["Status"] == "Success"]
            
            if not success_df.empty:
                # Pivot data for the multi-line chart
                chart_data = success_df.pivot(index="Timestamp", columns="App", values="Load Time (s)")
                
                st.line_chart(
                    chart_data, 
                    x_label="Time of Ping", 
                    y_label="Server Load Time (Seconds)")
                                            
                
                with st.expander("View Raw Automated ETL Logs"):
                    st.dataframe(df.sort_values(by="Timestamp", ascending=False), use_container_width=True)
            else:
                st.info("Pipeline is live. Waiting for first successful data points...")
                
        except Exception as e:
            st.warning(f"Could not load performance logs. ({e})")
    else:
        st.info("Performance pipeline initialized. Data will appear after the next automated run.")
        st.divider()
        
elif page == "Tech Stack":
    st.title("🛠️ Tech Stack & Architecture Rationale")
    st.markdown("""
    A data project is only as reliable as the infrastructure it runs on. 
    Here is a breakdown of the tools I selected to build, deploy, and maintain this portfolio.
    """)

    col1, col2 = st.columns(2)
    
    with col1:
        st.info("""
        **Frontend & Hosting:** Streamlit Community Cloud
        
        Chosen for its ability to rapidly deploy Python-based data applications. It allows me to bridge the gap between complex data logic and a clean user interface without the overhead of maintaining a separate React or JavaScript frontend.
        """)
        
        st.success("""
        **Database Engine:** SQLite
        
        Selected for the IMDB Case Study to provide lightweight, embedded SQL querying. By compiling the database locally at runtime, I avoid the latency, API bottlenecks, and costs associated with a dedicated cloud database for static portfolio data.
        """)
        
    with col2:
        st.warning("""
        **Automation & CI/CD:** GitHub Actions + Selenium
        
        Used to engineer a custom ETL testing pipeline. To prevent the free-tier server from hibernating, a headless Chrome browser spins up twice a day on an Ubuntu virtual machine, verifies the UI renders correctly, and commits the performance logs back to the repository.
        """)
        
        st.error("""
        **Data Processing:** Pandas 
        
        The core engine for my data manipulation. Utilized heavily across the portfolio for fast CSV parsing, programmatic data transformation, and feeding clean, structured data into the Streamlit visualization layers.
        """)

elif page == "Trivia Scoreboard":
    st.title("🏆 Interactive Trivia Scoreboard")
     # --- STEP 1: TEAM COUNT SCREEN ---
    if st.session_state.step == 1:
        st.title("🏅 Game Setup")
        st.session_state.num_teams = st.number_input(
            "How many teams? (Max 6)", min_value=1, max_value=6, value=2, step=1
        )
        if st.button("Next: Set Up Teams ➡️", use_container_width=True):
            st.session_state.step = 2
            st.rerun()

    # --- STEP 2: TEAM NAMES & COLORS SCREEN ---
    elif st.session_state.step == 2:
        st.title("🎨 Team Setup")
        colors = ["Red", "Blue", "Green", "Yellow", "Purple", "Orange"]
        temp_teams = []
        
        for i in range(st.session_state.num_teams):
            col1, col2 = st.columns(2)
            with col1:
                name = st.text_input(f"Team {i+1} Name", value=f"Team {i+1}", key=f"name_{i}")
            with col2:
                color = st.selectbox(f"Team {i+1} Color", options=colors, key=f"color_{i}")
            
            temp_teams.append({"name": name, "color": color, "score": 0.0})
            
        st.divider()
        if st.button("🚀 Start Game!", use_container_width=True, type="primary"):
            st.session_state.teams = temp_teams
            st.session_state.step = 3
            st.rerun()

    # --- STEP 3: MAIN SCOREBOARD SCREEN ---
    elif st.session_state.step == 3:
        st.title("🎯 Live Scoreboard")
        st.info(f"**{st.session_state.feedback_msg}**")
        st.divider()
        
        hex_map = {
            "Red": "#b31f1f", "Blue": "#439af1", "Green": "#06c235",
            "Yellow": "#eec10c", "Purple": "#593DAC", "Orange": "#ee7c0a"
        }

        max_score = max([t["score"] for t in st.session_state.teams]) if st.session_state.teams else 0
        cols = st.columns(len(st.session_state.teams))
        
        for i, col in enumerate(cols):
            team = st.session_state.teams[i]
            with col:
                leader_marker = "👑 " if team["score"] == max_score and max_score > 0 else ""
                team_hex = hex_map.get(team['color'], "#ffffff")
                st.markdown(f"""
                    <div style='background-color: {team_hex}; padding: 15px; border-radius: 10px; text-align: center; border: 2px solid #333; margin-bottom: 15px;'>
                        <h2 style='margin: 0; color: black;'>{leader_marker}{team['name']}</h2>
                    </div>
                """, unsafe_allow_html=True)
                
                score_display = int(team["score"]) if team["score"].is_integer() else team["score"]
                st.metric(label="Score", value=score_display)
                
                if st.button("Song Name (+1)", key=f"song_{i}", use_container_width=True):
                    st.session_state.teams[i]["score"] += 1
                    st.session_state.feedback_msg = f"★ {team['name']} scored Song Name! ★"
                    st.rerun()
                if st.button("Artist (+1)", key=f"art_{i}", use_container_width=True):
                    st.session_state.teams[i]["score"] += 1
                    st.session_state.feedback_msg = f"★ {team['name']} scored Artist! ★"
                    st.rerun()
                if st.button("Extra (+1)", key=f"ext_{i}", use_container_width=True):
                    st.session_state.teams[i]["score"] += 1
                    st.session_state.feedback_msg = f"★ {team['name']} scored Extra! ★"
                    st.rerun()
                    
                st.markdown("---") 
                
                if st.button("Partial (+0.5)", key=f"part_{i}", use_container_width=True):
                    st.session_state.teams[i]["score"] += 0.5
                    st.session_state.feedback_msg = f"★ {team['name']} scored Partial! ★"
                    st.rerun()
                    
                if st.button("Bonus (+3)", key=f"bon_{i}", type="primary", use_container_width=True):
                    st.session_state.teams[i]["score"] += 3
                    st.session_state.feedback_msg = f"🔥 {team['name']} scored a BONUS! 🔥"
                    st.balloons() 
                    st.rerun()
                    
                if st.button("Steal (+1)", key=f"steal_{i}", use_container_width=True):
                    st.session_state.teams[i]["score"] += 1
                    st.session_state.feedback_msg = f"🥷 {team['name']} stole a point! 🥷"
                    st.rerun()
                if st.button("Adjust (-1)", key=f"adj_{i}", use_container_width=True):
                    st.session_state.teams[i]["score"] -= 1
                    st.session_state.feedback_msg = f"Adjusted {team['name']}'s score."
                    st.rerun()

        st.divider()
        col_reset, col_exit = st.columns(2)
        with col_reset:
            if st.button("⚠️ Reset Scores", use_container_width=True):
                for t in st.session_state.teams:
                    t["score"] = 0.0
                st.session_state.feedback_msg = "SCORES RESET"
                st.rerun()
        with col_exit:
            if st.button("❌ End Game (Start Over)", use_container_width=True):
                st.session_state.step = 1
                st.session_state.teams = []
                st.session_state.feedback_msg = "READY TO PLAY"
                st.rerun()

elif page == "Alien Invasion Game":
    st.title("👾 Alien Invasion: Python Game Development")
    
    st.markdown("""
    ### Project Overview
    This project is a classic 2D space arcade shooter built entirely in Python using the **Pygame** library. 
    It demonstrates core software engineering principles, including **Object-Oriented Programming (OOP)**, 
    asynchronous event handling, and real-time asset management, all compiled to WebAssembly for the browser.
    """)
    
    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Key Features")
        st.write("""
        - **Dynamic Difficulty:** Alien fleet speed increases as the player progresses.
        - **Asset Management:** Custom sprite handling for ships, bullets, and enemies.
        - **Scoring System:** High-score tracking and arcade-style auto-restarts.
        """)
        
    with col2:
        st.subheader("Technical Stack")
        st.code("""
import pygame
import sys
from settings import Settings
from ship import Ship
        """, language='python')

    # Add a visual divider before the playable game section
    st.divider()

    st.header("🎮 Play the Game")
    st.info("Click the black screen below to focus the game, then use your **Spacebar** to shoot and **Left/Right Arrow Keys** to move!")

    game_url = "https://ntkauffman1.github.io/alien-invasion-game/"

    components.iframe(game_url, width=1200, height=850, scrolling=False)

elif page == "IMDB Insights":
    st.title("🎬 Case Study: IMDB Data Warehouse")
    
    # --- 5 BIG TABS ---
    tab_sql, tab_excel, tab_pbi, tab_python, tab_html = st.tabs([
        "SQL Cleaning Scripts & Queries", 
        "Excel Data Prep",
        "Power BI Dashboard", 
        "Python Correlation Analysis", 
        "Project Findings Page"
    ])

    with tab_sql:
        st.subheader("🔍 SQL Portfolio Showcase")
        
        # --- NEW ADDITION: Download SQL file ---
        try:
            with open("IMDB_Project_Queries_Revised.sql", "rb") as sql_file:
                st.download_button(
                    label="📂 Download Full T-SQL Script (.sql)",
                    data=sql_file,
                    file_name="IMDB_Project_Queries_Revised.sql",
                    mime="application/sql"
                )
        except FileNotFoundError:
            st.warning("SQL file 'IMDB_Project_Queries_Revised.sql' not found in the repository.")
        
        st.write("Select a script below to see the T-SQL logic I wrote, followed by a live preview:")
        
        query_selection = st.selectbox("Select Script:", [
            "1. ETL: Dynamic Data Cleaning (Votes)",
            "2. Analysis: The Decade Trend",
            "3. Analysis: Genre Dominance",
            "4. ETL: The Final Power BI View"
        ])

        # --- AUTO-BUILD THE DATABASE ---
        if not os.path.exists('imdb.db'):
            try:
                raw_df = pd.read_csv('IMBD_Final_CSV.csv')
                raw_df.columns = raw_df.columns.str.strip()
                if 'title' in raw_df.columns:
                    raw_df = raw_df.drop(columns=['title'])
                setup_conn = sqlite3.connect('imdb.db')
                raw_df.to_sql('movies', setup_conn, if_exists='replace', index=False)
                setup_conn.close()
            except FileNotFoundError:
                st.error("Missing 'IMBD_Final_CSV.csv'. Please upload it to GitHub!")
                st.stop() 

        try:
            conn = sqlite3.connect('imdb.db')
            
            if query_selection == "1. ETL: Dynamic Data Cleaning (Votes)":
                st.markdown("**Objective:** Convert a dirty string column containing 'M' (millions) and 'K' (thousands) into a usable numeric format.")
                st.code('''
UPDATE Movies
SET Votes_Clean = CASE 
    WHEN Votes LIKE '%M' THEN TRY_CAST(REPLACE(Votes, 'M', '') AS DECIMAL(10,2)) * 1000000
    WHEN Votes LIKE '%K' THEN TRY_CAST(REPLACE(Votes, 'K', '') AS DECIMAL(10,2)) * 1000
    ELSE TRY_CAST(REPLACE(Votes, ',', '') AS DECIMAL(10,2))
END;
                ''', language='sql')
                query = 'SELECT Title, "Start Year", Votes, "Popularity Tier" FROM movies LIMIT 15'
                df = pd.read_sql_query(query, conn)
                st.dataframe(df, use_container_width=True)

            elif query_selection == "2. Analysis: The Decade Trend":
                st.markdown("**Objective:** Group movies by decade to analyze rating trends.")
                st.code('''
SELECT 
    FLOOR(Start_Year / 10) * 10 AS Decade,
    COUNT(*) AS Total_Movies,
    CAST(AVG(Rating) AS DECIMAL(10,2)) AS Avg_Rating
FROM Movies
WHERE Start_Year IS NOT NULL
GROUP BY FLOOR(Start_Year / 10) * 10
ORDER BY Decade DESC;
                ''', language='sql')
                query = 'SELECT Decade, COUNT(*) AS Total_Movies, ROUND(AVG(Rating), 2) AS Avg_Rating FROM movies WHERE Decade IS NOT NULL GROUP BY Decade ORDER BY Decade DESC'
                df = pd.read_sql_query(query, conn)
                col1, col2 = st.columns([1, 2])
                with col1: st.dataframe(df, use_container_width=True)
                with col2: st.line_chart(data=df.set_index('Decade')['Avg_Rating'])

            elif query_selection == "3. Analysis: Genre Dominance":
                st.markdown("**Objective:** Identify which genres produce the most content and calculate quality.")
                st.code('''
SELECT TOP 10
    Genre,
    COUNT(*) AS Movie_Count,
    CAST(AVG(Rating) AS DECIMAL(10,2)) AS Genre_Avg_Rating
FROM Movies
GROUP BY Genre
ORDER BY Movie_Count DESC;
                ''', language='sql')
                query = "SELECT Genre, COUNT(*) AS Movie_Count, ROUND(AVG(Rating), 2) AS Genre_Avg_Rating FROM movies WHERE Genre IS NOT NULL GROUP BY Genre ORDER BY Movie_Count DESC LIMIT 10"
                df = pd.read_sql_query(query, conn)
                col1, col2 = st.columns([1, 2])
                with col1: st.dataframe(df, use_container_width=True)
                with col2: st.bar_chart(data=df.set_index('Genre')['Movie_Count'])

            elif query_selection == "4. ETL: The Final Power BI View":
                st.markdown("**Objective:** Final standardized View for Power BI ingestion.")
                st.code('''
CREATE OR ALTER VIEW v_Master_Movies AS
SELECT
    Title,
    Start_Year,
    FLOOR(Start_Year / 10) * 10 AS Decade,
    CAST(Rating AS DECIMAL(10,2)) AS Rating,
    Votes_Clean AS Votes, 
    TRIM(Genre) AS Genre,
    CASE
        WHEN Votes_Clean >= 10000 THEN 'High Popularity'
        WHEN Votes_Clean >= 1000 THEN 'Medium Popularity'
        ELSE 'Low Popularity'
    END AS Popularity_Category,
    Stars
FROM Movies;
                ''', language='sql')
                df = pd.read_sql_query("SELECT * FROM movies LIMIT 100", conn)
                st.dataframe(df, use_container_width=True)

            st.divider()
            csv_data = df.to_csv(index=False).encode('utf-8')
            st.download_button("📥 Download Cleaned CSV Result", data=csv_data, file_name='Neal_Kauffman_IMDB_Cleaned.csv', mime='text/csv')
            conn.close()
        except Exception as e:
            st.error(f"Error loading data: {e}")

    with tab_excel:
        st.subheader("📊 Part 1: Excel Data Prep")
        st.markdown("""
        Before the data reached the SQL Warehouse, I utilized Microsoft Excel to perform initial auditing and sanity checks.
        
        **Cleaning Logic and Steps Applied:**
        - **Data Auditing:** Used Pivot Tables to identify inconsistent naming and rating outliers.
        - **Formatting:** Normalized the `Start Year` column and stripped hidden whitespace.
        - **VLOOKUP:** Cross-referenced title lists to ensure data integrity across exports.
        - **Macro:** Update Dashboard Macro added to Pivot Tab.
        - **Documentation:** Steps, Formulas, and Logic documented in Deliverables Tab.
        """)
        
        # --- NEW ADDITION: Raw Data Download ---
        try:
            with open("IMDB_Raw_Data.csv", "rb") as raw_file:
                st.download_button(
                    label="📄 Download Raw Data (.csv)",
                    data=raw_file,
                    file_name="IMDB_Raw_Data.csv",
                    mime="text/csv"
                )
        except FileNotFoundError:
            st.warning("Raw Data file 'IMDB_Raw_Data.csv' not found in the repository.")
            
        try:
            with open("IMBD_Cleaned_Final.xlsm", "rb") as file:
                st.download_button(
                    label="📂 Download Cleaned Excel Workbook (.xlsm)",
                    data=file,
                    file_name="IMDB_Cleaned_Final.xlsm",
                    mime="application/vnd.ms-excel.sheet.macroEnabled.12"
                )
        except FileNotFoundError:
            st.warning("Excel file 'IMBD_Cleaned_Final.xlsm' not found in the repository.")

    # =========================================================================
    # TAB 3: POWER BI
    # =========================================================================
    with tab_pbi:
        st.subheader("📈 Executive Power BI Dashboard")
        st.markdown("""
        I connected Power BI directly to the cleaned SQL Data Warehouse to build an interactive dashboard tracking genre performance and rating trends over time. 
        This acts as the final reporting layer for business stakeholders.
        """)
        
        try:
            st.image("dashboard.png", caption="IMDB Analytics Interactive Dashboard", use_container_width=True)
        except FileNotFoundError:
            st.warning("Upload 'dashboard.png' to GitHub to see the image preview here.")
            
        col1, col2 = st.columns(2)
        with col1:
            try:
                with open("IMDB_Analytics_Dashboard.pbix", "rb") as file:
                    st.download_button("📊 Download Interactive .pbix File", data=file, file_name="IMDB_Analytics_Dashboard.pbix", mime="application/octet-stream")
            except FileNotFoundError: pass
        with col2:
            try:
                with open("IMDB_Analytics_Dashboard.pdf", "rb") as file:
                    st.download_button("📄 Download Dashboard as PDF", data=file, file_name="IMDB_Analytics_Dashboard.pdf", mime="application/pdf")
            except FileNotFoundError: pass

    # =========================================================================
    # TAB 4: PYTHON ANALYSIS
    # =========================================================================
    with tab_python:
        st.subheader("🐍 Python Statistical Analysis")
        st.markdown("""
        Using `pandas`, `seaborn`, and `pyodbc`, I connected directly to the SQL Server to analyze statistical correlations. 
        Specifically, I wanted to answer: *Does the popularity of a movie (Votes) correlate with higher Ratings?*
        """)
        
        col1, col2 = st.columns(2)
        with col1:
            try:
                st.image("heatmap.png", caption="Correlation Heatmap Matrix", use_container_width=True)
            except FileNotFoundError: pass
        with col2:
            try:
                st.image("scatter_plot.png", caption="Votes vs. Rating Scatter Plot", use_container_width=True)
            except FileNotFoundError: pass
            
        st.markdown("### Raw Python Script (`movie_analysis.py`)")
        try:
            with open("movie_analysis.py", "r", encoding="utf-8") as f:
                st.code(f.read(), language='python')
                
            with open("movie_analysis.py", "rb") as f:
                st.download_button("⬇️ Download Python Script", data=f, file_name="movie_analysis.py", mime="text/x-python-script")
        except FileNotFoundError:
            st.warning("Upload 'movie_analysis.py' to GitHub to view the code.")

    # =========================================================================
    # TAB 5: HTML SUMMARY
    # =========================================================================
    with tab_html:
        st.subheader("🌐 HTML Project Findings Page")
        st.markdown("""
        To present these findings to non-technical stakeholders, I built a lightweight HTML/CSS landing page. 
        This demonstrates my ability to communicate data insights effectively across web formats.
        """)
        
        try:
            with open("index.html", "r", encoding="utf-8") as f:
                html_data = f.read()
                
                # 1. This renders the actual live webpage inside your app!
                import streamlit.components.v1 as components
                components.html(html_data, height=600, scrolling=True)
                
                # 2. This puts the raw code inside a dropdown menu so it doesn't clutter the screen
                with st.expander("🔍 View Raw HTML Code"):
                    st.code(html_data, language='html')
                
            with open("index.html", "rb") as f:
                st.download_button("⬇️ Download Raw index.html", data=f, file_name="index.html", mime="text/html")
        except FileNotFoundError:
            st.warning("Upload 'index.html' to GitHub to view the project.")

elif page == "ITPM Prioritization Business Case":
    st.title("📋 IT Project Evaluation & Prioritization")
    st.subheader("Manage Your Health, Inc. | Recreation & Wellness Intranet")

    kpi_columns = st.columns(4)
    with kpi_columns[0]:
        st.metric("Development Budget", "$200,000", help="In-house intranet build")
    with kpi_columns[1]:
        st.metric("Target Timeline", "6 Months", help="Mar – Sep 2026")
    with kpi_columns[2]:
        st.metric("Annual Savings", "$600,000 / yr", help="$30 × 20,000 FT staff")
    with kpi_columns[3]:
        st.metric("4-Year Projected ROI", "$2.4M", help="Payback < 6 months")

    case_tabs = st.tabs([
        "1. Business Case & Selection",
        "2. Scope & Schedule",
        "3. Execution & Risk",
        "4. Procurement & Change",
        "5. Full Artifact Library",
    ])

    with case_tabs[0]:
        st.markdown(
            r"Manage Your Health, Inc. (MYH) was paying **20% more than the industry "
            r"average** for employee healthcare premiums, driven in part by poor "
            r"employee health. Its strategic objective was to build an application "
            r"inside the existing intranet that could increase wellness participation "
            r"and save at least \$30 per employee each year over four years, across a "
            r"workforce of more than 20,000 full-time staff."
        )
        comparison = pd.DataFrame([
            {
                "Project": "Recreation & Wellness Intranet",
                "Investment / Cost": "$200,000",
                "Annual Savings / Profit": "$600,000",
                "4-Year Value": "$2,400,000",
                "Decision": "Selected",
            },
            {
                "Project": "Health Coverage Model",
                "Investment / Cost": "$100,000",
                "Annual Savings / Profit": "$400,000",
                "4-Year Value": "$1,600,000",
                "Decision": "Secondary",
            },
            {
                "Project": "Web-Enhanced Comms",
                "Investment / Cost": "$3,000,000",
                "Annual Savings / Profit": "$1,400,000",
                "4-Year Value": "$4,200,000",
                "Decision": "Deferred",
            },
            {
                "Project": "Cross-Selling",
                "Investment / Cost": "$800,000/yr maintenance",
                "Annual Savings / Profit": "$200,000 profit",
                "4-Year Value": "$800,000",
                "Decision": "Reassess",
            },
        ])
        st.dataframe(comparison, width="stretch", hide_index=True)
        selection_chart = ITPM_DIR / "WeightedScoringModel.png"
        if selection_chart.exists():
            st.image(
                str(selection_chart),
                caption="Weighted Scoring Model — Project Selection Results",
                use_container_width=True,
            )
        st.subheader("Why This Project Won")
        st.markdown(
            r"The Recreation & Wellness Intranet earned the strongest overall score by "
            r"aligning closely with MYH's strategy (90), paying back quickly on a "
            r"\$200,000 investment that targets \$600,000 in annual savings (ROI: 85), "
            r"and limiting technical risk through reuse of the current intranet, with "
            r"no new hardware or software purchases (Implementation: 90). Its "
            r"company-wide reach also produced the highest employee-impact score (95)."
            "\n\n"
            r"The alternatives each had a material trade-off. Web-Enhanced Comms "
            r"offered the largest gross savings at \$2M per year, but combining "
            r"incompatible systems created severe implementation risk (40) alongside "
            r"a \$3.0M upfront cost. Cross-Selling's \$800,000 annual maintenance "
            r"reduced its \$1M in annual profit to \$200,000. The Health Coverage "
            r"Model was inexpensive at \$100,000 and straightforward to build "
            r"(Implementation: 95), but its benefits reached a smaller group of "
            r"managers and analysts (Impact: 70)."
        )
        st.success(
            r"**Decision: build the intranet in-house.** The \$200,000 development "
            r"budget protects control of the solution while targeting \$600,000 in "
            r"annual savings, with projected payback in under six months."
        )

    with case_tabs[1]:
        st.markdown(
            r"The Scope Statement defines four connected deliverables: (1) an Activity "
            r"Registration Portal; (2) a Health Class Enrollment System for weight "
            r"management, stress reduction, and smoking cessation; (3) an Engagement "
            r"Tracking Database; and (4) an Automated Wellness Incentive Engine. "
            r"Delivery is intentionally limited to software development and integration "
            r"with existing systems—no new hardware or software purchases are in scope."
        )
        st.subheader("Master Project Schedule")
        xml_file = ITPM_DIR / "XML Gantt chart.xml"
        if xml_file.is_file():
            gantt_df = parse_ms_project_xml(str(xml_file))
            if gantt_df.empty:
                st.info("The project schedule contains no tasks to display.")
            else:
                gantt_figure = px.timeline(
                    gantt_df,
                    x_start="Start",
                    x_end="Finish",
                    y="Task",
                    color="Path",
                    color_discrete_map={
                        "Critical Path": "#FF4B4B",
                        "Non-Critical": "#1F77B4",
                    },
                    title="Recreation & Wellness Intranet — Master Schedule",
                )
                gantt_figure.update_yaxes(autorange="reversed")
                st.plotly_chart(gantt_figure, width="stretch")
        else:
            st.warning("Missing file: `XML Gantt chart.xml`")

        st.subheader("Requirements Traceability Highlights")
        rtm_highlights = pd.DataFrame([
            {"ID": "01", "Requirement": "System adoption", "Target": "≥80% of 25,000 staff in 30 days", "Verification": "SQL usage query"},
            {"ID": "02", "Requirement": "Health improvement", "Target": "20% report goal within 6 months", "Verification": "Health outcomes report"},
            {"ID": "03", "Requirement": "Performance", "Target": "<2 seconds at peak load", "Verification": "Peak-load test"},
            {"ID": "04", "Requirement": "Usability", "Target": "<5% of interactions generate Help Desk tickets", "Verification": "Ticket-rate monitoring"},
            {"ID": "05", "Requirement": "Engagement", "Target": "≥2 logins per week", "Verification": "Login analytics"},
        ])
        st.dataframe(rtm_highlights, width="stretch", hide_index=True)
        st.markdown(
            r"The five-phase WBS moves from Project Management through Requirements & "
            r"Design, Development, Testing & Integration, and Training & Implementation. "
            r"Development proceeds in parallel on the Sports Registration Portal and "
            r"Health Class Enrollment System before converging on database integration "
            r"and a small-scale beta test. Under the RACI, Programmer/Analysts Neal and "
            r"Bonnie lead unit and integration testing; Network Specialist Patrick owns "
            r"backend server-load testing; Business Analyst Nancy coordinates UAT with "
            r"User Representatives; external consultants conduct heavy-load and stress "
            r"testing; and Project Manager Tony remains accountable for milestones."
        )
        st.subheader("Testing Phase Resource Allocation (Weeks 1–6)")
        st.caption("Resource allocation peaks at 9 testers/user-group staff in Weeks 5–6.")
        resource_chart = ITPM_DIR / "ResourceHistogram.png"
        if resource_chart.exists():
            st.image(str(resource_chart), use_container_width=True)

    with case_tabs[2]:
        st.markdown(
            r"The April 6–10 progress report showed development holding to schedule, "
            r"including completion of unit testing for the personal health tracking "
            r"model. Close coordination among developers kept code dependencies moving, "
            r"and the team launched a centralized SharePoint repository to replace "
            r"version-prone email attachments. At the same time, primary HR liaison "
            r"Yusaff's departure stalled the incentive module's HR policy rules, making "
            r"immediate escalation to the Head of HR necessary."
        )
        st.subheader("Execution Governance")
        governance_columns = st.columns(3)
        with governance_columns[0]:
            st.info("**Version control**\n\nSharePoint provides centralized document version control.")
        with governance_columns[1]:
            st.info("**User acceptance testing**\n\nUAT sessions use a round-robin format.")
        with governance_columns[2]:
            st.info("**Escalation**\n\nIssues have a 48-hour escalation SLA.")

        st.markdown(
            r"Both downside and upside risks were budgeted because the team was small "
            r"and specialized—with Patrick as its sole network specialist—and had "
            r"already experienced turnover. R02, Loss of Key Personnel, was rated "
            r"Probability 6 / Impact 8 and funded at \$1,440 for mandatory weekly "
            r"cross-training and daily repository documentation. R04, Viral System "
            r"Adoption, was treated as a high-impact opportunity (Probability 5 / "
            r"Impact 8) and funded at \$1,900 to be exploited through corporate "
            r"marketing, automated Early Bird digital incentives, and physical prizes "
            r"for the first 1,000 sign-ups."
        )
        st.subheader("Risk Response Spotlight")
        risk_columns = st.columns(2)
        with risk_columns[0]:
            st.markdown("#### Negative Risk R02 — Loss of Key Personnel")
            st.metric("Probability × Impact", "6 × 8")
            st.markdown(
                r"**Response:** Mitigate  \n"
                r"**Actions:** 1 hr/week cross-training and daily documentation  \n"
                r"**Response cost:** \$1,440"
            )
        with risk_columns[1]:
            st.markdown("#### Positive Risk R04 — Viral System Adoption")
            st.metric("Probability × Impact", "5 × 8")
            st.markdown(
                r"**Response:** Exploit  \n"
                r"**Actions:** Marketing, Early Bird incentives, and 1,000 prizes  \n"
                r"**Response cost:** \$1,900"
            )
        st.subheader("Program Demand Analysis (Pareto Chart)")
        st.caption(
            "Employee survey demand is concentrated: Weight Reduction, Walking, and "
            "Stop Smoking account for over 70% of total interest. This concentration "
            "guides development and marketing to focus on these programs first."
        )
        pareto_chart = ITPM_DIR / "ParetoChart.png"
        if pareto_chart.exists():
            st.image(str(pareto_chart), use_container_width=True)

    with case_tabs[3]:
        st.subheader("Hybrid Make-vs.-Buy Strategy")
        st.markdown(
            r"MYH chose a hybrid make-vs.-buy model to keep technical training and "
            r"portal development within Internal IT, where support could remain aligned "
            r"with existing systems, while outsourcing the employee incentive campaign "
            r"to Supplier A. Proposal 2 led the vendor evaluation, and its Fixed-Price "
            r"Incentive Fee (FPIF) clauses tie payouts to verified adoption, monthly "
            r"active usage, and healthcare-renewal savings."
        )
        incentive_columns = st.columns(3)
        with incentive_columns[0]:
            st.metric(
                "Mass Adoption Bonus",
                "$25,000",
                help="Earned when adoption exceeds 75% within 90 days.",
            )
        with incentive_columns[1]:
            st.metric(
                "MAU Dividend",
                "$2,000/mo",
                help="Earned when monthly active users exceed 50%.",
            )
        with incentive_columns[2]:
            st.metric(
                "Shared Savings Bonus",
                "2%",
                help="Performance incentive based on shared savings.",
            )
        vendor_chart = ITPM_DIR / "VendorProposals.png"
        if vendor_chart.exists():
            st.image(
                str(vendor_chart),
                caption="Vendor Proposal Evaluation — Proposal 2 Selected",
                use_container_width=True,
            )

        st.markdown(
            r"Communication was tailored to each stakeholder's influence and interest. "
            r"Executive Sponsor Hilary received concise weekly summaries, while HR "
            r"VP and Co-Sponsor Gayle partnered with the team in bi-weekly one-on-ones "
            r"to validate Supplier A's business rules. The team enforced delivery SLAs "
            r"with vendor lead Marcus and channeled vocal user representative Victor's "
            r"feedback constructively through time-boxed Round-Robin sessions."
        )
        st.subheader("Stakeholder Engagement Matrix")
        stakeholder_matrix = pd.DataFrame([
            {"Stakeholder": "Hilary", "Role": "Sponsor", "Engagement": "Executive decisions and sponsorship"},
            {"Stakeholder": "Gayle", "Role": "HR VP", "Engagement": "HR alignment and employee adoption"},
            {"Stakeholder": "Marcus", "Role": "Supplier A", "Engagement": "Vendor deliverables and contract performance"},
            {"Stakeholder": "Victor", "Role": "Vocal User Rep", "Engagement": "User feedback and acceptance testing"},
        ])
        st.dataframe(stakeholder_matrix, width="stretch", hide_index=True)
        st.warning(
            r"**Change Request #001 — Mobile App & Wearable API:** This request adds "
            r"\$30,000, one mobile developer, and a third-party API security review. "
            r"Rather than risk the six-month baseline and \$200,000 budget, the Change "
            r"Control Board recommended launching the desktop intranet on schedule and "
            r"staging mobile and wearable synchronization for **Version 1.1**."
        )

    with case_tabs[4]:
        artifact_files = [
            "Neal_Kauffman_IT_Project_Eval_and_Prioritization_Business_Case.pdf",
            "Weighted Scoring Model.xlsx",
            "Weighted Scoring Model Analysis.pdf",
            "Business Case.pdf",
            "Scope Statement.pdf",
            "Requirements Traceability Matrix.pdf",
            "Work Breakdown Structure (WBS).pdf",
            "Project Charter.pdf",
            "Network-Precedence Diagram (PDM).pdf",
            "XML Gantt chart.xml",
            "Pareto Chart.xlsx",
            "RACI chart.pdf",
            "Project Resource Histogram.xlsx",
            "Communication Management Plan Version 1.0.pdf",
            "Weekly Progress Report.pdf",
            "Risk Register.xlsx",
            "Probability-Impact Matrix.pdf",
            "Rationale And Response.pdf",
            "Memo.pdf",
            "Weighted Scoring Model- Vendor Proposals.xlsx",
            "Contract Clauses-Vendor Incentive Program.pdf",
            "Stakeholder Register.pdf",
            "Stakeholder Management Strategy.pdf",
            "Issue Log.xlsx",
            "Change Request.pdf",
        ]
        selected_artifact = st.selectbox(
            "🔽 Choose a project artifact",
            artifact_files,
            key="itpm_artifact_selector",
        )
        display_artifact(selected_artifact, key=f"itpm_artifact_{artifact_files.index(selected_artifact)}")

elif page == "Systems Analysis & Architecture":
    st.title("🏗️ Systems Analysis & Cloud Architecture")
    st.subheader("Mackinac Gnomes Order Management System (OMS)")
    st.caption("Authored by Neal Kauffman | Comprehensive Systems Analysis & SDLC Deliverable")

    st.markdown("""
    > **Executive Summary:** A complete, phased systems analysis transitioning Mackinac Gnomes from a single, error-prone spreadsheet to a secure, cloud-native transactional web portal. This case study covers stakeholder elicitation, process modeling (DFDs & UML), third-normal-form (3NF) relational design, and a multi-tier AWS VPC architecture.
    """)

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric(label="System Baseline", value="2.6 / 5.0", delta="Legacy User Rating", delta_color="inverse")
    with col2:
        st.metric(label="Usage Velocity", value="75%", delta="Accesses ≥ 6x Daily")
    with col3:
        st.metric(label="Automation Priority", value="50 / 50 Split", help="50% automated shipping labels vs 50% automated sales calculation")
    with col4:
        st.metric(label="Security Posture", value="3-Tier VPC", delta="Subnet Defense in Depth")

    st.markdown("---")

    tab_slides, tab_sa1, tab_sa2, tab_sa3, tab_sa4, tab_sa5, tab_sa6 = st.tabs([
        "📑 Slide Presentation",
        "📊 Requirements & Surveys",
        "🔄 Data Flow Diagrams (DFDs)",
        "📐 UML & Logic Models",
        "🗄️ Relational Schema (3NF)",
        "☁️ Cloud Architecture & Memo",
        "📅 WBS & Implementation Plan"
    ])

    # ----------------- TAB: SLIDE PRESENTATION VIEWER -----------------
    with tab_slides:
        st.header("📑 Executive Systems Analysis Deck")
        st.markdown("Scroll through the complete slide presentation below, or download the original file directly.")

        pdf_filename = "Mackinac Gnomes Order Management System pdf.pdf"
        github_raw_url = "https://raw.githubusercontent.com/ntkauffman1/professional-portfolio/main/Mackinac%20Gnomes%20Order%20Management%20System%20pdf.pdf"
        github_blob_url = "https://github.com/ntkauffman1/professional-portfolio/blob/main/Mackinac%20Gnomes%20Order%20Management%20System%20pdf.pdf"

        # Action Buttons
        c_dl1, c_dl2 = st.columns([1, 2])
        with c_dl1:
            if os.path.exists(pdf_filename):
                with open(pdf_filename, "rb") as f:
                    st.download_button(
                        label="⬇️ Download Presentation (.pdf)",
                        data=f.read(),
                        file_name="Mackinac_Gnomes_Systems_Analysis.pdf",
                        mime="application/pdf"
                    )
            else:
                st.download_button(
                    label="⬇️ Download Presentation (.pdf)",
                    data=b"",
                    disabled=True,
                    help="File not found locally in root directory."
                )

        with c_dl2:
            st.link_button("📂 View Source on GitHub ↗️", github_blob_url)

        st.markdown("---")

        # Primary Embed: Google Docs PDF Engine (Fully compliant with Chrome & Comet sandboxes)
        viewer_url = f"https://docs.google.com/gview?url={github_raw_url}&embedded=true"

        st.components.v1.iframe(
            src=viewer_url,
            width=1100,
            height=750,
            scrolling=True
        )

    with tab_sa1:
        st.header("1. Stakeholder Requirements Gathering & Feedback Analysis")
        st.markdown("""
        Requirements were gathered from key organizational roles (**Sales**, **Accounting**, and **Creation/Production**) to identify root-cause inefficiencies in the existing order tracking spreadsheet.
        """)

        col_q1, col_q2 = st.columns(2)
        with col_q1:
            st.subheader("Spreadsheet Daily Usage Frequency")
            df_usage = pd.DataFrame({
                "Access Frequency": ["1–5 times / day", "6–15 times / day", "15+ times / day (Heavy users)"],
                "Respondents": ["25%", "25%", "50%"]
            })
            st.dataframe(df_usage, hide_index=True, use_container_width=True)
            st.warning("⚠️ **Core Bottleneck:** 75% of users accessed the spreadsheet 6+ times a day, leading to concurrency collisions and overwrites.")

        with col_q2:
            st.subheader("Primary Automation Driver")
            df_auto = pd.DataFrame({
                "Automated Capability Requested": [
                    "Auto-generating shipping labels/tickets",
                    "Auto-calculating weekly sales",
                    "Alerting production when sale finalized",
                    "Sending confirmation emails to customers"
                ],
                "Preference": ["50%", "50%", "0%", "0%"]
            })
            st.dataframe(df_auto, hide_index=True, use_container_width=True)
            st.info("💡 **Finding:** User demand was evenly divided between logistics (shipping ticket creation) and finance (automated weekly reporting).")

        with st.expander("🔍 View Peer Review & Iterative Survey Enhancements"):
            st.markdown("""
            #### Peer Review Cycle & Survey Refinements
            * **Xavier Infante:** Validated the necessity of **Refund and Replacement Status fields** to trace damaged and missing product deliveries.
            * **Ethan Gardner:** Recommended converting fixed single-issue dropdowns into open-ended inputs to prevent constraining feedback. Resulted in stakeholder requests for **Commission Tracking** and **Refund Macros**.
            * **Izzy Bledsoe:** Validated deep feature ranking; recommended optional flag criteria for non-applicable workflows.
            * **Daniel Parker:** Addressed layout consistency and field indentation alignment.
            """)

    with tab_sa2:
        st.header("2. Process Decomposition & Data Flow Diagrams (DFD)")

        col_dfd_l, col_dfd_r = st.columns(2)
        # ----------------- LEFT COLUMN: CONTEXT LEVEL 0 -----------------
        with col_dfd_l:
            st.subheader("Context Diagram (Level 0 - Legacy)")
            st.caption("Legacy State: A central spreadsheet acts as a manual bottleneck across all functions.")

            context_dot = """
            digraph ContextDiagram {
                graph [rankdir=LR, bgcolor="transparent", pad="0.2", nodesep="0.4", ranksep="0.5"];
                node [fontname="Helvetica", fontsize=11, fontcolor="#f0f2f6", style="filled", penwidth=1.5];
                edge [fontname="Helvetica", fontsize=9, fontcolor="#a0aab2", color="#808495", arrowsize=0.75];

                // External Entities (Square Blocks)
                Customer [label="Customer", shape=box, fillcolor="#262730", color="#4e5361", width=1.3, height=0.6];
                Bank [label="Bank", shape=box, fillcolor="#262730", color="#4e5361", width=1.3, height=0.6];
                Shipping [label="Shipping", shape=box, fillcolor="#262730", color="#4e5361", width=1.3, height=0.6];
                Accounting [label="Accounting", shape=box, fillcolor="#262730", color="#4e5361", width=1.3, height=0.6];

                // Central Process / Legacy Store (Rounded Red Accent)
                Spreadsheet [label="0\\nOrder Spreadsheet\\n(Legacy System)", shape=circle, fillcolor="#3a1c22", color="#ff4b4b", width=1.6, height=1.6, penwidth=2];

                // Data Flows
                Customer -> Spreadsheet [label=" Order &\\nPayment"];
                Spreadsheet -> Customer [label=" Receipt"];
                Spreadsheet -> Shipping [label=" Shipping\\nTicket"];
                Spreadsheet -> Bank [label=" Card\\nDeposits"];
                Spreadsheet -> Accounting [label=" Sales\\nReport"];
            }
            """
            st.graphviz_chart(context_dot, use_container_width=True)

        # ----------------- RIGHT COLUMN: DIAGRAM 0 -----------------
        with col_dfd_r:
            st.subheader("Diagram 0 (Proposed Modular System)")
            st.caption("Target State: Isolated functional modules reading/writing to a centralized data store.")

            diagram0_dot = """
            digraph Diagram0 {
                graph [rankdir=TB, bgcolor="transparent", pad="0.2", nodesep="0.3", ranksep="0.45"];
                node [fontname="Helvetica", fontsize=11, fontcolor="#f0f2f6", style="filled", penwidth=1.5];
                edge [fontname="Helvetica", fontsize=9, fontcolor="#a0aab2", color="#808495", arrowsize=0.75];

                // External Entities (Top/Bottom Row)
                Customer [label="Customer", shape=box, fillcolor="#262730", color="#4e5361", width=1.2, height=0.5];
                Bank [label="Bank", shape=box, fillcolor="#262730", color="#4e5361", width=1.2, height=0.5];
                Shipping [label="Shipping", shape=box, fillcolor="#262730", color="#4e5361", width=1.2, height=0.5];
                Accounting [label="Accounting", shape=box, fillcolor="#262730", color="#4e5361", width=1.2, height=0.5];

                // Core Processes (Rounded Pills)
                P1 [label="1.0\\nLog Sale", shape=ellipse, fillcolor="#1e2c38", color="#00a8ff", width=1.3, height=0.7];
                P2 [label="2.0\\nShip Product", shape=ellipse, fillcolor="#1e2c38", color="#00a8ff", width=1.3, height=0.7];
                P3 [label="3.0\\nProduce Report", shape=ellipse, fillcolor="#1e2c38", color="#00a8ff", width=1.3, height=0.7];
                P4 [label="4.0\\nCheck Status", shape=ellipse, fillcolor="#1e2c38", color="#00a8ff", width=1.3, height=0.7];

                // Centralized Data Store (Cylinder / Database)
                D1 [label="D1: Orders Store\\n(PostgreSQL 3NF)", shape=cylinder, fillcolor="#1e3427", color="#2ecc71", width=2.0, height=0.9, penwidth=2];

                // Data Flow Arrows
                Customer -> P1 [label=" Order & Pay"];
                P1 -> Customer [label=" Receipt"];
                P1 -> Bank [label=" Auth"];
                P1 -> D1 [label=" Sales Record"];

                D1 -> P2 [label=" Paid Orders"];
                P2 -> Shipping [label=" Shipping Req"];
                Shipping -> P2 [label=" Tracking"];
                P2 -> D1 [label=" Status -> Shipped"];

                D1 -> P3 [label=" Sales Records"];
                P3 -> Accounting [label=" Weekly Report"];

                Customer -> P4 [label=" Order ID"];
                D1 -> P4 [label=" Status Query"];
                P4 -> Customer [label=" Status Update"];
            }
            """
            st.graphviz_chart(diagram0_dot, use_container_width=True)

        st.markdown("---")
        st.markdown("#### Level 1 DFD Explosion Workflows")

        exp_col1, exp_col2 = st.columns(2)
        with exp_col1:
            st.markdown("""
            <div style="background-color: var(--secondary-background-color, #1e2530); padding: 18px; border-radius: 10px; border-left: 4px solid #00a8ff; margin-bottom: 12px;">
                <h4 style="margin: 0 0 8px 0; color: #00a8ff;">Process 1.0: Log Sale (Explosion)</h4>
                <ol style="margin: 0; padding-left: 20px; font-size: 0.92rem; line-height: 1.5;">
                    <li><strong>1.1 Capture Sales Data:</strong> Receive item, customer, and payment payload.</li>
                    <li><strong>1.2 Validate Payment:</strong> Transmit authorization request to Bank API; evaluate response.</li>
                    <li><strong>1.3 Update Orders Database:</strong> Commit validated <code>SALES RECORD</code> into transactional storage.</li>
                    <li><strong>1.4 Generate Customer Receipt:</strong> Emit payment token confirmation and push receipt to customer.</li>
                </ol>
            </div>
            """, unsafe_allow_html=True)

        with exp_col2:
            st.markdown("""
            <div style="background-color: var(--secondary-background-color, #1e2530); padding: 18px; border-radius: 10px; border-left: 4px solid #2ecc71; margin-bottom: 12px;">
                <h4 style="margin: 0 0 8px 0; color: #2ecc71;">Process 2.0: Ship Product (Explosion)</h4>
                <ol style="margin: 0; padding-left: 20px; font-size: 0.92rem; line-height: 1.5;">
                    <li><strong>2.1 Verify Order Readiness:</strong> Poll <code>Orders Store</code> for validated, paid transactions.</li>
                    <li><strong>2.2 Generate Shipping Label:</strong> Query carrier API (USPS/UPS); retrieve and link tracking token.</li>
                    <li><strong>2.3 Update Shipping Status:</strong> Mutate order record to <code>Shipped</code> and dispatch tracking confirmation.</li>
                </ol>
            </div>
            """, unsafe_allow_html=True)

    with tab_sa3:
        st.header("3. UML Behavioral Diagrams & System Logic")

        # ----------------- PART A: FORMAL DECISION TABLE -----------------
        st.subheader("Formal Decision Table: Fulfillment Dispatch Criteria")
        st.caption("Deterministic evaluation logic governing order fulfillment and exception routing.")

        decision_data = {
            "Rule Identifier": [
                "Rule 1 (Happy Path)",
                "Rule 2 (Label Failure)",
                "Rule 3 (Payment Failure)"
            ],
            "Condition: Sale Logged?": ["✅ Yes", "✅ Yes", "✅ Yes"],
            "Condition: Payment Approved?": ["✅ Yes", "✅ Yes", "❌ No"],
            "Condition: Shipping Label Created?": ["✅ Yes", "❌ No", "— (Bypassed)"],
            "Action: Ship Product": ["🟢 EXECUTE DISPATCH", "—", "—"],
            "Action: Exception Handling": [
                "—",
                "🟡 HOLD: Label Generation Retry",
                "🔴 HOLD: Payment Denied / Cancel"
            ]
        }
        df_decision = pd.DataFrame(decision_data)

        st.dataframe(
            df_decision,
            use_container_width=True,
            hide_index=True
        )

        st.markdown("---")

        # ----------------- PART B: UML SEQUENCE ARCHITECTURE -----------------
        st.subheader("UML Sequence Architecture: Order Authorization Flow")
        st.caption("Chronological message-passing sequence across presentation, logic, gateway, and persistence tiers.")

        sequence_dot = """
        digraph SequenceDiagram {
            // Added splines=polyline to ensure arrows stay perfectly straight
            graph [rankdir=TB, bgcolor="transparent", pad="0.2", nodesep="1.2", ranksep="0.5", splines=polyline];
            node [fontname="Helvetica", fontsize=11, fontcolor="#f0f2f6", style="filled", penwidth=1.5];
            edge [fontname="Helvetica", fontsize=9, fontcolor="#00a8ff", color="#808495", arrowsize=0.75];

            // 1. LIFELINE HEADERS (Top Row)
            node [shape=box, width=2.2, height=0.6];
            S0 [label="Actor:\\nSalesperson", fillcolor="#262730", color="#4e5361"];
            O0 [label="Boundary / Controller:\\nOrder System", fillcolor="#1e2c38", color="#00a8ff"];
            G0 [label="External Service:\\nCredit Card Gateway", fillcolor="#3a1c22", color="#ff4b4b"];
            D0 [label="Persistence Tier:\\nPostgreSQL 3NF DB", shape=cylinder, fillcolor="#1e3427", color="#2ecc71"];

            // 2. ENFORCE LEFT-TO-RIGHT COLUMN ORDER
            { rank=same; S0; O0; G0; D0; }
            edge [style=invis, weight=1000];
            S0 -> O0 -> G0 -> D0;

            // 3. INVISIBLE GRID POINTS FOR LIFELINES
            node [shape=point, width=0, height=0, style=invis];

            // 4. VERTICAL LIFELINES (weight=1000 forces them perfectly straight down)
            edge [style=dashed, arrowhead=none, weight=1000, penwidth=1.5];
            S0 -> S1 -> S2 -> S3 -> S4 -> S5 -> S6 -> S7 [color="#4e5361"];
            O0 -> O1 -> O2 -> O3 -> O4 -> O5 -> O6 -> O7 [color="#00a8ff"];
            G0 -> G1 -> G2 -> G3 -> G4 -> G5 -> G6 -> G7 [color="#ff4b4b"];
            D0 -> D1 -> D2 -> D3 -> D4 -> D5 -> D6 -> D7 [color="#2ecc71"];

            // 5. ENFORCE HORIZONTAL ROWS (Time Steps)
            { rank=same; S1; O1; G1; D1; }
            { rank=same; S2; O2; G2; D2; }
            { rank=same; S3; O3; G3; D3; }
            { rank=same; S4; O4; G4; D4; }
            { rank=same; S5; O5; G5; D5; }
            { rank=same; S6; O6; G6; D6; }
            { rank=same; S7; O7; G7; D7; }

            // 6. MESSAGES (constraint=false prevents them from distorting the grid)
            edge [style=solid, arrowhead=normal, weight=0, constraint=false, penwidth=1.5];

            S1 -> O1 [label=" 1: submitSale(orderPayload)", color="#00a8ff", fontcolor="#00a8ff"];

            O2 -> G2 [label=" 2: validatePayment(cardToken, total)", color="#ff4b4b", fontcolor="#ff4b4b"];

            G3 -> O3 [label=" 3: return [Approved / Denied]", style=dashed, color="#a0aab2", fontcolor="#a0aab2"];

            // Added newline padding to push text below the crossing lines
            O4 -> D4 [label="\\n 4: finalizeOrder(salesRecord, status='PAID')", color="#2ecc71", fontcolor="#2ecc71"];

            D5 -> O5 [label="\\n 5: commitConfirmation(order_id)", style=dashed, color="#a0aab2", fontcolor="#a0aab2"];

            O6 -> S6 [label=" 6: returnReceipt(invoiceToken)", style=dashed, color="#00a8ff", fontcolor="#00a8ff"];
        }
        """
        st.graphviz_chart(sequence_dot, use_container_width=True)

        st.markdown("""
        <div style="background-color: var(--secondary-background-color, #1e2530); padding: 16px; border-radius: 8px; border-left: 4px solid #00a8ff; margin-top: 15px;">
            <strong style="color: #00a8ff;">Key Architectural Characteristics:</strong>
            <ul style="margin: 6px 0 0 0; padding-left: 20px; font-size: 0.9rem; line-height: 1.5;">
                <li><strong>Stateless Controller:</strong> The <code>Order System</code> orchestrates payment verification prior to attempting transactional persistence, avoiding dangling or unconfirmed ledger records.</li>
                <li><strong>Tokenized Gateway Boundary:</strong> Direct raw card details never touch the database; authentication is managed asynchronously via the external payment provider.</li>
                <li><strong>ACID Transaction Commit:</strong> Step 4 commits order line items, inventory reserve locks, and transaction tokens inside a single atomic database transaction.</li>
            </ul>
        </div>
        """, unsafe_allow_html=True)

    with tab_sa4:
        st.header("4. Database Normalization & 3NF Implementation")
        st.markdown("""
        Decomposed legacy multi-column records into **Third Normal Form (3NF)** in PostgreSQL, decoupling customers, sales reps, line items, and shipping tracking.
        """)

        st.markdown("#### Relational Entities & Structural Keys")
        st.markdown("""
        * **`orders`:** Primary transactional entity (`id` PK, `sale_date`, `location_enum`, `salesperson_id` FK, `status_enum`, `amount_paid`, `notes`).
        * **`line_item` & `items`:** Resolves order-to-product cardinality (`line_item` PK/FK bridge tracking `orders_id`, `item_id`, `quantity`).
        * **`shipping` & `shipping_method`:** Decoupled carrier metadata (`tracking_id`, `shipping_cost`, `shipping_method` PK).
        * **`credit_card_log`:** Auditable, tokenized merchant authorization logs (`cc_validation`, `orders_id` FK).
        * **`employee`:** Internal personnel mapping (`id` PK, `name`, `employee_type`).
        """)

        st.markdown("#### Normalized Analytical View Query")
        st.code("""
SELECT 
    'Neal Kauffman' AS Generated_By,
    o.id AS order_id, 
    o.sale_date, 
    o.location,
    e.name AS salesperson, 
    i.name AS item_name, 
    o.status, 
    o.amount_paid,
    ccl.cc_validation, 
    s.shipping_method, 
    s.shipping_cost, 
    o.notes
FROM orders o
LEFT JOIN line_item li ON li.orders_id = o.id
LEFT JOIN items i ON i.id = li.item_id
LEFT JOIN credit_card_log ccl ON ccl.orders_id = o.id
LEFT JOIN shipping s ON s.orders_id = o.id
LEFT JOIN employee e ON e.id = o.salesperson_id;
        """, language="sql")

    with tab_sa5:
        st.header("5. Target AWS Cloud Architecture & Engineering Memo")

        st.markdown("""
        ### Technical Implementation Memo
        * **To:** Mackinac Gnomes Steering Committee
        * **From:** Neal Kauffman, Systems Analyst
        * **Date:** April 30, 2026
        * **Subject:** Production System Architecture & Deployment Blueprint
        """)

        arch_c1, arch_c2 = st.columns(2)
        with arch_c1:
            st.markdown("""
            #### Network Segmentation (Defense in Depth)
            * **Public Web Subnet:** Ingress through an AWS Application Load Balancer (ALB) enforcing SSL/TLS termination. Web servers serve UI/mockup assets.
            * **Private Application Subnet:** API layer housing application logic, processing JSON transactions, and executing third-party API calls.
            * **Private Data Subnet:** Fully isolated PostgreSQL RDS tier with zero direct public internet ingress, accepting incoming traffic strictly on port 5432 from the Application Subnet.
            """)

        with arch_c2:
            st.markdown("""
            #### Elastic Scalability & Redundancy
            * **Application Load Balancer:** Automatically distributes traffic bursts during high-volume seasonal demand.
            * **Decoupled 3rd-Party Integration:** Offloads payment tokenization and dynamic shipping rate calculations to external webhooks, minimizing system state overhead.
            """)

    with tab_sa6:
        st.header("6. Work Breakdown Structure (WBS) & Timeline")
        
        wbs_data = [
            {"ID": 1, "Task Name": "Create Project Shell Documentation", "Start": "2/16/2026", "Finish": "2/16/2026", "Duration": "1 day", "Predecessors": "—"},
            {"ID": 2, "Task Name": "Survey Users & Requirements Gathering", "Start": "2/17/2026", "Finish": "2/23/2026", "Duration": "5 days", "Predecessors": "1FS"},
            {"ID": 3, "Task Name": "Create Preliminary Architecture Plan", "Start": "2/17/2026", "Finish": "2/18/2026", "Duration": "2 days", "Predecessors": "1FS"},
            {"ID": 4, "Task Name": "Produce Data Flow Diagrams (Context, DFD 0, L1)", "Start": "2/24/2026", "Finish": "2/27/2026", "Duration": "4 days", "Predecessors": "2FS, 3FS"},
            {"ID": 5, "Task Name": "Produce UML Diagrams (Use Case, Activity, Sequence)", "Start": "2/19/2026", "Finish": "2/24/2026", "Duration": "4 days", "Predecessors": "3FS"},
            {"ID": 6, "Task Name": "Stakeholder Feedback & Diagram Revision", "Start": "3/2/2026", "Finish": "3/9/2026", "Duration": "6 days", "Predecessors": "4FS, 5FS"},
            {"ID": 7, "Task Name": "Create UI Wireframes & Mockups", "Start": "3/5/2026", "Finish": "3/12/2026", "Duration": "6 days", "Predecessors": "6FS"},
            {"ID": 8, "Task Name": "Produce 3NF ERD & SQL Data DDL", "Start": "3/5/2026", "Finish": "3/11/2026", "Duration": "5 days", "Predecessors": "6FS"},
            {"ID": 9, "Task Name": "Produce Cloud System Architecture Specification", "Start": "3/12/2026", "Finish": "3/17/2026", "Duration": "4 days", "Predecessors": "6FS, 8FS"},
            {"ID": 10, "Task Name": "Executive Presentation & Recording", "Start": "3/5/2026", "Finish": "3/25/2026", "Duration": "15 days", "Predecessors": "6FS"},
            {"ID": 11, "Task Name": "Warranty & Hypercare Support", "Start": "3/26/2026", "Finish": "4/6/2026", "Duration": "8 days", "Predecessors": "10FS"}
        ]
        
        st.dataframe(pd.DataFrame(wbs_data), hide_index=True, use_container_width=True)

elif page == "More Coming Soon!":
    st.title("🎬 Case Studies")
    st.divider()
    
    # Visual placeholder for under construction
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.write("") # Spacing
        st.write("")
        st.markdown("<h2 style='text-align: center;'>🚧 Under Construction</h2>", unsafe_allow_html=True)
        st.write("")
        st.info("I am currently cleaning and documenting new datasets for my next case study. Check back soon for deep dives into sales forecasting and healthcare analytics!")
        
        # Adding a loading spinner look-alike for effect
        st.write("---")
        st.caption("Status: Data Cleaning in Progress...")
        st.progress(65)

elif page == "Reference Guide":
    st.title("📚 Reference Guide")
    st.markdown("""
    As part of my continuous learning and workflow optimization, I built and maintain a standalone 
    **Data Analyst Reference Guide**. It serves as a live documentation tool for Python syntax, 
    SQL queries, and data visualization techniques.
    """)
    
    st.info("Click below to open the live reference app in a new, full-screen tab.")
    
    # A professional button to open the app in a new tab
    st.link_button("Launch Full Reference Guide App ↗️", "https://analyst-reference-guide-ntkauffman1.streamlit.app/", type="primary", use_container_width=True)
