"""
Simple Memory-Augmented Agent Pattern Example
Combines session working memory with persistent user/episodic memory
so past preferences and outcomes carry across sessions.
Run: python agentic_ai_patterns/09_memory_augmented_agent.py
"""


class MemoryAugmentedAgent:
    def __init__(self):
        self.long_term_facts: dict[str, str] = {}
        self.episodic_log: list[str] = []
        self.session_messages: list[dict] = []

    def remember_fact(self, key: str, value: str) -> None:
        self.long_term_facts[key] = value

    def record_episode(self, summary: str) -> None:
        self.episodic_log.append(summary)

    def chat(self, user_msg: str) -> str:
        self.session_messages.append({"role": "user", "content": user_msg})
        lang = self.long_term_facts.get("language", "Python")
        past_ctx = f" (Prior note: {self.episodic_log[-1]})" if self.episodic_log else ""
        reply = f"[{lang} Agent]{past_ctx} Handled: '{user_msg}'"
        self.session_messages.append({"role": "assistant", "content": reply})
        return reply


if __name__ == "__main__":
    bot = MemoryAugmentedAgent()
    bot.remember_fact("language", "TypeScript")
    bot.record_episode("User prefers strict typing and small functions.")
    print(bot.chat("Show how to validate an email address"))
