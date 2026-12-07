# 📊 Text to Visual

[![Streamlit App](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://texttovisual-gwmjdhmumk5ogxw4mgqjpg.streamlit.app/)

> **Ask questions in plain English. Get instant charts and insights.**  
> An AI-powered data exploration web app that turns any CSV or Excel dataset into interactive Plotly visualizations, Pandas transformations, and concise AI insights using Google Gemini.

**🚀 Live Demo:** [https://texttovisual-gwmjdhmumk5ogxw4mgqjpg.streamlit.app/](https://texttovisual-gwmjdhmumk5ogxw4mgqjpg.streamlit.app/)

---

## ✨ Features

- **Natural Language to Visualization** — Ask questions like *"Top 10 products by revenue"* or *"Correlation between numeric columns"* without writing code
- **CSV & Excel Support** — Upload `.csv`, `.xlsx`, or `.xls` files from any domain (Sales, Finance, HR, Sports, Education, etc.)
- **Powered by Google Gemini** — Uses `gemini-3.1-flash-lite` by default via the `google-genai` SDK, with a sidebar model switcher (`gemini-3.1-flash-lite`, `gemini-3.8-flash`, `gemini-3.5-flash-lite`)
- **8 Interactive Chart Types** — Automatically selects and renders **Bar**, **Line**, **Area**, **Scatter**, **Pie**, **Histogram**, **Box**, or **Heatmap**
- **AI Key Insights** — Generates 2–3 concise bullet-point findings grounded directly in the computed result DataFrame
- **Dataset KPI Cards** — Instantly displays Total Rows, Total Columns, Numeric Columns, and Missing Values
- **Filtered Data Table & CSV Export** — Inspect the exact transformed table and download it as a `.csv` file
- **Query History** — Revisit any previous query, chart, and insight from the sidebar in one click without re-running the API
- **Code Transparency** — View the exact generated single-line Pandas code inside the **Technical Details** expander
- **Fast Cached Loading & Dark UI** — Uses `@st.cache_data` for file parsing and a custom dark-mode Streamlit theme (`#0e0e0e`, `#6c63ff`, `#48cfad`)

---

## 🔄 How It Works

```mermaid
flowchart LR
    A[Upload CSV / Excel] --> B[Extract Schema & 3 Sample Rows]
    B --> C[User Enters Plain English Query]
    C --> D[Gemini Generates JSON Plan]
    D --> E[Execute Single-Line Pandas Code]
    E --> F[Render Plotly Chart + AI Insights]
    F --> G[Export Filtered CSV & Save History]
```

1. **Upload Data:** `app.py` reads the uploaded `.csv`/`.xlsx`/`.xls` file (cached via `@st.cache_data`) and initializes `LogicEngine(df)`.
2. **Schema & Sample Extraction:** `LogicEngine` extracts column names, data types (`dtypes`), and only the first 3 sample rows (`df.head(3)`) to keep prompts lightweight and private.
3. **AI Query Planning:** Gemini translates the question into a strict JSON plan containing `pandas_code`, `chart_type`, `x`, `y`, `z` (optional), and `title`.
4. **Dynamic Pandas Execution:** `LogicEngine.execute_logic()` runs the generated code on `df` to produce `result_df` (automatically converting `pd.Series` outputs to `pd.DataFrame` when needed).
5. **Chart Rendering & Insights:** `ChartLibrary.create_chart()` builds a dark-themed interactive Plotly figure, and `LogicEngine.generate_insights()` summarizes the actual computed rows into bullet points.

---

## 📁 Project Structure & File Details

```text
Text_to_Visual/
├── app.py                     # Main Streamlit UI, caching, KPI cards, history & orchestration
├── engine/
│   └── query_processor.py     # LogicEngine: prompt builder, JSON parser, Pandas executor & AI insights
├── assets/
│   └── charts.py              # ChartLibrary: dark-themed Plotly chart builders & dispatcher
├── image/                     # Sample output chart screenshots
│   ├── top-10-products-by-total-revenue.png
│   ├── top-10-dates-by-total-revenue.png
│   ├── marketing-spend-vs-revenue.png
│   ├── total-revenue-share-by-region.png
│   └── distribution-of-customer-ages.png
├── sample_sales_data.csv      # Ready-to-use 30-row sample dataset for testing all chart types
├── requirements.txt           # Python dependencies
├── .gitignore                 # Excludes venv/, __pycache__/, *.pyc, .env, .claude/
└── README.md                  # Documentation and deployment guide
```

| File | Responsibility |
|---|---|
| `app.py` | Configures the Streamlit page and custom CSS dark theme, handles sidebar inputs (API key, model selection, file upload, query history), renders dataset KPI cards, orchestrates query execution, and provides CSV download & technical details. |
| `engine/query_processor.py` | Contains `LogicEngine` which builds structured prompts from dataset schema + 3 sample rows, extracts/parses JSON plans cleanly, executes Pandas logic safely into `result_df`, and generates grounded bullet-point insights. |
| `assets/charts.py` | Contains `ChartLibrary` with unified `plotly_dark` theming (`apply_theme`) and 8 chart builders (`bar_chart`, `line_chart`, `area_chart`, `scatter_plot`, `pie_chart`, `histogram`, `box_chart`, `heatmap`) routed via `create_chart()`. |
| `sample_sales_data.csv` | Included 30-row sales dataset (`order_id`, `date`, `product`, `category`, `region`, `units_sold`, `unit_price`, `revenue`, `marketing_spend`, `customer_age`) for instant exploration. |
| `requirements.txt` | Lists `streamlit`, `pandas`, `plotly`, `google-genai`, `numpy`, and `openpyxl`. |

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| **Frontend / UI** | Streamlit (`>=1.60.0`) + Custom CSS |
| **AI / LLM** | Google Gemini (`google-genai >=0.3.0`, default `gemini-3.1-flash-lite`) |
| **Data Processing** | Pandas (`>=2.0.0`), NumPy (`>=1.24.0`), OpenPyXL (`>=3.1.0`) |
| **Visualizations** | Plotly Express (`>=5.0.0`) |

---

## 🚀 Quick Start (Run Locally)

### Prerequisites
- Python **3.10 or higher** (tested on Python 3.13)
- A free [Google Gemini API key](https://aistudio.google.com/app/apikey)

### 1. Clone the repository
```bash
git clone https://github.com/SakshamScriptt/Text_to_Visual.git
cd Text_to_Visual
```

### 2. Create and activate a virtual environment

**Windows (PowerShell):**
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

**Windows (CMD):**
```cmd
python -m venv venv
venv\Scripts\activate
```

**Mac / Linux:**
```bash
python -m venv venv
source venv/bin/activate
```

> You should see `(venv)` at the start of your terminal prompt once activated.

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Run the application
```bash
streamlit run app.py
```

### 5. Explore your data
1. Paste your **Google Gemini API key** in the sidebar *(or set `GOOGLE_API_KEY` as an environment variable)*.
2. Upload any `.csv`, `.xlsx`, or `.xls` file (try the included `sample_sales_data.csv`).
3. Type a question in plain English and click **Generate Visualization**.

---

## 💡 Example Queries (Tested with `sample_sales_data.csv`)

| Query | Chart Type |
|---|---|
| `Top 10 products by total revenue` | Bar |
| `Revenue trend over time by date` | Line |
| `Cumulative revenue over time by date` | Area |
| `Marketing spend vs revenue` | Scatter |
| `Total revenue share by region` | Pie |
| `Distribution of customer ages` | Histogram |
| `Revenue distribution by category` | Box |
| `Correlation between numeric columns` | Heatmap |

---

## 📸 Output Gallery (`sample_sales_data.csv`)

### Bar Chart — Top 10 Products by Total Revenue
![Top 10 Products by Total Revenue](image/top-10-products-by-total-revenue.png)

### Line Chart — Revenue Trend Over Time
![Top 10 Dates by Total Revenue](image/top-10-dates-by-total-revenue.png)

### Scatter Plot — Marketing Spend vs Revenue
![Marketing Spend vs Revenue](image/marketing-spend-vs-revenue.png)

### Pie Chart — Total Revenue Share by Region
![Total Revenue Share by Region](image/total-revenue-share-by-region.png)

### Histogram — Distribution of Customer Ages
![Distribution of Customer Ages](image/distribution-of-customer-ages.png)

---

## ☁️ Free Deployment Options

### Option 1: Streamlit Community Cloud (Recommended)
> **Live Deployment:** [https://texttovisual-gwmjdhmumk5ogxw4mgqjpg.streamlit.app/](https://texttovisual-gwmjdhmumk5ogxw4mgqjpg.streamlit.app/)

1. Push this repository to **GitHub**.
2. Go to [share.streamlit.io](https://share.streamlit.io) and sign in with GitHub.
3. Click **Create app** → select your repository, branch `main`, and main file `app.py`.
4. Click **Deploy!** — your app will be live in 1–2 minutes.

### Option 2: Render
1. Push this repository to **GitHub**.
2. Go to [render.com](https://render.com) → **New +** → **Web Service** and connect your repository.
3. Configure:

| Setting | Value |
|---|---|
| **Instance Type** | `Free` |
| **Build Command** | `pip install -r requirements.txt` |
| **Start Command** | `streamlit run app.py --server.port $PORT --server.address 0.0.0.0` |

4. Click **Deploy Web Service**.

> **Security Note:** For public deployments, leave `GOOGLE_API_KEY` unset on the server so each user provides their own key in the sidebar rather than consuming your personal API quota.

---

*Built by **Saksham Pratap***
