import json
import re
from ebooklib import epub, ITEM_DOCUMENT
from bs4 import BeautifulSoup

def is_bold(tag):
    """Checks if a tag is visually bold based on tag name or CSS styles."""
    if tag.name in ['b', 'strong', 'h1', 'h2', 'h3']:
        return True
    style = tag.get('style', '').lower()
    if 'bold' in style or 'font-weight:700' in style or 'font-weight:bold' in style:
        return True
    # Check for common Epub class-based bolding if necessary
    return False

def build_lsat_cache(epub_path):
    book = epub.read_epub(epub_path)
    questions = []
    full_html = ""
    for item in book.get_items_of_type(ITEM_DOCUMENT):
        full_html += item.get_content().decode('utf-8')
    
    soup = BeautifulSoup(full_html, 'html.parser')

    # STEP 1: Wrap EVERYTHING that looks bold in a standard marker
    for tag in soup.find_all(True):  # Scan every tag
        if is_bold(tag):
            # Only wrap the inner-most bold tag to avoid triple-nesting
            if not tag.find(is_bold): 
                content = tag.get_text().strip()
                if content:
                    tag.replace_with(f" [[V_BOLD]]{content}[[V_END]] ")

    # STEP 2: Flatten to text
    raw_text = soup.get_text(separator=" ")
    # Clean up double spaces created by the separator
    raw_text = re.sub(r'\s+', ' ', raw_text)

    # STEP 3: Split by the "Bold Number + Bold Period" pattern
    # Matches: [[V_BOLD]]1[[V_END]] [[V_BOLD]].[[V_END]] 
    # OR [[V_BOLD]]1.[[V_END]]
    q_pattern = r'\[\[V_BOLD\]\](\d+)\.?\[\[V_END\]\](?:\s*\[\[V_BOLD\]\]\.\[\[V_END\]\])?'
    q_blocks = re.split(q_pattern, raw_text)

    for i in range(1, len(q_blocks), 2):
        q_id = q_blocks[i]
        block_content = q_blocks[i+1]

        # STEP 4: Isolate Answer and Explanation
        # Looking for Bold "Answer:" + Bold "Letter"
        ans_pattern = r'\[\[V_BOLD\]\]Answer:\[\[V_END\]\]\s*\[\[V_BOLD\]\]([A-E])\[\[V_END\]\]\s*-\s*(.*)'
        ans_match = re.search(ans_pattern, block_content, re.IGNORECASE)

        correct_answer = ""
        explanation = ""
        body_text = block_content

        if ans_match:
            correct_answer = ans_match.group(1)
            explanation = ans_match.group(2).strip()
            body_text = re.split(r'\[\[V_BOLD\]\]Answer:', block_content, flags=re.IGNORECASE)[0]

        # STEP 5: Clean the markers and split options at "A)"
        clean_body = body_text.replace("[[V_BOLD]]", "").replace("[[V_END]]", "").strip()
        
        # Split options A) through E)
        parts = re.split(r'\s+([A-E]\))', clean_body)
        stimulus_stem = parts[0].strip()
        
        options = []
        for j in range(1, len(parts), 2):
            if j+1 < len(parts):
                # Clean up any trailing "Answer:" if the split missed it
                opt_text = parts[j+1].split('Answer:')[0].strip()
                options.append(f"{parts[j]} {opt_text}")

        questions.append({
            "id": int(q_id),
            "question": stimulus_stem,
            "options": options,
            "answer": correct_answer,
            "explanation": explanation
        })

    return questions

# RUN IT
try:
    final_cache = build_lsat_cache('30-Day LSAT Miracle -- Merrill Edgar Rotich.epub')
    with open('lsat_cache.json', 'w', encoding='utf-8') as f:
        json.dump(final_cache, f, indent=4)
    print(f"Captured {len(final_cache)} questions.")
except Exception as e:
    print(f"Error: {e}")