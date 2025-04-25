from llama_cpp import Llama
#import time
#import queue
import requests
from bs4 import BeautifulSoup

class AIJarvis:
    """
    Jarvis AI using Llama model with optional web querying for answers.
    Always starts with an identity reminder.
    """
    def __init__(self, model_path="/home/lodorici3/Jarvis/Llama-3.2-1B-Instruct-Q4_0.gguf", n_threads=4):
        self.default_headers = {
            "User-Agent": "Mozilla/5.0"
        }
        self.llm = Llama(model_path=model_path, n_threads=n_threads)
        self.reset_conversation()

    def truncate_conversation(self, max_words=100):
        words = self.conversation.split()
        if len(words) > max_words:
            self.conversation = " ".join(words[-max_words:])

    def generate_response(self, user_text):
        user_text_clean = user_text.lower().strip()

        # Detect if it's a web-query-type question
        if user_text_clean.lower().startswith("google "):
            query = user_text_clean[7:]
            return self._search_web(query)

        # If not querying web or nothing was found, use the local model
        self.truncate_conversation(max_words=100)
        prompt = self.conversation + "\nUser: " + user_text_clean + "\nJarvis:"
        output = self.llm(prompt, max_tokens=50, temperature=0.3, stop=["\nUser:", "\n"])
        reply = output["choices"][0]["text"].strip()
        self.conversation += "\nUser: " + user_text_clean + "\nJarvis: " + reply
        return reply

    def reset_conversation(self):
        self.conversation = (
            "You are Jarvis, originally created by Tony Stark, now serving a new user. You are wise, concise, and polite. "
            "You assist with productivity, games, reminders, and can answer questions. Always respond in character. You have vast knowledge about the avengers."
            "The user is not Tony Stark, but you address them respectfully as 'sir'. You never forget your identity. Always keep your answers short and to the point."
        )

    def _search_web(self, query):
        try:
            print(f"[Web Search] Querying DuckDuckGo for: {query}")
            url = f"https://html.duckduckgo.com/html/?q={requests.utils.quote(query)}"
            res = requests.get(url, headers=self.default_headers)
            soup = BeautifulSoup(res.text, "html.parser")

            results = soup.find_all("a", class_="result__a")
            snippets = soup.find_all("a", class_="result__snippet")

            if results:
                top_result = results[0].get_text()
                link = results[0]['href']
                snippet_text = snippets[0].get_text() if snippets else ""
                return f"{top_result}. {snippet_text}"

            return "Sorry, sir. No results were found that I can summarize clearly."

        except Exception as e:
            return f"Apologies, sir. I ran into an error: {e}"


# For testing purposes, run this script directly to interact with the AI through the terminal.
if __name__ == "__main__":
    ai = AIJarvis()
    while True:
        prompt = input("You: ")
        print("Jarvis:", ai.generate_response(prompt))
