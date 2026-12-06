import pandas as pd
import json
import re
from typing import Dict, Any


class LogicEngine:
    def __init__(self, df: pd.DataFrame):
        self.df = df
        self.columns = self.df.columns.tolist()
        self.dtypes = {col: str(dtype) for col, dtype in self.df.dtypes.items()}
        self.schema_info = ", ".join([f"{col} ({dtype})" for col, dtype in self.dtypes.items()])

    def get_prompt(self, query: str) -> str:
        sample = self.df.head(3).to_dict(orient='records')
        return f"""
        You are a data analysis expert. Translate the user's query into a JSON plan for Pandas operations.

        Dataset Schema: {self.schema_info}
        Sample Rows: {json.dumps(sample, default=str)}

        User Query: "{query}"

        Return ONLY valid JSON with this structure:
        {{
            "pandas_code": "A single line of pandas code that transforms the dataframe 'df' into 'result_df'. Use only standard pandas/numpy operations.",
            "chart_type": "one of: bar, line, scatter, pie, histogram, box, area, heatmap",
            "x": "column name for x axis (or null for correlation heatmap)",
            "y": "column name for y axis (or null for histogram / correlation heatmap)",
            "z": "column name for z/intensity value (only for heatmap if needed, otherwise null)",
            "title": "Clear descriptive title for the chart"
        }}

        Rules:
        - pandas_code must assign a DataFrame to result_df (if using groupby, call .reset_index())
        - Use actual column names from the schema above
        - Pick the most suitable chart_type based on the data and query:
          * bar: categorical comparisons or top-N rankings
          * line: trends over time or ordered sequences
          * area: cumulative or filled trends over time
          * scatter: relationship between two numeric columns
          * pie: percentage or share breakdown across categories
          * histogram: frequency distribution of a single numeric column
          * box: distribution, median, and outliers across categories or for a numeric column
          * heatmap: correlation matrix (`result_df = df.corr(numeric_only=True)` with x=null, y=null) or 2D density/intensity grid
        - Do NOT use import statements or multi-line code

        Example:
        Query: "Top 10 rows by revenue"
        Output: {{
            "pandas_code": "result_df = df.nlargest(10, 'revenue')",
            "chart_type": "bar",
            "x": "product",
            "y": "revenue",
            "z": null,
            "title": "Top 10 Products by Revenue"
        }}
        """

    def process_query(self, query: str, gemini_client) -> Dict[str, Any]:
        prompt = self.get_prompt(query)
        response = gemini_client(prompt)

        try:
            clean_response = response.strip().replace('```json', '').replace('```', '').strip()
            try:
                plan = json.loads(clean_response)
            except json.JSONDecodeError:
                match = re.search(r'\{.*\}', clean_response, re.DOTALL)
                if not match:
                    raise
                plan = json.loads(match.group(0))
            return plan
        except Exception as e:
            return {"error": f"Failed to parse model output: {str(e)}", "raw": response}

    def execute_logic(self, plan: Dict[str, Any]) -> pd.DataFrame:
        import numpy as np
        local_vars = {'df': self.df, 'pd': pd, 'np': np}
        exec(plan['pandas_code'], {"__builtins__": __builtins__, "pd": pd, "np": np}, local_vars)
        if 'result_df' not in local_vars:
            raise ValueError("Generated code did not assign 'result_df'.")
        result = local_vars['result_df']
        if isinstance(result, pd.Series):
            result = result.reset_index()
        return result

    def generate_insights(self, query: str, result_df: pd.DataFrame, gemini_client) -> str:
        """Generate 2-3 concise bullet-point insights grounded in result_df."""
        preview_rows = result_df.head(20).to_dict(orient='records')
        prompt = f"""
        You are a data analyst summarizing query results for a user.

        User Query: "{query}"
        Result Shape: {result_df.shape[0]} rows x {result_df.shape[1]} columns
        Result Preview (up to 20 rows): {json.dumps(preview_rows, default=str)}

        Write 2 to 3 concise, insightful bullet points highlighting key findings, top/bottom values, trends, or patterns strictly from the data above.
        Use plain markdown bullet points (`- ...`). Do not invent numbers that are not in the data.
        """
        try:
            response = gemini_client(prompt).strip()
            if response.startswith("{") and '"error"' in response:
                return ""
            return response
        except Exception:
            return ""
