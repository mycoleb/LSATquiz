import json
import re
from ebooklib import epub, ITEM_DOCUMENT
from bs4 import BeautifulSoup

def build_lsat_cache(epub_path):
    book = epub.read_epub(epub_path)
    questions = []
    
    # The specific classes identified by your diagnostic
    target_classes = {'class-0-882', 'class-0-2485'}
    
    for item in book.get_items_of_type(ITEM_DOCUMENT):
        # We only care about the files identified in your diagnostic
        if item.get_name() not in ['xhtml/xhtml-0-9.xhtml', 'xhtml/xhtml-0-10.xhtml']:
            continue
            
        soup = BeautifulSoup(item.get_content().decode('utf-8'), 'html.parser')
        
        # 1. MARKER INJECTION: Wrap the specific bold numbers and 'Answer:' labels
        for tag in soup.find_all(True):
            t_classes = set(tag.get('class', []))
            
            # Check if this tag is one of our bold question numbers
            if t_classes.intersection(target_classes):
                text = tag.get_text().strip()
                if re.match(r'^\d+\.?$', text):
                    tag.replace_with(f" [[Q_START]]{text.replace('.','')}[[Q_END]] ")
            
            # Check for the bold 'Answer:' label
            # (Assuming 'Answer:' uses one of the other bold classes from your list)
            if 'Answer:' in tag.get_text():
                # We'll wrap 'Answer:' specifically if it's visually bold
                style = tag.get('style', '').lower()
                if tag.name in ['b', 'strong'] or 'bold' in style:
                    tag.insert_before("[[ANS_START]]")
                    tag.insert_after("[[ANS_END]]")

        # 2. FLATTEN & CLEAN
        raw_text = soup.get_text(separator=" ")
        raw_text = re.sub(r'\s+', ' ', raw_text) # Collapse whitespace

        # 3. SPLIT BY [[Q_START]]
        q_blocks = re.split(r'\[\[Q_START\]\](\d+)\[\[Q_END\]\]', raw_text)

        for i in range(1, len(q_blocks), 2):
            q_id = q_blocks[i]
            content = q_blocks[i+1]

            # 4. PARSE ANSWER & EXPLANATION
            # Format: [[ANS_START]]Answer:[[ANS_END]] B - [Explanation]
            ans_match = re.search(r'\[\[ANS_START\]\].*?\[\[ANS_END\]\]\s*([A-E])\s*-\s*(.*)', content)
            
            correct_answer = ""
            explanation = ""
            if ans_match:
                correct_answer = ans_match.group(1)
                explanation = ans_match.group(2).strip()
                # Remove answer block from main text
                content = content.split('[[ANS_START]]')[0]

            # 5. SPLIT OPTIONS AT "A)"
            # Capture everything from the start of the block to "A)" as the stimulus/stem
            parts = re.split(r'\s+([A-E]\))', content)
            stimulus_stem = parts[0].strip()
            
            options = []
            for j in range(1, len(parts), 2):
                if j+1 < len(parts):
                    options.append(f"{parts[j]} {parts[j+1].strip()}")

            questions.append({
                "id": int(q_id),
                "question": stimulus_stem,
                "options": options,
                "answer": correct_answer,
                "explanation": explanation
            })

    return questions

# EXECUTION
try:
    final_cache = build_lsat_cache('30-Day LSAT Miracle -- Merrill Edgar Rotich.epub')
    with open('lsat_cache.json', 'w', encoding='utf-8') as f:
        json.dump(final_cache, f, indent=4)
    print(f"Successfully cached {len(final_cache)} questions into lsat_cache.json")
except Exception as e:
    print(f"Error: {e}")