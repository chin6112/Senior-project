"""
Export module for generating reports in PDF, Excel, and HTML formats
"""

import os
import io
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT


class ExportService:
    """Service for exporting validation reports in multiple formats"""

    def __init__(self, output_dir: str = "./reports"):
        """Initialize export service
        
        Args:
            output_dir: Directory to save reports
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def export_to_excel(
        self,
        file_name: str,
        validation_results: Dict,
        anomalies: Optional[pd.DataFrame] = None,
        failures: Optional[pd.DataFrame] = None
    ) -> str:
        """Export validation results to Excel with multiple sheets
        
        Args:
            file_name: Original file name
            validation_results: Validation results dictionary
            anomalies: Anomaly detection results DataFrame
            failures: Validation failures DataFrame
            
        Returns:
            Path to generated Excel file
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        excel_file = self.output_dir / f"report_{file_name.replace('.csv', '')}_{timestamp}.xlsx"

        with pd.ExcelWriter(excel_file, engine='openpyxl') as writer:
            # Sheet 1: Summary
            summary_df = pd.DataFrame({
                'Metric': [
                    'File Name',
                    'Processed At',
                    'Total Rows',
                    'Failed Rows',
                    'Pass Rate (%)',
                    'Status',
                    'Anomalies Detected'
                ],
                'Value': [
                    validation_results.get('file_name', ''),
                    validation_results.get('timestamp', ''),
                    validation_results.get('rows_checked', 0),
                    validation_results.get('rows_failed', 0),
                    f"{validation_results.get('pass_rate', 0):.2f}",
                    validation_results.get('status', ''),
                    len(anomalies) if anomalies is not None else 0
                ]
            })
            summary_df.to_excel(writer, sheet_name='Summary', index=False)

            # Sheet 2: Validation Results
            if 'validation_results' in validation_results:
                val_df = pd.DataFrame([
                    {
                        'Check': rule,
                        'Failed Count': count,
                        'Severity': validation_results['validation_results'].get(rule, {}).get('severity', 'INFO')
                    }
                    for rule, count in validation_results['validation_results'].items()
                ])
                val_df.to_excel(writer, sheet_name='Validation Results', index=False)

            # Sheet 3: Anomalies (if exists)
            if anomalies is not None and not anomalies.empty:
                anomalies.to_excel(writer, sheet_name='Anomalies', index=False)

            # Sheet 4: Failed Rows (if exists)
            if failures is not None and not failures.empty:
                # Limit to first 1000 rows for Excel
                failures.head(1000).to_excel(writer, sheet_name='Failed Rows', index=False)
                if len(failures) > 1000:
                    metadata = pd.DataFrame({
                        'Note': ['File contains more than 1000 failed rows'],
                        'Total Failed': [len(failures)]
                    })
                    metadata.to_excel(writer, sheet_name='Notes', index=False)

            # Format sheets
            for sheet_name, worksheet in writer.sheets.items():
                for column in worksheet.columns:
                    max_length = 0
                    column_letter = column[0].column_letter
                    for cell in column:
                        try:
                            if len(str(cell.value)) > max_length:
                                max_length = len(str(cell.value))
                        except:
                            pass
                    adjusted_width = min(max_length + 2, 50)
                    worksheet.column_dimensions[column_letter].width = adjusted_width

        return str(excel_file)

    def export_to_pdf(
        self,
        file_name: str,
        validation_results: Dict,
        anomalies: Optional[pd.DataFrame] = None,
        logo_path: Optional[str] = None
    ) -> str:
        """Export validation results to PDF report
        
        Args:
            file_name: Original file name
            validation_results: Validation results dictionary
            anomalies: Anomaly detection results DataFrame
            logo_path: Path to company logo (optional)
            
        Returns:
            Path to generated PDF file
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        pdf_file = self.output_dir / f"report_{file_name.replace('.csv', '')}_{timestamp}.pdf"

        # Create PDF
        doc = SimpleDocTemplate(
            str(pdf_file),
            pagesize=A4,
            rightMargin=0.75*inch,
            leftMargin=0.75*inch,
            topMargin=0.75*inch,
            bottomMargin=0.75*inch
        )

        story = []
        styles = getSampleStyleSheet()

        # Title
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=24,
            textColor=colors.HexColor('#1f77b4'),
            spaceAfter=30,
            alignment=TA_CENTER
        )
        story.append(Paragraph("Data Quality Validation Report", title_style))

        # Header info
        header_style = ParagraphStyle(
            'Header',
            parent=styles['Normal'],
            fontSize=10,
            textColor=colors.grey
        )
        header_data = [
            f"<b>File:</b> {validation_results.get('file_name', 'N/A')}",
            f"<b>Generated:</b> {validation_results.get('timestamp', 'N/A')}",
            f"<b>Status:</b> <font color='red'><b>{validation_results.get('status', 'UNKNOWN')}</b></font>"
        ]
        for text in header_data:
            story.append(Paragraph(text, header_style))

        story.append(Spacer(1, 0.3*inch))

        # Summary Table
        summary_data = [
            ['Metric', 'Value'],
            ['Total Rows', str(validation_results.get('rows_checked', 0))],
            ['Failed Rows', str(validation_results.get('rows_failed', 0))],
            ['Pass Rate', f"{validation_results.get('pass_rate', 0):.2f}%"],
            ['Anomalies Detected', str(len(anomalies) if anomalies is not None else 0)],
        ]

        summary_table = Table(summary_data, colWidths=[2.5*inch, 2.5*inch])
        summary_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1f77b4')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 12),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        story.append(summary_table)
        story.append(Spacer(1, 0.2*inch))

        # Validation Results
        if 'validation_results' in validation_results and validation_results['validation_results']:
            story.append(Paragraph("Validation Results", styles['Heading2']))
            val_data = [['Check', 'Failed Count', 'Status']]
            for rule, count in validation_results['validation_results'].items():
                val_data.append([rule, str(count), '❌ FAILED' if count > 0 else '✅ PASSED'])

            val_table = Table(val_data, colWidths=[2.5*inch, 1.5*inch, 1.5*inch])
            val_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1f77b4')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 11),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.lightgrey),
                ('GRID', (0, 0), (-1, -1), 1, colors.black)
            ]))
            story.append(val_table)
            story.append(Spacer(1, 0.2*inch))

        # Anomalies Section
        if anomalies is not None and not anomalies.empty:
            story.append(PageBreak())
            story.append(Paragraph("Detected Anomalies", styles['Heading2']))
            story.append(Paragraph(
                f"Found {len(anomalies)} anomalies with confidence > 80%",
                styles['Normal']
            ))
            story.append(Spacer(1, 0.1*inch))

            # Show top 10 anomalies
            top_anomalies = anomalies.head(10)
            anom_data = [['Row ID', 'Score', 'Affected Columns']]
            for _, row in top_anomalies.iterrows():
                anom_data.append([
                    str(row.get('row_id', 'N/A')),
                    f"{row.get('combined_score', 0):.2f}",
                    str(row.get('affected_columns', [])[:2])
                ])

            anom_table = Table(anom_data, colWidths=[1.5*inch, 1.5*inch, 2.5*inch])
            anom_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.orange),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('GRID', (0, 0), (-1, -1), 1, colors.grey)
            ]))
            story.append(anom_table)

        # Footer
        story.append(Spacer(1, 0.3*inch))
        footer_text = "This report was automatically generated by Data Quality System"
        story.append(Paragraph(footer_text, ParagraphStyle(
            'Footer',
            parent=styles['Normal'],
            fontSize=8,
            textColor=colors.grey,
            alignment=TA_CENTER
        )))

        # Build PDF
        doc.build(story)
        return str(pdf_file)

    def export_to_html(
        self,
        file_name: str,
        validation_results: Dict,
        anomalies: Optional[pd.DataFrame] = None,
        failures: Optional[pd.DataFrame] = None
    ) -> str:
        """Export validation results to HTML report
        
        Args:
            file_name: Original file name
            validation_results: Validation results dictionary
            anomalies: Anomaly detection results DataFrame
            failures: Validation failures DataFrame
            
        Returns:
            Path to generated HTML file
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        html_file = self.output_dir / f"report_{file_name.replace('.csv', '')}_{timestamp}.html"

        # Build HTML
        html_content = f"""
        <!DOCTYPE html>
        <html lang="en">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>Data Quality Report - {file_name}</title>
            <style>
                * {{ margin: 0; padding: 0; box-sizing: border-box; }}
                body {{ font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background: #f5f5f5; padding: 20px; }}
                .container {{ max-width: 1200px; margin: 0 auto; background: white; padding: 30px; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }}
                h1 {{ color: #1f77b4; margin-bottom: 20px; border-bottom: 3px solid #1f77b4; padding-bottom: 10px; }}
                h2 {{ color: #333; margin-top: 30px; margin-bottom: 15px; }}
                .summary {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 15px; margin-bottom: 30px; }}
                .summary-card {{ background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 20px; border-radius: 8px; text-align: center; }}
                .summary-card.pass {{ background: linear-gradient(135deg, #11998e 0%, #38ef7d 100%); }}
                .summary-card.fail {{ background: linear-gradient(135deg, #eb3349 0%, #f45c43 100%); }}
                .summary-card.warn {{ background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%); }}
                .summary-card h3 {{ font-size: 14px; opacity: 0.9; margin-bottom: 10px; }}
                .summary-card .value {{ font-size: 32px; font-weight: bold; }}
                table {{ width: 100%; border-collapse: collapse; margin-bottom: 20px; }}
                th {{ background: #1f77b4; color: white; padding: 12px; text-align: left; font-weight: 600; }}
                td {{ padding: 10px 12px; border-bottom: 1px solid #ddd; }}
                tr:hover {{ background: #f9f9f9; }}
                .status {{ padding: 5px 10px; border-radius: 4px; font-weight: 500; }}
                .status.pass {{ background: #d4edda; color: #155724; }}
                .status.fail {{ background: #f8d7da; color: #721c24; }}
                .status.warn {{ background: #fff3cd; color: #856404; }}
                .metric {{ display: flex; justify-content: space-between; padding: 10px 0; border-bottom: 1px solid #eee; }}
                .metric-label {{ font-weight: 500; color: #555; }}
                .metric-value {{ color: #1f77b4; font-weight: 600; }}
                .footer {{ text-align: center; color: #999; font-size: 12px; margin-top: 30px; padding-top: 20px; border-top: 1px solid #eee; }}
                .alert {{ padding: 15px; border-radius: 4px; margin-bottom: 20px; }}
                .alert-warning {{ background: #fff3cd; border-left: 4px solid #ffc107; color: #856404; }}
                .alert-danger {{ background: #f8d7da; border-left: 4px solid #dc3545; color: #721c24; }}
                .alert-success {{ background: #d4edda; border-left: 4px solid #28a745; color: #155724; }}
            </style>
        </head>
        <body>
            <div class="container">
                <h1>📊 Data Quality Validation Report</h1>
                
                <div class="metric">
                    <span class="metric-label">File:</span>
                    <span class="metric-value">{validation_results.get('file_name', 'N/A')}</span>
                </div>
                <div class="metric">
                    <span class="metric-label">Generated:</span>
                    <span class="metric-value">{validation_results.get('timestamp', 'N/A')}</span>
                </div>
                <div class="metric">
                    <span class="metric-label">Status:</span>
                    <span class="metric-value status {validation_results.get('status', 'UNKNOWN').lower()}">{validation_results.get('status', 'UNKNOWN')}</span>
                </div>

                <div class="summary">
                    <div class="summary-card">
                        <h3>Total Rows</h3>
                        <div class="value">{validation_results.get('rows_checked', 0)}</div>
                    </div>
                    <div class="summary-card fail">
                        <h3>Failed Rows</h3>
                        <div class="value">{validation_results.get('rows_failed', 0)}</div>
                    </div>
                    <div class="summary-card pass">
                        <h3>Pass Rate</h3>
                        <div class="value">{validation_results.get('pass_rate', 0):.1f}%</div>
                    </div>
                    <div class="summary-card warn">
                        <h3>Anomalies</h3>
                        <div class="value">{len(anomalies) if anomalies is not None else 0}</div>
                    </div>
                </div>

                <h2>Validation Results</h2>
                <table>
                    <thead>
                        <tr>
                            <th>Check</th>
                            <th>Failed Count</th>
                            <th>Status</th>
                        </tr>
                    </thead>
                    <tbody>
        """

        if 'validation_results' in validation_results:
            for rule, count in validation_results['validation_results'].items():
                status_class = 'pass' if count == 0 else 'fail'
                status_text = '✅ PASSED' if count == 0 else '❌ FAILED'
                html_content += f"""
                        <tr>
                            <td>{rule}</td>
                            <td>{count}</td>
                            <td><span class="status {status_class}">{status_text}</span></td>
                        </tr>
                """

        html_content += """
                    </tbody>
                </table>
        """

        # Anomalies section
        if anomalies is not None and not anomalies.empty:
            html_content += f"""
                <h2>🔴 Detected Anomalies ({len(anomalies)} found)</h2>
                <table>
                    <thead>
                        <tr>
                            <th>Row ID</th>
                            <th>Confidence Score</th>
                            <th>Affected Columns</th>
                        </tr>
                    </thead>
                    <tbody>
            """
            for _, row in anomalies.head(100).iterrows():
                html_content += f"""
                        <tr>
                            <td>{row.get('row_id', 'N/A')}</td>
                            <td>{row.get('combined_score', 0):.2%}</td>
                            <td>{', '.join(map(str, row.get('affected_columns', [])[:3]))}</td>
                        </tr>
                """
            html_content += """
                    </tbody>
                </table>
            """

        html_content += f"""
                <div class="footer">
                    <p>Generated by Data Quality System | {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
                </div>
            </div>
        </body>
        </html>
        """

        with open(html_file, 'w', encoding='utf-8') as f:
            f.write(html_content)

        return str(html_file)

    def export_to_csv(
        self,
        file_name: str,
        validation_results: Dict,
        anomalies: Optional[pd.DataFrame] = None,
        failures: Optional[pd.DataFrame] = None
    ) -> List[str]:
        """Export validation results to CSV files
        
        Args:
            file_name: Original file name
            validation_results: Validation results dictionary
            anomalies: Anomaly detection results DataFrame
            failures: Validation failures DataFrame
            
        Returns:
            List of paths to generated CSV files
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        csv_files = []

        # Summary CSV
        summary_file = self.output_dir / f"summary_{file_name.replace('.csv', '')}_{timestamp}.csv"
        summary_df = pd.DataFrame({
            'File Name': [validation_results.get('file_name', '')],
            'Processed At': [validation_results.get('timestamp', '')],
            'Total Rows': [validation_results.get('rows_checked', 0)],
            'Failed Rows': [validation_results.get('rows_failed', 0)],
            'Pass Rate (%)': [f"{validation_results.get('pass_rate', 0):.2f}"],
            'Status': [validation_results.get('status', '')]
        })
        summary_df.to_csv(summary_file, index=False)
        csv_files.append(str(summary_file))

        # Anomalies CSV
        if anomalies is not None and not anomalies.empty:
            anom_file = self.output_dir / f"anomalies_{file_name.replace('.csv', '')}_{timestamp}.csv"
            anomalies.to_csv(anom_file, index=False)
            csv_files.append(str(anom_file))

        # Failures CSV
        if failures is not None and not failures.empty:
            fail_file = self.output_dir / f"failures_{file_name.replace('.csv', '')}_{timestamp}.csv"
            failures.to_csv(fail_file, index=False)
            csv_files.append(str(fail_file))

        return csv_files

    def cleanup_old_reports(self, days: int = 7) -> int:
        """Clean up old reports older than specified days
        
        Args:
            days: Days to keep reports
            
        Returns:
            Number of reports deleted
        """
        from datetime import datetime, timedelta
        import os

        cutoff_time = datetime.now() - timedelta(days=days)
        deleted_count = 0

        for file in self.output_dir.glob('*'):
            if file.is_file():
                file_time = datetime.fromtimestamp(file.stat().st_mtime)
                if file_time < cutoff_time:
                    file.unlink()
                    deleted_count += 1

        return deleted_count
