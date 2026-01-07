from bokeh.plotting import figure, save, output_file
from bokeh.models import ColumnDataSource, Div, Span
from bokeh.layouts import column, row
import pandas as pd
import numpy as np
import re
import os

def clean_price(price_str):
    """Extracts numeric price from string."""
    try:
        match = re.search(r"[\d,]+(\.\d{2})?", price_str)
        if match:
            return float(match.group(0).replace(',', ''))
    except Exception:
        pass
    return None

def create_dashboard(product_list, search_query, analysis_text=""):
    """Creates a professional dashboard with multiple Bokeh graphs and analysis."""
    if not product_list:
        print("--- Visualization: No data to plot. ---")
        return

    # Prepare DataFrame
    data = []
    for item in product_list:
        price = clean_price(item['Price'])
        if price is not None:
            data.append({
                'name': item['Product Name'],
                'price': price,
                'short_name': item['Product Name'][:30] + "..." if len(item['Product Name']) > 30 else item['Product Name']
            })
    
    if not data:
        print("--- Visualization: No valid price data found. ---")
        return

    df = pd.DataFrame(data)
    df['index'] = df.index
    
    # --- 1. Scatter Plot (Price Distribution) ---
    source = ColumnDataSource(df)
    p_scatter = figure(title=f"Price Distribution for '{search_query}'", 
                       x_axis_label='Item Index', 
                       y_axis_label='Price ($)',
                       tooltips=[("Name", "@name"), ("Price", "$@price{0.2f}")],
                       width=700, height=400)
    
    p_scatter.scatter(x='index', y='price', size=8, source=source, legend_label="Price", color="navy", alpha=0.6)
    
    avg_price = df['price'].mean()
    avg_line = Span(location=avg_price, dimension='width', line_color='red', line_dash='dashed', line_width=2)
    p_scatter.add_layout(avg_line)
    p_scatter.legend.location = "top_left"

    # --- 2. Histogram (Price Frequency) ---
    hist, edges = np.histogram(df['price'], bins=10)
    hist_df = pd.DataFrame({'top': hist, 'left': edges[:-1], 'right': edges[1:]})
    hist_source = ColumnDataSource(hist_df)
    
    p_hist = figure(title="Price Frequency Histogram", 
                    x_axis_label='Price ($)', 
                    y_axis_label='Count',
                    width=700, height=400)
    p_hist.quad(top='top', bottom=0, left='left', right='right', source=hist_source,
                fill_color="skyblue", line_color="white", alpha=0.7)

    # --- 3. Price Statistics Box (Text) ---
    stats_text = f"""
    <div style="font-family: Arial; padding: 10px; border: 1px solid #ddd; border-radius: 5px;">
        <h3 style="margin-top: 0;">Quick Stats</h3>
        <p><b>Count:</b> {len(df)} items</p>
        <p><b>Average Price:</b> ${df['price'].mean():.2f}</p>
        <p><b>Median Price:</b> ${df['price'].median():.2f}</p>
        <p><b>Min Price:</b> ${df['price'].min():.2f}</p>
        <p><b>Max Price:</b> ${df['price'].max():.2f}</p>
    </div>
    """
    stats_div = Div(text=stats_text, width=300)

    # --- 4. Top 5 Cheapest Items (Bar Chart) ---
    df_sorted = df.sort_values('price').head(5)
    df_sorted['unique_name'] = df_sorted['short_name'] + " (" + df_sorted.index.astype(str) + ")"
    source_bar = ColumnDataSource(df_sorted)
    
    p_bar = figure(y_range=df_sorted['unique_name'], title="Top 5 Cheapest Options",
                   x_axis_label='Price ($)', height=300, width=700,
                   tooltips=[("Name", "@name"), ("Price", "$@price{0.2f}")])
    p_bar.hbar(y='unique_name', right='price', height=0.5, source=source_bar, color="green", alpha=0.6)

    # --- Layout Construction ---
    formatted_analysis = str(analysis_text)
    if not ("<p>" in formatted_analysis or "<ul>" in formatted_analysis or "<h3>" in formatted_analysis):
        formatted_analysis = formatted_analysis.replace("\n", "<br>")

    analysis_div = Div(text=f"""
        <div style="font-family: Arial, sans-serif; padding: 20px; background-color: #f4f4f4; border-radius: 5px; margin-top: 20px;">
            <h2 style="color: #333;">AI Market Analysis</h2>
            <div style="font-size: 14px; line-height: 1.6; color: #555;">
                {formatted_analysis}
            </div>
        </div>
    """, width=1000)

    row1 = row(p_scatter, stats_div)
    row2 = row(p_hist)
    row3 = row(p_bar)
    
    dashboard = column(
        Div(text=f"<h1 style='font-family: Arial; text-align: center;'>eBay Market Dashboard: {search_query}</h1>"),
        row1,
        row2,
        row3,
        analysis_div
    )

    output_filename = f"ebay_dashboard_{search_query.replace(' ', '_')}.html"
    output_file(output_filename)
    
    print(f"--- Visualization: Dashboard created at {output_filename} ---")
    try:
        save(dashboard)
        import webbrowser
        webbrowser.open(f"file://{os.path.abspath(output_filename)}")
    except Exception as e:
        print(f"--- Visualization: Could not open browser automatically: {e} ---")
