import markdown
from markdown.extensions import fenced_code, tables, nl2br

def markdown_to_html(md_text: str) -> str:
    """
    Convert markdown to HTML
    
    Extensions:
      - fenced_code: ```code blocks```
      - tables: | table | support |
      - nl2br: newline to <br>
    """
    html = markdown.markdown(
        md_text,
        extensions=[
            'fenced_code',
            'tables',
            'nl2br'
        ]
    )
    
    return html

def extract_title_from_markdown(md_text: str) -> str:
    """
    Extract first # heading as title
    Falls back to first line if no heading
    """
    lines = md_text.split('\n')
    
    for line in lines:
        if line.startswith('# '):
            return line[2:].strip()
    
    # Fallback: first line (truncated)
    return lines[0][:100] if lines else "Untitled"