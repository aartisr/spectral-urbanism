
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from docx import Document
from docx.shared import Inches
import zipfile
from pathlib import Path

def _draw_wrapped_text(canvas_obj, text, x, y, max_width, line_height, font_name="Helvetica", font_size=12):
	canvas_obj.setFont(font_name, font_size)
	words = text.split()
	lines = []
	current = ""
	for word in words:
		candidate = f"{current} {word}".strip()
		if canvas_obj.stringWidth(candidate, font_name, font_size) <= max_width:
			current = candidate
		else:
			if current:
				lines.append(current)
			current = word
	if current:
		lines.append(current)
	for line in lines:
		canvas_obj.drawString(x, y, line)
		y -= line_height
	return y

def generate_pdf(pdf_path, figures=None, summary_text=None, source_lines=None, procurement_lines=None):
	c = canvas.Canvas(str(pdf_path), pagesize=letter)
	width, height = letter
	y = height - 50
	c.setFont("Helvetica-Bold", 16)
	c.drawString(50, y, "Spectral Urbanism Analysis Report")
	y -= 40
	c.setFont("Helvetica", 12)
	if summary_text:
		for line in summary_text.splitlines():
			c.drawString(50, y, line)
			y -= 18
	if source_lines:
		if y < 120:
			c.showPage()
			y = height - 50
		c.setFont("Helvetica-Bold", 13)
		c.drawString(50, y, "Verified Cost Sources")
		y -= 22
		for line in source_lines:
			if y < 80:
				c.showPage()
				y = height - 50
				c.setFont("Helvetica-Bold", 13)
				c.drawString(50, y, "Verified Cost Sources (continued)")
				y -= 22
				y = _draw_wrapped_text(c, line, 50, y, 512, 16)
	if procurement_lines:
		if y < 140:
			c.showPage()
			y = height - 50
		c.setFont("Helvetica-Bold", 13)
		c.drawString(50, y, "Procurement and Budget Interpretation")
		y -= 22
		for line in procurement_lines:
			if y < 80:
				c.showPage()
				y = height - 50
				c.setFont("Helvetica-Bold", 13)
				c.drawString(50, y, "Procurement and Budget Interpretation (continued)")
				y -= 22
			y = _draw_wrapped_text(c, line, 50, y, 512, 16)
	if figures:
		for fig in figures:
			if y < 200:
				c.showPage()
				y = height - 50
			c.drawString(50, y, f"Figure: {fig}")
			y -= 18
			try:
				c.drawImage(str(fig), 50, y-200, width=400, height=200, preserveAspectRatio=True, mask='auto')
				y -= 220
			except Exception:
				c.drawString(50, y, f"[Could not embed {fig}]")
				y -= 18
	c.save()

def generate_docx(docx_path, figures=None, summary_text=None, source_lines=None, procurement_lines=None):
	doc = Document()
	doc.add_heading("Spectral Urbanism Analysis Report", 0)
	if summary_text:
		doc.add_paragraph(summary_text)
	if source_lines:
		doc.add_heading("Verified Cost Sources", level=1)
		for line in source_lines:
			doc.add_paragraph(line)
	if procurement_lines:
		doc.add_heading("Procurement and Budget Interpretation", level=1)
		for line in procurement_lines:
			doc.add_paragraph(line)
	if figures:
		for fig in figures:
			doc.add_paragraph(f"Figure: {fig}")
			try:
				doc.add_picture(str(fig), width=Inches(5))
			except Exception:
				doc.add_paragraph(f"[Could not embed {fig}]")
	doc.save(str(docx_path))

def generate_zip(zip_path, files):
	with zipfile.ZipFile(str(zip_path), 'w') as zf:
		for f in files:
			f = Path(f)
			if f.exists():
				zf.write(str(f), arcname=f.name)


def generate_benchmark_pdf(pdf_path, *, summary_lines=None, strategy_lines=None, city_lines=None, manifest_lines=None, executive_summary=None):
	c = canvas.Canvas(str(pdf_path), pagesize=letter)
	width, height = letter
	y = height - 50
	c.setFont("Helvetica-Bold", 16)
	c.drawString(50, y, "Spectral Urbanism Benchmark Report")
	y -= 34

	if executive_summary:
		c.setFont("Helvetica", 11)
		y = _draw_wrapped_text(c, executive_summary, 50, y, 512, 15, font_size=11)
		y -= 10

	def write_section(title, lines):
		nonlocal y
		if not lines:
			return
		if y < 100:
			c.showPage()
			y = height - 50
		c.setFont("Helvetica-Bold", 13)
		c.drawString(50, y, title)
		y -= 20
		c.setFont("Helvetica", 11)
		for line in lines:
			if y < 70:
				c.showPage()
				y = height - 50
				c.setFont("Helvetica-Bold", 13)
				c.drawString(50, y, f"{title} (continued)")
				y -= 20
				c.setFont("Helvetica", 11)
			y = _draw_wrapped_text(c, line, 50, y, 512, 15, font_size=11)
		y -= 8

	write_section("Summary", summary_lines or [])
	write_section("Strategy Ranking", strategy_lines or [])
	write_section("City Ranking", city_lines or [])
	write_section("Manifest", manifest_lines or [])
	c.save()


def generate_benchmark_docx(docx_path, *, summary_lines=None, strategy_lines=None, city_lines=None, manifest_lines=None, executive_summary=None):
	doc = Document()
	doc.add_heading("Spectral Urbanism Benchmark Report", 0)
	if executive_summary:
		doc.add_paragraph(executive_summary)
	if summary_lines:
		doc.add_heading("Summary", level=1)
		for line in summary_lines:
			doc.add_paragraph(line)
	if strategy_lines:
		doc.add_heading("Strategy Ranking", level=1)
		for line in strategy_lines:
			doc.add_paragraph(line)
	if city_lines:
		doc.add_heading("City Ranking", level=1)
		for line in city_lines:
			doc.add_paragraph(line)
	if manifest_lines:
		doc.add_heading("Manifest", level=1)
		for line in manifest_lines:
			doc.add_paragraph(line)
	doc.save(str(docx_path))
