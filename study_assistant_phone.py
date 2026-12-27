"""Study assistant for Android. Runs in Termux with Python and Ollama."""
import json
import subprocess
import threading
import urllib.request
from urllib.parse import quote_plus

MODEL = "llama3.2:1b"  # any model you have downloaded in Ollama
URL = "http://localhost:11434/api/chat"

# The only places the assistant may open. Add your own here.
APPS = {"youtube": "https://www.youtube.com",
        "wikipedia": "https://www.wikipedia.org",
        "drive": "https://drive.google.com"}

HELP = """Commands:
  open <name>       youtube, wikipedia, drive
  search <words>    search the web
  timer <minutes>   study timer
  quiz <file.txt>   quiz from your notes
  exit
Or just type any question."""

history = [{"role": "system",
            "content": "You are a friendly study tutor. Explain simply, "
                       "with short examples."}]


def ask_ai(messages):
    data = json.dumps({"model": MODEL, "messages": messages,
                       "stream": False}).encode()
    request = urllib.request.Request(
        URL, data, {"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=300) as response:
            return json.load(response)["message"]["content"]
    except OSError as error:
        return (f"Could not reach the AI ({error}). Is Ollama running, "
                f"and did you run: ollama pull {MODEL}")


def open_app(name):
    if name not in APPS:
        print("I can only open:", ", ".join(APPS))
        return
    subprocess.run(["termux-open-url", APPS[name]])


def timer(minutes):
    try:
        seconds = float(minutes) * 60
        if not 0 < seconds <= 86400:
            raise ValueError
    except ValueError:
        print("Example: timer 25")
        return
    alarm = threading.Timer(
        seconds, lambda: print("\a\nTime is up! Take a short break."))
    alarm.daemon = True
    alarm.start()
    print(f"Timer started for {minutes} minutes.")


def quiz(path):
    try:
        with open(path.strip('"'), encoding="utf-8") as file:
            notes = file.read()[:6000]
    except (OSError, UnicodeError) as error:
        print("Could not read that file:", error)
        return
    question = ask_ai([{"role": "user", "content":
        "Ask ONE quiz question from these notes. Do not give the answer.\n\n"
        + notes}])
    print("\nQuestion:", question)
    answer = input("Your answer: ")
    print(ask_ai([{"role": "user", "content":
        f"Notes:\n{notes}\n\nQuestion: {question}\nStudent answer: {answer}\n"
        "Say if it is correct and explain briefly."}]))


def main():
    print(HELP)
    while True:
        text = input("\nYou: ").strip()
        command, _, rest = text.partition(" ")
        command = command.lower()
        rest = rest.strip()
        if not text:
            continue
        if command == "exit":
            break
        if command == "open" and rest.lower() in APPS:
            open_app(rest.lower())
        elif command == "search" and rest:
            subprocess.run(["termux-open-url",
                            "https://www.google.com/search?q=" + quote_plus(rest)])
        elif command == "timer":
            timer(rest)
        elif command == "quiz" and rest:
            quiz(rest)
        else:
            history.append({"role": "user", "content": text})
            reply = ask_ai(history)
            history.append({"role": "assistant", "content": reply})
            print("AI:", reply)


if __name__ == "__main__":
    main()
