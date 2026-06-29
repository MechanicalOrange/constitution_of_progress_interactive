#!/usr/bin/env python3
"""
Build script for the Impact Vector: Constitution of Progress blog.

Reads episode data from the local podcast directory and generates
static HTML pages: one per episode, plus index.html and about.html.

Usage:
    python3 build.py
"""

import html
import os
import re
from pathlib import Path

# --- Configuration ---------------------------------------------------------

SITE_DIR = Path(__file__).resolve().parent
EPISODES_SRC = Path("/home/roni/project/podcast_from_text/episodes/impact-vector-constitution-of-progress")
OUTPUT_DIR = SITE_DIR / "episodes"
PODCAST_TITLE = "Impact Vector"
PODCAST_SUBTITLE = "Constitution of Progress"
PODCAST_DESC = (
    "Why progress is not automatic, how it depends on character and "
    "cooperation, and why markets, science, freedom, institutions, and "
    "innovation still matter today."
)
TRANSISTOR_BASE = "https://impact-vector-constitution-of-progress.transistor.fm"
COVER_ART = "assets/cover.jpg"

# --- Helpers ---------------------------------------------------------------

def slugify(title: str) -> str:
    """Convert a title to a URL-safe slug."""
    slug = title.lower().strip()
    slug = re.sub(r"[^\w\s-]", "", slug)
    slug = re.sub(r"[\s_]+", "-", slug)
    slug = re.sub(r"-+", "-", slug)
    return slug.strip("-")

