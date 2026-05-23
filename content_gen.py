#!/usr/bin/env python3
"""
Smart Content Generator - AI-powered content creation CLI tool
Powered by Xiaomi MIMO API
"""

import os
import sys
from pathlib import Path
from typing import Optional, List
from datetime import datetime

import typer
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.panel import Panel
from rich.markdown import Markdown
from rich.table import Table
from openai import OpenAI
from dotenv import load_dotenv
import markdown
import pdfkit

# Load environment variables
load_dotenv()

app = typer.Typer(help="Smart Content Generator - AI-powered content creation tool")
console = Console()

# Initialize MIMO API client
client = OpenAI(
    api_key=os.getenv("XIAOMI_API_KEY"),
    base_url=os.getenv("XIAOMI_BASE_URL", "https://api.xiaomimimo.com/v1")
)

MODEL = os.getenv("XIAOMI_MODEL", "xiaomi/mimo-v2-pro")


def generate_content(title: str, outline: List[str], tone: str = "casual", language: str = "en") -> str:
    """Generate article content using MIMO API"""
    
    outline_text = "\n".join([f"- {item}" for item in outline])
    
    prompts = {
        "en": f"""Write a comprehensive article with the following details:

Title: {title}

Outline:
{outline_text}

Requirements:
- Write in {tone} tone
- Include introduction and conclusion
- Each section should be detailed and informative
- Use clear headings (## for sections)
- Add examples where appropriate
- Aim for 1000-1500 words
- Write in English

Format the output in Markdown.""",
        "id": f"""Tulis artikel lengkap dengan detail berikut:

Judul: {title}

Outline:
{outline_text}

Persyaratan:
- Tulis dengan gaya {tone}
- Sertakan pendahuluan dan kesimpulan
- Setiap bagian harus detail dan informatif
- Gunakan heading yang jelas (## untuk bagian)
- Tambahkan contoh jika sesuai
- Target 1000-1500 kata
- Tulis dalam Bahasa Indonesia

Format output dalam Markdown."""
    }
    
    prompt = prompts.get(language, prompts["en"])
    
    try:
        response = client.chat.completions.create(
            model=MODEL,
            messages=[
                {"role": "system", "content": "You are a professional content writer who creates high-quality, engaging articles."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.7,
            max_tokens=3000
        )
        
        return response.choices[0].message.content
    except Exception as e:
        console.print(f"[red]Error generating content: {e}[/red]")
        sys.exit(1)


def generate_meta(content: str, title: str) -> dict:
    """Generate SEO metadata using MIMO API"""
    
    prompt = f"""Based on this article, generate SEO metadata:

Title: {title}

Content preview:
{content[:500]}...

Generate:
1. Meta description (150-160 characters)
2. 5 relevant keywords
3. Estimated reading time

Format as JSON."""
    
    try:
        response = client.chat.completions.create(
            model=MODEL,
            messages=[
                {"role": "system", "content": "You are an SEO expert."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.5,
            max_tokens=300
        )
        
        # Parse response (simplified)
        meta_text = response.choices[0].message.content
        
        # Extract word count and reading time
        word_count = len(content.split())
        reading_time = max(1, word_count // 200)  # ~200 words per minute
        
        return {
            "description": meta_text[:160] if len(meta_text) > 160 else meta_text,
            "word_count": word_count,
            "reading_time": reading_time
        }
    except Exception as e:
        console.print(f"[yellow]Warning: Could not generate metadata: {e}[/yellow]")
        word_count = len(content.split())
        return {
            "description": f"Article about {title}",
            "word_count": word_count,
            "reading_time": max(1, word_count // 200)
        }


def save_markdown(content: str, filename: str, metadata: dict):
    """Save content as Markdown file with frontmatter"""
    
    frontmatter = f"""---
title: {metadata.get('title', 'Untitled')}
date: {datetime.now().strftime('%Y-%m-%d')}
description: {metadata.get('description', '')}
word_count: {metadata.get('word_count', 0)}
reading_time: {metadata.get('reading_time', 0)} min
generated_by: Smart Content Generator (Xiaomi MIMO)
---

"""
    
    full_content = frontmatter + content
    
    with open(filename, 'w', encoding='utf-8') as f:
        f.write(full_content)


def save_html(content: str, filename: str, metadata: dict):
    """Convert Markdown to HTML and save"""
    
    html_content = markdown.markdown(content, extensions=['extra', 'codehilite'])
    
    html_template = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta name="description" content="{metadata.get('description', '')}">
    <title>{metadata.get('title', 'Article')}</title>
    <style>
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, sans-serif;
            line-height: 1.6;
            max-width: 800px;
            margin: 0 auto;
            padding: 20px;
            color: #333;
        }}
        h1, h2, h3 {{ color: #2c3e50; }}
        code {{
            background: #f4f4f4;
            padding: 2px 6px;
            border-radius: 3px;
        }}
        pre {{
            background: #f4f4f4;
            padding: 15px;
            border-radius: 5px;
            overflow-x: auto;
        }}
        .meta {{
            color: #7f8c8d;
            font-size: 0.9em;
            margin-bottom: 30px;
            padding-bottom: 10px;
            border-bottom: 1px solid #ecf0f1;
        }}
    </style>
</head>
<body>
    <div class="meta">
        <strong>Generated:</strong> {datetime.now().strftime('%Y-%m-%d %H:%M')} | 
        <strong>Reading time:</strong> ~{metadata.get('reading_time', 0)} min | 
        <strong>Words:</strong> {metadata.get('word_count', 0)}
    </div>
    {html_content}
    <hr>
    <p style="color: #95a5a6; font-size: 0.85em; text-align: center;">
        Generated by Smart Content Generator powered by Xiaomi MIMO API
    </p>
</body>
</html>"""
    
    with open(filename, 'w', encoding='utf-8') as f:
        f.write(html_template)


def save_pdf(html_filename: str, pdf_filename: str):
    """Convert HTML to PDF"""
    try:
        pdfkit.from_file(html_filename, pdf_filename)
    except Exception as e:
        console.print(f"[yellow]Warning: Could not generate PDF: {e}[/yellow]")
        console.print("[yellow]Install wkhtmltopdf for PDF support: sudo apt-get install wkhtmltopdf[/yellow]")


@app.command()
def create(
    title: str = typer.Argument(..., help="Article title"),
    tone: str = typer.Option("casual", help="Writing tone: casual, formal, technical"),
    language: str = typer.Option("en", help="Language: en (English) or id (Indonesian)"),
    output: str = typer.Option("markdown", help="Output format: markdown, html, pdf, all"),
    output_dir: str = typer.Option("./output", help="Output directory")
):
    """Create a new article from outline"""
    
    console.print(Panel.fit(
        "[bold cyan]Smart Content Generator[/bold cyan]\n"
        "[dim]Powered by Xiaomi MIMO API[/dim]",
        border_style="cyan"
    ))
    
    # Get outline from user
    console.print(f"\n[bold]Title:[/bold] {title}")
    console.print(f"[bold]Tone:[/bold] {tone}")
    console.print(f"[bold]Language:[/bold] {language}\n")
    
    console.print("[yellow]Enter outline (one point per line, empty line to finish):[/yellow]")
    
    outline = []
    while True:
        line = input("> ").strip()
        if not line:
            break
        outline.append(line)
    
    if not outline:
        console.print("[red]Error: Outline cannot be empty[/red]")
        sys.exit(1)
    
    console.print(f"\n[green]✓[/green] Outline received ({len(outline)} points)")
    
    # Generate content
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console
    ) as progress:
        task = progress.add_task("[cyan]Generating article...", total=None)
        content = generate_content(title, outline, tone, language)
        progress.update(task, completed=True)
    
    console.print("[green]✓[/green] Article generated")
    
    # Generate metadata
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console
    ) as progress:
        task = progress.add_task("[cyan]Generating metadata...", total=None)
        metadata = generate_meta(content, title)
        metadata['title'] = title
        progress.update(task, completed=True)
    
    console.print("[green]✓[/green] Metadata generated")
    
    # Create output directory
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    
    # Generate filename
    safe_title = "".join(c if c.isalnum() or c in (' ', '-', '_') else '' for c in title)
    safe_title = safe_title.replace(' ', '-').lower()[:50]
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    base_filename = f"{safe_title}_{timestamp}"
    
    # Save files
    saved_files = []
    
    if output in ["markdown", "all"]:
        md_file = f"{output_dir}/{base_filename}.md"
        save_markdown(content, md_file, metadata)
        saved_files.append(md_file)
        console.print(f"[green]✓[/green] Saved: {md_file}")
    
    if output in ["html", "pdf", "all"]:
        html_file = f"{output_dir}/{base_filename}.html"
        save_html(content, html_file, metadata)
        saved_files.append(html_file)
        console.print(f"[green]✓[/green] Saved: {html_file}")
    
    if output in ["pdf", "all"]:
        pdf_file = f"{output_dir}/{base_filename}.pdf"
        save_pdf(html_file if 'html_file' in locals() else None, pdf_file)
        if Path(pdf_file).exists():
            saved_files.append(pdf_file)
            console.print(f"[green]✓[/green] Saved: {pdf_file}")
    
    # Show summary
    console.print("\n" + "="*60)
    
    table = Table(show_header=False, box=None)
    table.add_row("[bold]Title[/bold]", title)
    table.add_row("[bold]Word Count[/bold]", str(metadata['word_count']))
    table.add_row("[bold]Reading Time[/bold]", f"~{metadata['reading_time']} minutes")
    table.add_row("[bold]Files Generated[/bold]", str(len(saved_files)))
    
    console.print(table)
    console.print("="*60 + "\n")
    
    # Preview content
    if typer.confirm("\nPreview content?", default=False):
        console.print("\n" + "="*60)
        md = Markdown(content[:500] + "..." if len(content) > 500 else content)
        console.print(md)
        console.print("="*60 + "\n")


@app.command()
def info():
    """Show API and model information"""
    
    table = Table(title="Configuration", show_header=True)
    table.add_column("Setting", style="cyan")
    table.add_column("Value", style="green")
    
    table.add_row("API Base URL", os.getenv("XIAOMI_BASE_URL", "Not set"))
    table.add_row("Model", MODEL)
    table.add_row("API Key", "***" + os.getenv("XIAOMI_API_KEY", "")[-8:] if os.getenv("XIAOMI_API_KEY") else "Not set")
    
    console.print(table)


if __name__ == "__main__":
    app()
