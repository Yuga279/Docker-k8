"""
Simple Sliding Window Chunking Example
Uses a small step size relative to window size to create dense overlapping
windows so key phrases near edges appear in multiple candidates.
Run: python chunking_strategies/06_sliding_window_chunking.py
"""

TEXT = "one two three four five six seven eight nine ten eleven twelve"


def sliding_window_chunks(text: str, window_size: int = 5, step_size: int = 2) -> list[dict]:
    words = text.split()
    windows = []
    idx = 0
    for i in range(0, len(words), step_size):
        win = words[i : i + window_size]
        if not win:
            break
        windows.append({
            "window_id": f"win_{idx}",
            "range": f"{i}..{i + len(win) - 1}",
            "text": " ".join(win),
        })
        idx += 1
        if i + window_size >= len(words):
            break
    return windows


if __name__ == "__main__":
    for w in sliding_window_chunks(TEXT, window_size=5, step_size=2):
        print(w)
