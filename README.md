# 📊 Neal Kauffman | Professional Portfolio

[![Streamlit App](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://your-portfolio-url.streamlit.app/)
[![Python](https://img.shields.io/badge/Python-3.9%2B-blue?logo=python&logoColor=white)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?logo=streamlit&logoColor=white)](https://streamlit.io/)
[![CI/CD Pipeline](https://img.shields.io/badge/CI%2FCD-GitHub%20Actions%20%2B%20Selenium-2088FF?logo=github-actions&logoColor=white)](https://github.com/ntkauffman1/professional-portfolio/actions)

An interactive, multi-page **Streamlit** web application showcasing my work across data analytics, systems analysis, IT project management, Python development, and automated CI/CD monitoring.

> 🔗 **Live Portfolio:** [Launch Interactive App](https://your-portfolio-url.streamlit.app/) *(Update this link with your deployed Streamlit Community Cloud URL)*

## 🚀 Overview

Built with Python and Streamlit, this portfolio serves as a centralized hub for technical case studies, interactive applications, and live system telemetry. Rather than static screenshots, it integrates embedded SQLite querying, Graphviz architectural diagrams, interactive business case matrices, and playable web-compiled Python games.

## ✨ Key Features & Sections

### 🏠 Main

* **Home:** Executive summary, roadmap of upcoming IT/systems projects, and a custom CSS card directory.

* **About Me:** Professional background, education, certifications, and technical toolbox.

### 📂 Case Studies

* **🎬 IMDB Insights (Data Warehouse & Analytics):**

  * **SQL Cleaning & Queries:** Auto-builds a local SQLite database (`imdb.db`) from `IMBD_Final_CSV.csv` at runtime to execute live queries and charts, plus downloadable `.sql` scripts and cleaned CSVs.

  * **Excel Data Prep:** Documentation of auditing, VLOOKUP, and VBA macro workflows with downloadable raw/cleaned files.

  * **Power BI Dashboard:** Visual preview and downloadable `.pbix` / `.pdf` executive reports.

  * **Python Correlation Analysis:** Statistical visualizations (heatmap & scatter plot) and source code (`movie_analysis.py`).

  * **HTML Findings Page:** Live-rendered HTML/CSS stakeholder summary (`index.html`).

* **📋 ITPM Prioritization Business Case:**

  * Executive evaluation for *Manage Your Health, INC* featuring KPI metrics, a comparative strategic evaluation matrix, 4-year financial projections, and a phased implementation memo.

* **🏗️ Systems Analysis & Architecture (Mackinac Gnomes OMS):**

  * End-to-end SDLC deliverable featuring an embedded PDF slide deck, stakeholder survey analysis, Graphviz **Data Flow Diagrams (Context & Level 0)**, **UML Sequence Diagrams** & Decision Tables, **3NF PostgreSQL Schema**, **3-Tier AWS VPC Architecture**, and a full **Work Breakdown Structure (WBS)**.

### 🎮 Games & Interactive Apps

* **🏆 Trivia Scoreboard:** A stateful, 3-step interactive scoreboard supporting up to 6 teams, custom team colors, leader tracking, point modifiers, and instant resets.

* **👾 Alien Invasion Game:** A 2D space arcade shooter built with Python & Pygame, compiled to WebAssembly and embedded directly in the app.

### 📚 Resources & Site Architecture

* **Reference Guide:** Direct link to a standalone Data Analyst Reference Guide Streamlit app.

* **⚙️ System Health (CI/CD):** Live uptime badge in the sidebar and a server load-time dashboard powered by `app_performance_log.csv`, updated automatically via a **GitHub Actions + Selenium** pipeline.

* **🛠️ Tech Stack:** Architectural rationale for the tools powering the site.

## 🛠️ Tech Stack

| Layer | Technologies | 
| ----- | ----- | 
| **Frontend & Hosting** | Streamlit, Custom HTML/CSS, Streamlit Community Cloud | 
| **Data & Analytics** | Python, Pandas, SQLite (`sqlite3`), Power BI, Excel (VBA/Power Query) | 
| **Diagramming** | Graphviz (`st.graphviz_chart`) | 
| **Automation & CI/CD** | GitHub Actions, Selenium (Headless Chrome) | 
| **Game Development** | Pygame (WebAssembly embed via GitHub Pages) | 

## 💻 Local Setup & Installation

1. **Clone the repository:**

   ```bash
   git clone https://github.com/ntkauffman1/professional-portfolio.git
   cd professional-portfolio
   ```

2. **Create and activate a virtual environment (recommended):**

   ```bash
   python -m venv venv
   # Windows
   venv\Scripts\activate
   # macOS / Linux
   source venv/bin/activate
   ```

3. **Install dependencies:**

   ```bash
   pip install -r requirements.txt
   ```

4. **Run the application:**

   ```bash
   streamlit run streamlit_app.py
   ```

   *(Replace `streamlit_app.py` with your main script filename if different.)*

## 📁 Project Assets & File Structure

To ensure all embedded previews, downloads, and live queries work properly, place the following supporting files in the root directory alongside your main Streamlit script:

```text
├── streamlit_app.py                                  # Main Streamlit application
├── requirements.txt                                  # Python dependencies
├── app_performance_log.csv                           # CI/CD performance logs (auto-updated)
├── 495352114_10162816845657138_4891462490022732075_n.jpg # Profile photo
├── IMBD_Final_CSV.csv                                # Source CSV to auto-build imdb.db
├── IMDB_Project_Queries_Revised.sql                  # Downloadable T-SQL script
├── IMDB_Raw_Data.csv                                 # Raw IMDB dataset
├── IMBD_Cleaned_Final.xlsm                           # Macro-enabled Excel workbook
├── dashboard.png                                     # Power BI dashboard preview
├── IMDB_Analytics_Dashboard.pbix                     # Power BI source file
├── IMDB_Analytics_Dashboard.pdf                      # Power BI PDF export
├── heatmap.png                                       # Python correlation heatmap
├── scatter_plot.png                                  # Python scatter plot
├── movie_analysis.py                                 # Python analysis script
├── index.html                                        # HTML findings page
└── Mackinac Gnomes Order Management System pdf.pdf   # Systems Analysis slide deck
```

## 📬 Contact & Links

* **Author:** Neal Kauffman

* **GitHub:** [github.com/ntkauffman1](https://github.com/ntkauffman1)

* **Reference Guide App:** [Launch Live App](https://analyst-reference-guide-ntkauffman1.streamlit.app/)
