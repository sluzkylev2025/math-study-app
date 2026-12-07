# 🧮 Math Study App

**Math Study** is a desktop math practice app built for the **Congressional App Challenge**. It helps students practice a wide range of math topics at their own pace, with instant feedback and progress that stays on their own device.

## 🎯 About the Project

The app offers practice questions across **10 topics** and **3 difficulty levels**. All questions live in a local database (`math_database.json`), and your progress is saved locally, so you can always come back and focus on the topics you find hardest.

**Key features:**
- 📚 **300 questions** across 10 topics and 3 difficulty levels.
- 🎯 **Personalized practice** based on your previous mistakes.
- 🔁 **Review mode** to retry questions you missed.
- 📈 **Progress dashboard** with per-topic accuracy.
- 📉 **Built-in function grapher** for expressions like `x^2` or `sin(x)`.
- ⏱️ **Quiz timer** and a standalone stopwatch.
- 💾 **Local progress saving** — no account, no tracking.
- 📴 **Works fully offline**, no sign-up required.

## 🛠️ Tech Stack

- **Language:** Python 3
- **GUI:** Tkinter (standard library)
- **Data:** JSON
- **Modules used:** `tkinter`, `json`, `os`, `random`, `re`, `math`, `time`

No third-party packages are required.

## 🚀 How to Run

1. Make sure **Python 3** is installed on your computer.
2. Download or clone this repository.
3. Make sure `studyapp.py` and `math_database.json` are in the **same folder**.
4. Open a terminal in that folder and run:

   ```bash
   python studyapp.py