def _format_inline(text: str) -> str:
    """Escape HTML and convert **bold** to <strong>."""
    text = html.escape(text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    return text

def text_to_paragraphs(text: str) -> str:
    """Convert plain text to HTML, escaping special chars.

    Splits on blank lines. Blocks where lines start with "- " become
    <ul> lists. Other blocks become <p> paragraphs with single newlines
    joined into spaces (flowing prose).
    """
    text = text.strip()
    blocks = re.split(r"\n\s*\n", text)
    html_parts = []
    for block in blocks:
        block = block.strip()
        if not block:
            continue
        lines = block.split("\n")
        non_empty_lines = [l for l in lines if l.strip()]
        # A block is a list if the first non-empty line starts with "- "
        is_list = non_empty_lines and non_empty_lines[0].strip().startswith("- ") and len(non_empty_lines) > 1
        if is_list:
            items = []
            current_item = ""
            for line in lines:
                stripped = line.strip()
                if not stripped:
                    continue
                if stripped.startswith("- "):
                    if current_item:
                        items.append(current_item.strip())
                    current_item = stripped[2:].strip()
                else:
                    # Continuation of previous bullet item
                    current_item += " " + stripped
            if current_item:
                items.append(current_item.strip())
            li_parts = [f"          <li>{_format_inline(item)}</li>" for item in items]
            html_parts.append("        <ul>\n" + "\n".join(li_parts) + "\n        </ul>")
        else:
            # Join single newlines into spaces for flowing prose
            block = re.sub(r"\n(?!\s*$)", " ", block)
            block = re.sub(r" +", " ", block)
            html_parts.append(f"        <p>{_format_inline(block)}</p>")
    return "\n".join(html_parts)

def parse_episode_yaml(yaml_path: Path) -> dict:
    """Parse the simple episode.yaml format (key: value pairs)."""
    data = {}
    with open(yaml_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\n")
            # Skip nested blocks (e.g., tts:) and comments
            if line.startswith("  ") or line.strip().startswith("#"):
                continue
            if ":" not in line:
                continue
            key, _, value = line.partition(":")
            key = key.strip()
            value = value.strip()
            # Strip quotes
            if value.startswith('"') and value.endswith('"'):
                value = value[1:-1]
            elif value.startswith("'") and value.endswith("'"):
                value = value[1:-1]
            data[key] = value
    return data

def read_file(path: Path) -> str:
    with open(path, "r", encoding="utf-8") as f:
        return f.read()

# --- Page templates --------------------------------------------------------

NAV_HTML = """
    <nav class="nav">
      <div class="nav-inner">
        <a class="nav-brand" href="../index.html">Impact Vector</a>
        <ul class="nav-links">
          <li><a href="../index.html">Episodes</a></li>
          <li><a href="../about.html">About</a></li>
          <li><a href="{}">Listen on Transistor</a></li>
        </ul>
      </div>
    </nav>
""".strip()

NAV_HTML_HOME = """
    <nav class="nav">
      <div class="nav-inner">
        <a class="nav-brand" href="index.html">Impact Vector</a>
        <ul class="nav-links">
          <li><a href="index.html">Episodes</a></li>
          <li><a href="about.html">About</a></li>
          <li><a href="{}">Transistor</a></li>
        </ul>
      </div>
    </nav>
""".strip()

FOOTER_HTML = """
    <footer class="footer">
      <div class="container">
        <p>&copy; 2026 Alutus LLC &middot; <a href="{}">Listen on Transistor</a></p>
      </div>
    </footer>
""".strip()

def episode_page_html(ep, prev_ep, next_ep) -> str:
    """Generate a full HTML page for one episode."""
    transistor_url = f"{TRANSISTOR_BASE}/episodes/{ep['slug']}"

    # Prev/next navigation
    nav_links = ""
    if prev_ep:
        nav_links += f'''        <a href="{prev_ep["slug"]}.html">
          <span class="nav-label">&larr; Previous</span>
          {html.escape(prev_ep["title"])}
        </a>'''
    if next_ep:
        nav_links += f'''        <a href="{next_ep["slug"]}.html" class="nav-next">
          <span class="nav-label">Next &rarr;</span>
          {html.escape(next_ep["title"])}
        </a>'''

    show_notes_html = text_to_paragraphs(ep["show_notes"])
    script_html = text_to_paragraphs(ep["script"])

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{html.escape(ep["title"])} &middot; Impact Vector</title>
  <meta name="description" content="{html.escape(ep["subtitle"])}">
  <link rel="stylesheet" href="../assets/styles.css">
</head>
<body>
{NAV_HTML.format(transistor_url)}

  <main class="container">
    <article>
      <header class="episode-header">
        <div class="episode-meta">Episode {ep["number"]} &middot; Season 1</div>
        <h1 class="episode-h1">{html.escape(ep["title"])}</h1>
        <p class="episode-tagline">{html.escape(ep["subtitle"])}</p>
        <a class="listen-link" href="{transistor_url}" target="_blank" rel="noopener">
          Listen on Transistor &rarr;
        </a>
      </header>

      <section class="show-notes">
        <div class="show-notes-label">Show Notes</div>
{show_notes_html}
      </section>

      <section class="article-body">
{script_html}
      </section>

      <nav class="episode-nav">
{nav_links}
      </nav>
    </article>
  </main>

{FOOTER_HTML.format(transistor_url)}
</body>
</html>"""

def index_page_html(episodes) -> str:
    """Generate the homepage with hero and episode list."""
    transistor_url = TRANSISTOR_BASE

    list_items = ""
    for ep in episodes:
        list_items += f"""      <li class="episode-item">
        <a class="episode-link" href="episodes/{ep["slug"]}.html">
          <span class="episode-number">{ep["number"]:02d}</span>
          <span class="episode-info">
            <span class="episode-title">{html.escape(ep["title"])}</span>
            <span class="episode-subtitle">{html.escape(ep["subtitle"])}</span>
          </span>
        </a>
      </li>
"""

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Impact Vector &middot; Constitution of Progress</title>
  <meta name="description" content="{html.escape(PODCAST_DESC)}">
  <link rel="stylesheet" href="assets/styles.css">
</head>
<body>
{NAV_HTML_HOME.format(transistor_url)}

  <main>
    <section class="hero container">
      <img class="hero-cover" src="{COVER_ART}" alt="Impact Vector: Constitution of Progress cover art">
      <div class="hero-eyebrow">A Podcast Series</div>
      <h1 class="hero-title">Constitution of Progress</h1>
      <p class="hero-subtitle">{html.escape(PODCAST_DESC)}</p>
      <a class="hero-cta" href="{transistor_url}" target="_blank" rel="noopener">
        Listen on Transistor &rarr;
      </a>
    </section>

    <section class="container">
      <h2 class="section-heading">Episodes</h2>
      <ul class="episode-list">
{list_items}      </ul>
    </section>
  </main>

{FOOTER_HTML.format(transistor_url)}
</body>
</html>"""

def about_page_html(episodes) -> str:
    """Generate the About page with series overview and charter structure."""
    transistor_url = TRANSISTOR_BASE

    # Build the charter structure list with links
    charter_items = ""
    charter_structure = [
        ("", "Opening Manifesto", "Why progress must be defended and renewed", "opening-manifesto"),
        ("", "Preamble", "Heirs of human achievement", "preamble"),
        ("Article I", "The Individual", "Civilization's first institution", "the-individual"),
        ("Article II", "Cooperation", "Trust among strangers", "cooperation"),
        ("Article III", "Prosperity", "Created value and resilience", "prosperity"),
        ("Article IV", "Knowledge", "Shared, tested, and transmitted", "knowledge"),
        ("Article V", "Innovation", "Disciplined optimism", "innovation"),
        ("Article VI", "Freedom", "Ordered liberty under equal law", "freedom"),
        ("", "Final Covenant", "Stewards of a permanent project", "final-covenant"),
        ("", "Constitution of Progress", "The complete charter", "constitution-of-progress"),
    ]
    for label, title, desc, slug in charter_structure:
        if label:
            label_html = label
        else:
            label_html = "&mdash;"
        charter_items += f"""        <li>
          <a href="episodes/{slug}.html">
            <span class="charter-label">{label_html}</span>
            <span class="charter-title">{html.escape(title)}</span>
            <span class="charter-desc">{html.escape(desc)}</span>
          </a>
        </li>
"""

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>About &middot; Impact Vector</title>
  <meta name="description" content="About the Constitution of Progress podcast series.">
  <link rel="stylesheet" href="assets/styles.css">
</head>
<body>
{NAV_HTML_HOME.format(transistor_url)}

  <main class="container">
    <section class="about-hero">
      <h1 class="about-h1">About the Series</h1>
    </section>

    <section class="about-body">
      <p>
        <strong>Impact Vector: Constitution of Progress</strong> is a podcast series about
        why progress is not automatic, how it depends on character and cooperation, and why
        markets, science, freedom, institutions, and innovation still matter today.
      </p>
      <p>
        Each episode focuses on one foundational idea, what breaks when it is neglected,
        and how we can strengthen it for the future. Together, the episodes form a voluntary
        charter for how free societies advance through character, cooperation, and ordered
        liberty.
      </p>
      <p>
        This is not a set of commandments imposed from above. It is an invitation to see
        ourselves as inheritors and as builders, as people willing to be worthy ancestors.
        Progress is not a river that carries us. It is a project we must carry forward.
      </p>

      <h2>The Charter</h2>
      <p>
        The series is structured as a constitution with a preamble, six articles, and a
        final covenant. The capstone episode brings the full charter together as one
        document.
      </p>
      <ul class="charter-list">
{charter_items}      </ul>

      <h2>How to Listen</h2>
      <p>
        Audio episodes are available on
        <a href="{transistor_url}" target="_blank" rel="noopener" style="color: var(--link);">Transistor</a>.
        Full transcripts and show notes for every episode are published here as text,
        so the ideas are accessible whether you listen, read, or both.
      </p>
    </section>
  </main>

{FOOTER_HTML.format(transistor_url)}
</body>
</html>"""

# --- Main build ------------------------------------------------------------

def load_episodes() -> list:
    """Load all episode data from the source directory, ordered by number."""
    episodes = []
    for entry in sorted(EPISODES_SRC.iterdir()):
        if not entry.is_dir():
            continue
        yaml_path = entry / "episode.yaml"
        if not yaml_path.exists():
            continue
        meta = parse_episode_yaml(yaml_path)
        title = meta.get("title", entry.name)
        subtitle = meta.get("subtitle", "")
        number = int(meta.get("episode_number", 0))
        slug = slugify(title)

        show_notes_path = entry / "show_notes.txt"
        script_path = entry / "script.txt"
        show_notes = read_file(show_notes_path) if show_notes_path.exists() else ""
        script = read_file(script_path) if script_path.exists() else ""

        episodes.append({
            "number": number,
            "title": title,
            "subtitle": subtitle,
            "slug": slug,
            "show_notes": show_notes,
            "script": script,
            "dir": entry.name,
        })

    episodes.sort(key=lambda e: e["number"])
    return episodes

def main():
    print("Loading episodes...")
    episodes = load_episodes()
    print(f"  Found {len(episodes)} episodes")

    # Ensure output directory exists
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # Generate episode pages
    for i, ep in enumerate(episodes):
        prev_ep = episodes[i - 1] if i > 0 else None
        next_ep = episodes[i + 1] if i < len(episodes) - 1 else None
        page_html = episode_page_html(ep, prev_ep, next_ep)
        out_path = OUTPUT_DIR / f"{ep['slug']}.html"
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(page_html)
        print(f"  Generated: episodes/{ep['slug']}.html (Ep {ep['number']}: {ep['title']})")

    # Generate index.html
    index_html = index_page_html(episodes)
    with open(SITE_DIR / "index.html", "w", encoding="utf-8") as f:
        f.write(index_html)
    print("  Generated: index.html")

    # Generate about.html
    about_html = about_page_html(episodes)
    with open(SITE_DIR / "about.html", "w", encoding="utf-8") as f:
        f.write(about_html)
    print("  Generated: about.html")

    print(f"\nDone. {len(episodes)} episode pages + index + about generated.")

if __name__ == "__main__":
    main()
