#!/usr/bin/env python3
"""
Smart Content Generator - AI-powered content creation CLI tool
Powered by Xiaomi MIMO API
"""

import os
import sys
import argparse
from pathlib import Path
from typing import Optional, List
from datetime import datetime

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

console = Console()

# Initialize MIMO API client
client = OpenAI(
    api_key=os.getenv("XIAOMI_API_KEY"),
    base_url=os.getenv("XIAOMI_BASE_URL", "https://api.xiaomimimo.com/v1")
)

MODEL = os.getenv("XIAOMI_MODEL", "xiaomi/mimo-v2-pro")

def generate_content(title: str, outline: List[str], tone: str = "casual", language: str = "en") -> str:
    outline_text = "\n".join([f"- {item}" for item in outline])
    prompts = {
        "en": f"Write a comprehensive article with the following details:\n\nTitle: {title}\n\nOutline:\n{outline_text}\n\nRequirements:\n- Write in {tone} tone\n- Include introduction and conclusion\n- Each section should be detailed and informative\n- Use clear headings (## for sections)\n- Add examples where appropriate\n- Aim for 1000-1500 words\n- Write in English\n\nFormat the output in Markdown.",
        "id": f"Tulis artikel lengkap dengan detail berikut:\n\nJudul: {title}\n\nOutline:\n{outline_text}\n\nPersyaratan:\n- Tulis dengan gaya {tone}\n- Sertakan pendahuluan dan kesimpulan\n- Setiap bagian harus detail dan informatif\n- Gunakan heading yang jelas (## untuk bagian)\n- Tambahkan contoh jika sesuai\n- Target 1000-1500 kata\n- Tulis dalam Bahasa Indonesia\n\nFormat output dalam Markdown."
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
    prompt = f"Based on this article, generate SEO metadata:\n\nTitle: {title}\n\nContent preview:\n{content[:500]}...\n\nGenerate:\n1. Meta description (150-160 characters)\n2. 5 relevant keywords\n3. Estimated reading time\n\nFormat as JSON."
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
        meta_text = response.choices[0].message.content
        word_count = len(content.split())
        reading_time = max(1, word_count // 200)
        return {
            "description": meta_text[:160] if len(meta_text) > 160 else meta_text,
            "word_count": word_count,
            "reading_time": reading_time
        }
    except Exception as e:
        word_count = len(content.split())
        return {
            "description": f"Article about {title}",
            "word_count": word_count,
            "reading_time": max(1, word_count // 200)
        }

def save_markdown(content: str, filename: str, metadata: dict):
    frontmatter = f"---\ntitle: {metadata.get('title', 'Untitled')}\ndate: {datetime.now().strftime('%Y-%m-%d')}\ndescription: {metadata.get('description', '').replace(chr(10), ' ')}\nword_count: {metadata.get('word_count', 0)}\nreading_time: {metadata.get('reading_time', 0)} min\ngenerated_by: Smart Content Generator (Xiaomi MIMO)\n---\n\n"
    with open(filename, 'w', encoding='utf-8') as f:
        f.write(frontmatter + content)

def save_html(content: str, filename: str, metadata: dict):
    html_content = markdown.markdown(content, extensions=['extra', 'codehilite'])
    html_template = f"<!DOCTYPE html>\n<html lang=\"en\">\n<head>\n<meta charset=\"UTF-8\">\n<meta name=\"viewport\" content=\"width=device-width, initial-scale=1.0\">\n<meta name=\"description\" content=\"{metadata.get('description', '').replace(chr(10), ' ')}\">\n<title>{metadata.get('title', 'Article')}</title>\n<style>\nbody {{ font-family: sans-serif; line-height: 1.6; max-width: 800px; margin: 0 auto; padding: 20px; color: #333; }}\n.meta {{ color: #7f8c8d; font-size: 0.9em; margin-bottom: 30px; padding-bottom: 10px; border-bottom: 1px solid #ecf0f1; }}\n</style>\n</head>\n<body>\n<div class=\"meta\"><strong>Generated:</strong> {datetime.now().strftime('%Y-%m-%d %H:%M')} | <strong>Reading time:</strong> ~{metadata.get('reading_time', 0)} min</div>\n{html_content}\n</body>\n</html>"
    with open(filename, 'w', encoding='utf-8') as f:
        f.write(html_template)

def main():
    parser = argparse.ArgumentParser(description="Smart Content Generator")
    subparsers = parser.add_subparsers(dest="command", help="Command to run")
    
    create_parser = subparsers.add_parser("create", help="Create an article")
    create_parser.add_argument("title", help="Article title")
    create_parser.add_argument("--tone", default="casual", help="Writing tone")
    create_parser.add_argument("--language", default="en", help="Language: en or id")
    create_parser.add_argument("--output", default="markdown", help="Output format: markdown, html, all")
    create_parser.add_argument("--dir", default="./output", help="Output directory")
    
    info_parser = subparsers.add_parser("info", help="Show API info")
    
    args = parser.parse_args()
    
    if args.command == "info":
        table = Table(title="Configuration", show_header=True)
        table.add_column("Setting", style="cyan")
        table.add_column("Value", style="green")
        table.add_row("API Base URL", os.getenv("XIAOMI_BASE_URL", "Not set"))
        table.add_row("Model", MODEL)
        table.add_row("API Key", "***" + os.getenv("XIAOMI_API_KEY", "")[-8:] if os.getenv("XIAOMI_API_KEY") else "Not set")
        console.print(table)
        return
        
    if args.command == "create":
        console.print(Panel.fit("[bold cyan]Smart Content Generator[/bold cyan]\n[dim]Powered by Xiaomi MIMO API[/dim]", border_style="cyan"))
        console.print(f"\n[bold]Title:[/bold] {args.title}")
        console.print(f"[bold]Language:[/bold] {args.language}\n")
        
        console.print("[yellow]Enter outline (one point per line, empty line to finish):[/yellow]")
        outline = []
        while True:
            line = input("> ").strip()
            if not line:
                break
            outline.append(line)
            
        if not outline:
            console.print("[red]Error: Outline cannot be empty[/red]")
            return
            
        with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), console=console) as progress:
            task = progress.add_task("[cyan]Generating article...", total=None)
            content = generate_content(args.title, outline, args.tone, args.language)
            progress.update(task, completed=True)
            
        with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), console=console) as progress:
            task = progress.add_task("[cyan]Generating metadata...", total=None)
            metadata = generate_meta(content, args.title)
            metadata['title'] = args.title
            progress.update(task, completed=True)
            
        Path(args.dir).mkdir(parents=True, exist_ok=True)
        safe_title = "".join(c if c.isalnum() or c in (' ', '-', '_') else '' for c in args.title).replace(' ', '-').lower()[:50]
        base_filename = f"{safe_title}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        if args.output in ["markdown", "all"]:
            save_markdown(content, f"{args.dir}/{base_filename}.md", metadata)
            console.print(f"[green]✓[/green] Saved Markdown")
            
        if args.output in ["html", "all"]:
            save_html(content, f"{args.dir}/{base_filename}.html", metadata)
            console.print(f"[green]✓[/green] Saved HTML")
            
        console.print("\n" + "="*60)
        table = Table(show_header=False, box=None)
        table.add_row("[bold]Title[/bold]", args.title)
        table.add_row("[bold]Word Count[/bold]", str(metadata['word_count']))
        console.print(table)
        console.print("="*60 + "\n")

if __name__ == "__main__":
    main()
