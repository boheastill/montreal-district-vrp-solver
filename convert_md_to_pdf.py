import os
import subprocess
import markdown

def main():
    # 1. Read the walkthrough.md file
    md_file_path = r"D:\upwrok-demo\Optimize Vehicle Routing\walkthrough.md"
    if not os.path.exists(md_file_path):
        print(f"Error: Walkthrough markdown file not found at {md_file_path}")
        return
        
    with open(md_file_path, 'r', encoding='utf-8') as f:
        md_text = f.read()
        
    # Replace absolute paths with local relative paths for HTML/PDF rendering
    import re
    md_text = re.sub(r'\(C:\\Users\\.*\\([a-zA-Z0-9_\-]+\.png)\)', r'(\1)', md_text)
    print("Pre-processed image paths for local HTML rendering.")
        
    # 2. Split by <!-- page-break --> to create page groups
    parts = md_text.split('<!-- page-break -->')
    wrapped_parts = []
    for i, part in enumerate(parts):
        if part.strip():
            page_html = markdown.markdown(part.strip(), extensions=['tables'])
            # Add custom footer at the bottom of each page
            footer_html = f"""
            <div class="page-footer">
                <span>Optimize Vehicle Routing Problem (VRP) with Districts</span>
                <span>Page {i+1} of 3</span>
            </div>
            """
            wrapped_parts.append(f'<div class="page-group">{page_html}{footer_html}</div>')
    html_body = '\n'.join(wrapped_parts)
    
    # 3. Create a beautiful CSS print template
    html_template = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>Montreal VRP Routing Optimization Simulation Report</title>
    <style>
        @page {{
            size: A4;
            margin: 10mm 15mm 10mm 15mm;
        }}
        body {{
            font-family: system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, "Microsoft YaHei", sans-serif;
            color: #2d3748;
            line-height: 1.4;
            font-size: 9.5pt;
            margin: 0;
            padding: 0;
        }}
        .page-group {{
            page-break-after: always;
            box-sizing: border-box;
            position: relative;
            height: 265mm; /* Set height to fit A4 page height with margins */
        }}
        .page-group:last-of-type {{
            page-break-after: avoid;
        }}
        h2 {{
            font-size: 13pt;
            color: #1a365d;
            border-bottom: 2px solid #2b6cb0;
            padding-bottom: 3px;
            margin-top: 0;
            margin-bottom: 8px;
        }}
        h3 {{
            font-size: 10pt;
            color: #2b6cb0;
            margin-top: 5px;
            margin-bottom: 3px;
            font-weight: 600;
        }}
        .gains-header {{
            color: #2f855a !important;
            border-bottom: 1px solid #c6f6d5;
            padding-bottom: 2px;
            margin-top: 8px !important;
        }}
        .losses-header {{
            color: #c53030 !important;
            border-bottom: 1px solid #fed7d7;
            padding-bottom: 2px;
            margin-top: 8px !important;
        }}
        p {{
            margin: 0;
            margin-bottom: 4px;
        }}
        ul, ol {{
            margin-top: 4px;
            margin-bottom: 4px;
            padding-left: 18px;
            font-size: 9pt;
        }}
        li {{
            margin-bottom: 2px;
        }}
        img {{
            max-height: 235px; /* Limit height strictly so both maps and text fit on one A4 page */
            width: auto;
            display: block;
            margin: 2px auto;
            border: 1px solid #cbd5e0;
            border-radius: 4px;
            box-shadow: 0 2px 6px rgba(0, 0, 0, 0.05);
        }}
        hr {{
            border: 0;
            border-top: 1px solid #cbd5e0;
            margin: 12px 0;
        }}
        strong {{
            color: #1a202c;
        }}
        
        /* Tech implementation block styling at the bottom of the page */
        .page-group hr ~ h3 {{
            color: #2b6cb0;
            font-size: 9.5pt;
            margin-top: 8px;
            margin-bottom: 4px;
            font-family: system-ui, sans-serif;
            border-left: 3px solid #2b6cb0;
            padding-left: 6px;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }}
        .page-group hr ~ ul {{
            font-size: 8.5pt;
            color: #4a5568;
            background: #f8fafc;
            border: 1px solid #e2e8f0;
            border-radius: 4px;
            padding: 8px 10px 8px 20px;
            margin-top: 4px;
            list-style-type: square;
        }}
        .page-group hr ~ ul li {{
            margin-bottom: 3px;
        }}
        .page-group hr ~ ul li:last-child {{
            margin-bottom: 0;
        }}
        
        /* Custom footer layout positioned at the absolute bottom of the A4 print page */
        .page-footer {{
            position: absolute;
            bottom: 0;
            left: 0;
            right: 0;
            border-top: 1px solid #cbd5e0;
            padding-top: 6px;
            display: flex;
            justify-content: space-between;
            font-size: 8pt;
            color: #718096;
            font-family: system-ui, sans-serif;
            font-weight: 500;
        }}
    </style>
</head>
<body>
    <div class="content">
        {html_body}
    </div>
</body>
</html>
"""

    # 4. Write self-contained HTML to a temporary file
    temp_html_path = r"D:\upwrok-demo\Optimize Vehicle Routing\walkthrough.html"
    with open(temp_html_path, 'w', encoding='utf-8') as f:
        f.write(html_template)
    print(f"Generated temporary HTML file at {temp_html_path}")
    
    # 5. Compile HTML to PDF using headless Microsoft Edge
    output_pdf_path = r"D:\upwrok-demo\Optimize Vehicle Routing\Montreal_VRP_Routing_Optimization_Report.pdf"
    edge_path = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
    
    command = [
        edge_path,
        "--headless",
        f"--print-to-pdf={output_pdf_path}",
        "--no-margins", # let CSS handle margins
        "--no-pdf-header-footer", # completely disable browser's default path and date watermarks
        temp_html_path
    ]
    
    print("Running Microsoft Edge in headless mode to print PDF...")
    try:
        subprocess.run(command, check=True)
        print(f"Successfully generated PDF report: {output_pdf_path}")
        
    except subprocess.CalledProcessError as e:
        print(f"Error during PDF generation: {e}")

if __name__ == "__main__":
    main()
