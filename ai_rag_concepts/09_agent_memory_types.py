"""
Simple Agent Memory Types Example
Demonstrates three core memory structures in one place:
- Full conversation buffer
- Sliding-window recent turns
- Structured fact/entity memory
Run: python ai_rag_concepts/09_agent_memory_types.py
"""


class AgentMemory:
    def __init__(self, window_size: int = 2):
        self.window_size = window_size
        self.buffer: list[dict] = []
        self.facts: dict[str, str] = {}

    def add_turn(self, role: str, message: str) -> None:
        self.buffer.append({"role": role, "message": message})
        low = message.lower()
        if "my name is " in low:
            name = message.split("my name is ", 1)[1].strip(" .!")
            self.facts["user_name"] = name
        if "i prefer " in low:
            pref = message.split("i prefer ", 1)[1].strip(" .!")
            self.facts["preference"] = pref

    def recent_window(self) -> list[dict]:
        return self.buffer[-self.window_size :]


if __name__ == "__main__":
    mem = AgentMemory(window_size=2)
    mem.add_turn("user", "Hi, my name is Karthik.")
    mem.add_turn("assistant", "Nice to meet you, Karthik!")
    mem.add_turn("user", "I prefer concise Python examples.")
    mem.add_turn("assistant", "Got it—short and runnable examples.")

    print("All buffer turns:", len(mem.buffer))
    print("Sliding window (last 2):", mem.recent_window())
    print("Extracted facts:", mem.facts)
