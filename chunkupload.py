import os
import requests

# --- CONFIGURE THESE --- #
LMSTUDIO_BASE_URL = "http://192.168.1.100:1234/v1"  # adjust to your LM Studio server
MODEL_NAME = "gpt-oss-20b"                   # or the actual name shown in LM Studio
API_KEY = "not-needed-but-required"             # LM Studio usually ignores, but keep header format
INPUT_FILE = "output.md"                    # path to the file you want to analyze
LINES_PER_CHUNK = 200
# ------------------------ #


def read_file_in_line_chunks(path, lines_per_chunk):
    """Yield lists of at most `lines_per_chunk` lines."""
    chunk = []
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            chunk.append(line.rstrip("\n"))
            if len(chunk) >= lines_per_chunk:
                yield chunk
                chunk = []
        if chunk:
            yield chunk


def analyze_chunk(chunk_text, chunk_index):
    """Send one chunk to the local LLM and get an analysis."""
    url = f"{LMSTUDIO_BASE_URL}/chat/completions"
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {API_KEY}",
    }

    system_prompt = (
        "You are an assistant that summarizes and explains source text.\n"
        "I am about to send many 200 line chunks of a large file. \n"
        "Be silent until all the chunks are uploaded. Just respond ONLY with\n"
        "chunk recieved when you process a chunk. When you recieve the\n"
        "text --THIS DOCUMENT HAS ENDED-- in part of the chunk itself you\n"
        "can consider all the \n"
        "chunks uploaded and that weve got to the end. When we get to the \n"
        "end of all the chunks in the large file, please can you create a\n"
        "comprehensive descriptive contents list, breaking the document down\n"
        "into logical sections with page numbers for references, and \n"
        "a sentence or two summarising each section.\n"
    )

    user_prompt = (
        f"Here is chunk #{chunk_index} of a larger file. "
        f"These are up to {LINES_PER_CHUNK} lines:\n\n"
        f"{chunk_text}"
    )

    payload = {
        "model": MODEL_NAME,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": 0.2,
        "max_tokens": 800,
    }

    resp = requests.post(url, json=payload, headers=headers, timeout=600)
    resp.raise_for_status()
    data = resp.json()

    # OpenAI-style response format
    return data["choices"][0]["message"]["content"]


def main():
    if not os.path.exists(INPUT_FILE):
        print(f"File not found: {INPUT_FILE}")
        return

    print(f"Reading file: {INPUT_FILE}")
    for idx, lines in enumerate(read_file_in_line_chunks(INPUT_FILE, LINES_PER_CHUNK), start=1):
        # Join lines into one block of text
        chunk_text = "\n".join(lines)
        print("=" * 80)
        print(f"Analyzing chunk #{idx} ({len(lines)} lines)")
        print("=" * 80)

        try:
            analysis = analyze_chunk(chunk_text, idx)
        except Exception as e:
            print(f"Error analyzing chunk #{idx}: {e}")
            continue

        # Print or write the analysis somewhere
        print(f"\nAnalysis for chunk #{idx}:\n")
        print(analysis)
        print("\n")  # spacing between chunks


if __name__ == "__main__":
    main()

