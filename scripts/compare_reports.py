import os
import re
import difflib
import json
from collections import defaultdict

# Define the paths of the extracted text files
files = {
    "jifu": "debug_output.txt",  # Already clean paragraphs from docx
    "yingbin": r"分析\【完整报告1】迎宾大道机场立交节点交通优化改造项目城市树木保护专章(1)_extracted.txt",
    "huadu": r"分析\花都区邝维煜纪念中学附属雅正学校高中学位_extracted.txt",
    "medical": r"分析\附件1.广州南部应急医疗中心项目城市树木保_extracted.txt"
}

def clean_paragraph(p):
    # Remove page markers, extra whitespace, and line numbers
    p = re.sub(r"^P \d+: ", "", p)
    p = re.sub(r"^--- PAGE \d+ ---", "", p)
    p = re.sub(r"\[No text found on this page\]", "", p)
    p = p.strip()
    return p

def read_paragraphs(filepath):
    paragraphs = []
    with open(filepath, "r", encoding="utf-8") as f:
        for line in f:
            line_clean = clean_paragraph(line)
            # Also remove line labels like "P X: " from the start of lines
            line_clean = re.sub(r"^P \d+:\s*", "", line_clean)
            if len(line_clean) > 20: # Only keep paragraphs with > 20 chars
                # Skip headings
                if re.search(r"^[一二三四五六七八九十]+[、\s]", line_clean) or re.search(r"^\d+\.\d+", line_clean):
                    continue
                paragraphs.append(line_clean)
    return paragraphs

def get_similarity(s1, s2):
    return difflib.SequenceMatcher(None, s1, s2).ratio()

def main():
    print("Reading paragraphs from files...")
    all_paragraphs = {}
    for name, path in files.items():
        if os.path.exists(path):
            all_paragraphs[name] = read_paragraphs(path)
            print(f"  {name}: {len(all_paragraphs[name])} paragraphs read.")
        else:
            print(f"  Warning: {path} not found.")

    # We will compare the paragraphs of 'jifu' with other files to find similarities
    # because 'jifu' is a clean docx and represents our target structure.
    base_name = "jifu"
    base_list = all_paragraphs.get(base_name, [])
    
    if not base_list:
        print("Base report paragraphs not found!")
        return

    boilerplate_entries = []
    
    print("\nAligning and comparing paragraphs...")
    for idx, base_p in enumerate(base_list):
        # Skip headings
        if re.search(r"^[一二三四五六七八九十]+[、\s]", base_p) or re.search(r"^\d+\.\d+", base_p):
            continue
            
        matches = {}
        for name, other_list in all_paragraphs.items():
            if name == base_name:
                continue
            
            # Find the best matching paragraph in other list
            best_score = 0.0
            best_match = ""
            # Optimize search space by looking at a window around the index
            # since reports follow a similar outline
            for other_p in other_list:
                score = get_similarity(base_p, other_p)
                if score > best_score:
                    best_score = score
                    best_match = other_p
                    
            if best_score > 0.4:  # At least some similarity
                matches[name] = {"text": best_match, "score": best_score}
                
        # If we have matches with high similarity (>0.7) in at least 2 other reports, it's boilerplate!
        high_matches = {k: v for k, v in matches.items() if v["score"] > 0.7}
        
        if len(high_matches) >= 2:
            # Determine consistency
            scores = [v["score"] for v in high_matches.values()]
            avg_score = sum(scores) / len(scores)
            
            # Find variable slots (differences)
            # We can use difflib to see what changes.
            # For simplicity, let's list the matching texts and label it
            label = "REUSABLE_DIRECT" if avg_score > 0.95 else "REUSABLE_FRAMEWORK"
            
            entry = {
                "base_index": idx,
                "base_text": base_p,
                "label": label,
                "average_similarity": avg_score,
                "matches": {k: v["text"] for k, v in high_matches.items()}
            }
            boilerplate_entries.append(entry)
            
    print(f"\nFound {len(boilerplate_entries)} boilerplate candidates!")
    
    # Save the results to boilerplate_candidates.json
    output_path = r"分析\boilerplate_candidates.json"
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(boilerplate_entries, f, ensure_ascii=False, indent=2)
    print(f"Candidates saved to {output_path}")

    # Let's print some examples in markdown format
    print("\nSample Boilerplate Candidates:")
    for entry in boilerplate_entries[:5]:
        print(f"\n--- Similarity: {entry['average_similarity']:.2f} ({entry['label']}) ---")
        print(f"Base: {entry['base_text'][:150]}...")
        for name, match in entry['matches'].items():
            print(f"  {name}: {match[:100]}...")

if __name__ == "__main__":
    main()
