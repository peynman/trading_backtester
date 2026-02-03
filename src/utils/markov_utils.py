def csv_to_html_table(odf, html_filepath):
    html_content = odf.to_html(
        index=False,
        border=1,
        classes='csv-table',
        escape=False  # allows rendering HTML in cells if needed
    )

    # Wrap with full HTML structure
    full_html = f"""<!DOCTYPE html>
                    <html lang="en">
                    <head>
                        <meta charset="UTF-8">
                        <title>CSV Table</title>
                        <style>
                            .csv-table {{
                                border-collapse: collapse;
                                width: 100%;
                            }}
                            .csv-table th, .csv-table td {{
                                border: 1px solid #ccc;
                                padding: 8px;
                                text-align: left;
                            }}
                            .csv-table th {{
                                background-color: #f2f2f2;
                            }}
                        </style>
                    </head>
                    <body>
                    {html_content}
                    </body>
                    </html>
                    """

    # Write to HTML file
    try:
        with open(html_filepath, 'w', encoding='utf-8') as f:
            f.write(full_html)
        print(f"HTML table written to {html_filepath}")
    except Exception as e:
        print(f"Error writing HTML file: {e}")

def get_expo_values(open, close, high, low, max_expo):
    om = 0
    cm = 0
    expo = 2
    height = abs(high - low)
    while expo <= max_expo:
        low_expo = low + height / expo
        high_expo = high - height / expo

        om = int(expo / +2) if open >= high_expo else om
        om = int(expo / -2) if open < low_expo else om
        cm = int(expo / +2) if close > high_expo else cm
        cm = int(expo / -2) if close <= low_expo else cm

        expo = expo * 2
    
    return om,cm