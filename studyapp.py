import tkinter as tk
from tkinter import messagebox
import json
import os
import random
import re
import math
import time

DATABASE_FILE = "math_database.json"
HISTORY_FILE = "math_progress.json"

TOPICS = [
    "Addition", "Subtraction", "Multiplication", "Division",
    "Fractions", "Decimals", "Percentages", "Geometry",
    "Linear Equations", "Algebra"
]

DIFFICULTIES = ["Easy", "Medium", "Hard"]

quiz = []
current_question = 0
score = 0
quiz_start_time = None
quiz_elapsed_seconds = 0
quiz_timer_job = None
current_topic = TOPICS[0]
current_difficulty = "Easy"
missed_this_quiz = []
mastered_this_review = []
review_mode = False



def load_progress():
    """Load locally saved quiz history; safely start fresh if it is missing or damaged."""
    if not os.path.exists(HISTORY_FILE):
        return {"sessions": [], "missed": []}
    try:
        with open(HISTORY_FILE, "r", encoding="utf-8") as file:
            data = json.load(file)
        if not isinstance(data, dict):
            raise ValueError("Progress file must contain an object")
        data.setdefault("sessions", [])
        data.setdefault("missed", [])
        return data
    except (OSError, json.JSONDecodeError, ValueError):
        return {"sessions": [], "missed": []}


def save_progress():
    """Save progress locally without needing an account or internet connection."""
    try:
        with open(HISTORY_FILE, "w", encoding="utf-8") as file:
            json.dump(progress_data, file, indent=2, ensure_ascii=False)
    except OSError as error:
        messagebox.showwarning("Progress not saved", f"Your quiz finished, but progress could not be saved:\n{error}")


progress_data = load_progress()


def load_database():
    if not os.path.exists(DATABASE_FILE):
        messagebox.showerror("Database missing", f"Could not find {DATABASE_FILE}.\n\nPut math_database.json in the same folder as main.py.")
        return None
    try:
        with open(DATABASE_FILE, "r", encoding="utf-8") as file:
            data = json.load(file)
    except Exception as e:
        messagebox.showerror("Database error", f"Could not read the database:\n\n{e}")
        return None
    for topic in TOPICS:
        if topic not in data:
            messagebox.showerror("Database error", f"Missing topic: {topic}")
            return None
        for difficulty in DIFFICULTIES:
            count = len(data[topic].get(difficulty, []))
            if count != 10:
                messagebox.showerror("Database error", f"{topic} / {difficulty} has {count} questions instead of 10.")
                return None
    return data


database = load_database()


def start_quiz():
    global quiz, current_question, score, quiz_start_time, quiz_elapsed_seconds, quiz_timer_job, current_topic, current_difficulty, missed_this_quiz, review_mode
    if database is None:
        return
    topic = topic_var.get()
    difficulty = difficulty_var.get()
    number = int(question_var.get())
    current_topic = topic
    current_difficulty = difficulty
    review_mode = False
    missed_this_quiz = []
    quiz = random.sample(database[topic][difficulty], min(number, len(database[topic][difficulty])))
    current_question = 0
    score = 0
    quiz_start_time = time.monotonic()
    quiz_elapsed_seconds = 0
    if quiz_timer_job is not None:
        try:
            root.after_cancel(quiz_timer_job)
        except Exception:
            pass
        quiz_timer_job = None
    setup_frame.pack_forget()
    quiz_frame.pack(fill="both", expand=True)
    show_question()
    update_quiz_timer()



def start_review_quiz():
    """Quiz the student on questions they previously missed."""
    global quiz, current_question, score, quiz_start_time, quiz_elapsed_seconds, quiz_timer_job
    global current_topic, current_difficulty, missed_this_quiz, mastered_this_review, review_mode
    if not progress_data.get("missed"):
        messagebox.showinfo("Nothing to review yet", "Finish a quiz and miss a question; it will appear here for practice.")
        return
    quiz = random.sample(progress_data["missed"], min(10, len(progress_data["missed"])))
    current_topic = "Review Mix"
    current_difficulty = "Mixed"
    current_question = 0
    score = 0
    missed_this_quiz = []
    mastered_this_review = []
    review_mode = True
    quiz_start_time = time.monotonic()
    quiz_elapsed_seconds = 0
    if quiz_timer_job is not None:
        try:
            root.after_cancel(quiz_timer_job)
        except Exception:
            pass
        quiz_timer_job = None
    setup_frame.pack_forget()
    quiz_frame.pack(fill="both", expand=True)
    show_question()
    update_quiz_timer()


def start_personalized_practice():
    """Choose the topic with the weakest recent accuracy and start practice."""
    sessions = progress_data.get("sessions", [])
    topic_stats = {}
    for session in sessions:
        topic = session.get("topic")
        if topic in TOPICS and session.get("total", 0) > 0:
            stat = topic_stats.setdefault(topic, [0, 0])
            stat[0] += session.get("score", 0)
            stat[1] += session.get("total", 0)
    if not topic_stats:
        messagebox.showinfo("Let's find your starting point", "You have no saved quiz history yet. Choose any topic and finish a quiz; then Personalized Practice can target the topics you need most.")
        return
    weakest = min(topic_stats, key=lambda topic: topic_stats[topic][0] / topic_stats[topic][1])
    topic_var.set(weakest)
    # Begin a short, supportive practice set on the topic with lowest recorded accuracy.
    difficulty_var.set("Easy")
    question_var.set("10")
    start_quiz()


def open_progress_dashboard():
    """Display saved results and topic accuracy using a lightweight Tkinter chart."""
    window = tk.Toplevel(root)
    window.title("My Learning Progress")
    window.geometry("760x620")
    window.minsize(600, 460)
    tk.Label(window, text="My Learning Progress", font=("Arial", 24, "bold")).pack(pady=(18, 5))
    sessions = progress_data.get("sessions", [])
    total_quizzes = len(sessions)
    total_questions = sum(item.get("total", 0) for item in sessions)
    total_correct = sum(item.get("score", 0) for item in sessions)
    overall = round(total_correct / total_questions * 100) if total_questions else 0
    tk.Label(window, text=f"Quizzes completed: {total_quizzes}    |    Overall accuracy: {overall}%    |    Questions answered: {total_questions}", font=("Arial", 12)).pack(pady=5)
    chart = tk.Canvas(window, height=300, bg="white", highlightthickness=1, highlightbackground="#cccccc")
    chart.pack(fill="both", expand=True, padx=18, pady=12)

    def draw_chart(_event=None):
        chart.delete("all")
        w = max(chart.winfo_width(), 500)
        h = max(chart.winfo_height(), 280)
        left, right, top, bottom = 55, 20, 20, 45
        pw, ph = w-left-right, h-top-bottom
        for pct in (0, 25, 50, 75, 100):
            y = top + ph * (100-pct) / 100
            chart.create_line(left, y, w-right, y, fill="#e7e7e7")
            chart.create_text(left-10, y, text=f"{pct}%", anchor="e", fill="#444444")
        stats = {}
        for item in sessions:
            topic = item.get("topic")
            if topic in TOPICS and item.get("total", 0):
                slot = stats.setdefault(topic, [0, 0])
                slot[0] += item.get("score", 0)
                slot[1] += item.get("total", 0)
        if not stats:
            chart.create_text(w/2, h/2, text="Complete a quiz to see your topic accuracy here.", font=("Arial", 13), fill="#555555")
            return
        shown = [(topic, round(stats[topic][0]/stats[topic][1]*100)) for topic in TOPICS if topic in stats]
        slot_w = pw / len(shown)
        bar_w = max(12, slot_w*0.55)
        for i, (topic, pct) in enumerate(shown):
            cx = left + slot_w*(i+0.5)
            y = top + ph*(100-pct)/100
            chart.create_rectangle(cx-bar_w/2, y, cx+bar_w/2, top+ph, fill="#3978b8", outline="")
            chart.create_text(cx, max(top+9, y-10), text=f"{pct}%", font=("Arial", 9, "bold"))
            short = topic.replace("Linear Equations", "Linear Eq.")
            if len(short) > 11:
                short = short[:10] + "…"
            chart.create_text(cx, top+ph+20, text=short, angle=25, font=("Arial", 8), fill="#333333")
    chart.bind("<Configure>", draw_chart)
    draw_chart()
    recent = sessions[-5:][::-1]
    if recent:
        lines = [f"{item.get('date', 'Saved quiz')} — {item.get('topic', 'Quiz')} ({item.get('difficulty', 'Mixed')}): {item.get('score', 0)}/{item.get('total', 0)} in {item.get('time', '—')}" for item in recent]
        tk.Label(window, text="Recent quizzes\n" + "\n".join(lines), justify="left", font=("Arial", 10)).pack(anchor="w", padx=22, pady=(0, 12))


def format_time(seconds):
    seconds = max(0, int(seconds))
    hours = seconds // 3600
    minutes = (seconds % 3600) // 60
    secs = seconds % 60
    if hours:
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"
    return f"{minutes:02d}:{secs:02d}"


def update_quiz_timer():
    global quiz_elapsed_seconds, quiz_timer_job
    if quiz_start_time is None or not quiz_frame.winfo_ismapped():
        return
    quiz_elapsed_seconds = time.monotonic() - quiz_start_time
    timer_label.config(text=f"Time: {format_time(quiz_elapsed_seconds)}")
    quiz_timer_job = root.after(250, update_quiz_timer)


def show_question():
    q = quiz[current_question]
    mode_text = "REVIEW MODE  ·  " if review_mode else ""
    progress_label.config(text=f"{mode_text}QUESTION {current_question + 1} OF {len(quiz)}")
    question_label.config(text=q["question"])
    answer_letters = ("A", "B", "C", "D")
    for i, button in enumerate(answer_buttons):
        # Lettered choices make each answer easier to scan and discuss.
        button.config(
            text=f"{answer_letters[i]}     {q['options'][i]}",
            command=lambda i=i: answer_question(i),
            state="normal",
            bg=SURFACE,
            fg=INK,
            activebackground=PALE_BLUE,
            activeforeground=INK,
            highlightbackground=BORDER,
        )


def answer_question(selected):
    global current_question, score, missed_this_quiz, mastered_this_review, review_mode
    q = quiz[current_question]
    if selected == q["answer"]:
        score += 1
        if review_mode:
            mastered_this_review.append((q.get("question"), q.get("_topic")))
        title = "Correct! ✅"
        message = q["explanation"]
    else:
        correct_index = q["answer"]
        correct = q["options"][correct_index]
        correct_letter = ("A", "B", "C", "D")[correct_index]
        title = "Incorrect ❌"
        message = f"Correct answer: {correct_letter} — {correct}\n\n{q['explanation']}"
        missed = dict(q)
        missed["_topic"] = current_topic if current_topic in TOPICS else q.get("_topic", "Review Mix")
        missed["_difficulty"] = current_difficulty if current_difficulty in DIFFICULTIES else q.get("_difficulty", "Mixed")
        missed_this_quiz.append(missed)
    messagebox.showinfo(title, message)
    current_question += 1
    if current_question >= len(quiz):
        show_results()
    else:
        show_question()


def show_results():
    global quiz_timer_job, quiz_elapsed_seconds, review_mode
    if quiz_timer_job is not None:
        try:
            root.after_cancel(quiz_timer_job)
        except Exception:
            pass
        quiz_timer_job = None
    if quiz_start_time is not None:
        quiz_elapsed_seconds = time.monotonic() - quiz_start_time
    percentage = round(score / len(quiz) * 100) if quiz else 0
    progress_data.setdefault("sessions", []).append({
        "date": time.strftime("%Y-%m-%d %H:%M"),
        "topic": current_topic,
        "difficulty": current_difficulty,
        "score": score,
        "total": len(quiz),
        "percentage": percentage,
        "time": format_time(quiz_elapsed_seconds),
    })
    # Remove questions answered correctly during review so the queue adapts as the student improves.
    mastered = set(mastered_this_review)
    if mastered:
        progress_data["missed"] = [item for item in progress_data.get("missed", []) if (item.get("question"), item.get("_topic")) not in mastered]
    # Keep a de-duplicated, capped list of missed questions for future review.
    known = {(item.get("question"), item.get("_topic")) for item in progress_data.setdefault("missed", [])}
    for item in missed_this_quiz:
        key = (item.get("question"), item.get("_topic"))
        if key not in known:
            progress_data["missed"].append(item)
            known.add(key)
    progress_data["missed"] = progress_data["missed"][-100:]
    progress_data["sessions"] = progress_data["sessions"][-500:]
    save_progress()
    quiz_frame.pack_forget()
    results_frame.pack(fill="both", expand=True)
    if review_mode:
        results_card.winfo_children()[0].config(text="REVIEW COMPLETE")
        results_card.winfo_children()[1].config(text="Mistakes reviewed!")
        results_label.config(text=f"You reviewed {len(quiz)} missed question(s).\n\nCorrect answers: {score} / {len(quiz)}\n\nQuestions still needing practice: {len(progress_data.get('missed', []))}")
        review_button.pack_forget()
        progress_button.pack_forget()
        new_quiz_button.config(text="Return to study dashboard  →", command=new_quiz)
    else:
        results_card.winfo_children()[0].config(text="SESSION COMPLETE")
        results_card.winfo_children()[1].config(text="Nice work!")
        results_label.config(text=f"{score} / {len(quiz)}\n\n{percentage}%\n\nYou finished in: {format_time(quiz_elapsed_seconds)}\n\nMissed questions saved for review: {len(missed_this_quiz)}")
        review_button.config(state="normal" if progress_data.get("missed") else "disabled")
        review_button.pack(pady=5)
        progress_button.pack(pady=5)
        new_quiz_button.config(text="Create another quiz  →", command=new_quiz)


def new_quiz():
    results_frame.pack_forget()
    setup_frame.pack(fill="both", expand=True)
    results_card.winfo_children()[0].config(text="SESSION COMPLETE")
    results_card.winfo_children()[1].config(text="Nice work!")
    review_button.pack(pady=5)
    progress_button.pack(pady=5)
    new_quiz_button.config(text="Create another quiz  →", command=new_quiz)


def reload_database():
    global database
    database = load_database()
    if database is not None:
        messagebox.showinfo("Database loaded", "The 300-question math database is ready!")


# ---------------- STOPWATCH ----------------

def open_stopwatch():
    stopwatch_window = tk.Toplevel(root)
    stopwatch_window.title("Stopwatch")
    stopwatch_window.geometry("420x300")
    stopwatch_window.resizable(False, False)

    tk.Label(stopwatch_window, text="Stopwatch", font=("Arial", 26, "bold")).pack(pady=(25, 10))

    display = tk.Label(stopwatch_window, text="00:00.0", font=("Arial", 42, "bold"))
    display.pack(pady=15)

    running = False
    started_at = 0.0
    accumulated = 0.0
    job = None

    def update():
        nonlocal job
        if not running:
            return
        elapsed = accumulated + (time.monotonic() - started_at)
        minutes = int(elapsed // 60)
        seconds = elapsed % 60
        display.config(text=f"{minutes:02d}:{seconds:04.1f}")
        job = stopwatch_window.after(50, update)

    def start_pause():
        nonlocal running, started_at, accumulated, job
        if running:
            accumulated += time.monotonic() - started_at
            running = False
            if job is not None:
                try:
                    stopwatch_window.after_cancel(job)
                except Exception:
                    pass
                job = None
            start_button.config(text="Start")
        else:
            started_at = time.monotonic()
            running = True
            start_button.config(text="Pause")
            update()

    def reset():
        nonlocal running, started_at, accumulated, job
        running = False
        accumulated = 0.0
        started_at = 0.0
        if job is not None:
            try:
                stopwatch_window.after_cancel(job)
            except Exception:
                pass
            job = None
        display.config(text="00:00.0")
        start_button.config(text="Start")

    buttons = tk.Frame(stopwatch_window)
    buttons.pack(pady=10)
    start_button = tk.Button(buttons, text="Start", font=("Arial", 13, "bold"), command=start_pause, width=10)
    start_button.pack(side="left", padx=8)
    tk.Button(buttons, text="Reset", font=("Arial", 13), command=reset, width=10).pack(side="left", padx=8)

    def close():
        if job is not None:
            try:
                stopwatch_window.after_cancel(job)
            except Exception:
                pass
        stopwatch_window.destroy()

    stopwatch_window.protocol("WM_DELETE_WINDOW", close)


# ---------------- GRAPHING ----------------
def graph_function():
    """Friendly function grapher with presets, zoom, pan, and auto-scaled axes."""
    graph_window = tk.Toplevel(root)
    graph_window.title("Math Study • Function Grapher")
    graph_window.geometry("1120x780")
    graph_window.minsize(820, 620)
    graph_window.configure(bg="#F3F6FC")

    header = tk.Frame(graph_window, bg="#173B76", padx=22, pady=16)
    header.pack(fill="x")
    tk.Label(header, text="Function Grapher", bg="#173B76", fg="white",
             font=("Arial", 23, "bold")).pack(anchor="w")
    tk.Label(header, text="Type a function, choose an example, then zoom or move around the graph.",
             bg="#173B76", fg="#DCE8FF", font=("Arial", 11)).pack(anchor="w", pady=(4, 0))

    card = tk.Frame(graph_window, bg="white", padx=14, pady=12,
                    highlightthickness=1, highlightbackground="#DCE4F2")
    card.pack(fill="x", padx=16, pady=(14, 8))

    function_var = tk.StringVar(value="x^2")
    xmin_var, xmax_var = tk.StringVar(value="-10"), tk.StringVar(value="10")
    preset_var = tk.StringVar(value="Parabola: x²")
    original_range = (-10.0, 10.0)
    current_range = {"xmin": -10.0, "xmax": 10.0}

    tk.Label(card, text="FUNCTION", bg="white", fg="#52627A", font=("Arial", 9, "bold")).grid(row=0, column=0, sticky="w")
    function_entry = tk.Entry(card, textvariable=function_var, font=("Consolas", 13), width=27,
                              relief="solid", bd=1, highlightthickness=1, highlightcolor="#3157D5")
    function_entry.grid(row=1, column=0, padx=(0, 10), pady=(5, 0), ipady=5, sticky="ew")
    tk.Label(card, text="QUICK EXAMPLES", bg="white", fg="#52627A", font=("Arial", 9, "bold")).grid(row=0, column=1, sticky="w")
    preset_menu = tk.OptionMenu(card, preset_var, "Parabola: x²", "Line: 2x + 1", "Absolute value: |x|", "Sine wave: sin(x)", "Cosine wave: cos(x)", "Cubic: x³", "Square root: sqrt(x)")
    preset_menu.config(bg="#F3F6FC", fg="#172B4D", activebackground="#E4ECFF", relief="flat", font=("Arial", 10), width=18)
    preset_menu.grid(row=1, column=1, padx=(0, 10), pady=(5, 0), sticky="ew")
    tk.Label(card, text="X MIN", bg="white", fg="#52627A", font=("Arial", 9, "bold")).grid(row=0, column=2, sticky="w")
    tk.Entry(card, textvariable=xmin_var, width=8, font=("Arial", 11), relief="solid", bd=1).grid(row=1, column=2, padx=(0, 7), pady=(5, 0), ipady=5)
    tk.Label(card, text="X MAX", bg="white", fg="#52627A", font=("Arial", 9, "bold")).grid(row=0, column=3, sticky="w")
    tk.Entry(card, textvariable=xmax_var, width=8, font=("Arial", 11), relief="solid", bd=1).grid(row=1, column=3, padx=(0, 10), pady=(5, 0), ipady=5)

    canvas_frame = tk.Frame(graph_window, bg="white", highlightthickness=1, highlightbackground="#DCE4F2")
    canvas_frame.pack(fill="both", expand=True, padx=16, pady=8)
    canvas = tk.Canvas(canvas_frame, bg="#FFFFFF", highlightthickness=0)
    canvas.pack(fill="both", expand=True)

    toolbar = tk.Frame(graph_window, bg="#F3F6FC", padx=16, pady=8)
    toolbar.pack(fill="x")
    status_var = tk.StringVar(value="Ready — enter a function such as x^2 or sin(x).")
    tk.Label(toolbar, textvariable=status_var, bg="#F3F6FC", fg="#52627A", font=("Arial", 10)).pack(side="left", fill="x", expand=True)

    def prepare_expression(expression):
        expression = expression.strip().lower().replace("π", "pi").replace("^", "**")
        if "=" in expression:
            left, right = expression.split("=", 1)
            if left.strip() in ("y", "f(x)"):
                expression = right.strip()
        expression = expression.replace("|x|", "abs(x)")
        expression = re.sub(r"(?<=\d)x\b", "*x", expression)
        expression = re.sub(r"(?<=\))x\b", "*x", expression)
        return expression

    def safe_function(expression, x):
        expression = prepare_expression(expression)
        allowed = {"x": x, "pi": math.pi, "e": math.e, "sin": math.sin, "cos": math.cos,
                   "tan": math.tan, "sqrt": math.sqrt, "abs": abs, "log": math.log10,
                   "ln": math.log, "exp": math.exp}
        if not re.fullmatch(r"[0-9x+*/().,_\-\sA-Za-z*]+", expression):
            raise ValueError("Use numbers, x, + - * / ^, parentheses, and functions such as sin(x), sqrt(x), or abs(x).")
        return float(eval(expression, {"__builtins__": {}}, allowed))

    def nice_step(span, target_ticks=10):
        if span <= 0 or not math.isfinite(span): return 1
        raw = span / target_ticks
        power = 10 ** math.floor(math.log10(raw))
        fraction = raw / power
        return (1 if fraction <= 1 else 2 if fraction <= 2 else 5 if fraction <= 5 else 10) * power

    def fmt(value, step):
        if abs(value) < step * 1e-7: value = 0
        return f"{value:.6g}"

    def draw_graph(*_):
        try:
            xmin, xmax = float(xmin_var.get()), float(xmax_var.get())
            if not (math.isfinite(xmin) and math.isfinite(xmax)) or xmin >= xmax:
                raise ValueError("X MIN must be a number smaller than X MAX.")
            if xmax - xmin > 1e9: raise ValueError("That X range is too large. Try a smaller range.")
            expression = function_var.get().strip()
            if not expression: raise ValueError("Type a function first.")
            width, height = max(canvas.winfo_width(), 500), max(canvas.winfo_height(), 350)
            left, right, top, bottom = 62, 22, 22, 42
            pw, ph = width-left-right, height-top-bottom
            samples, points, ys = 1600, [], []
            for i in range(samples+1):
                x = xmin + (xmax-xmin)*i/samples
                try:
                    y = safe_function(expression, x)
                    if math.isfinite(y) and abs(y) < 1e8:
                        points.append((x,y)); ys.append(y)
                    else: points.append(None)
                except Exception: points.append(None)
            if not ys: raise ValueError("Could not draw this function. Try x^2, 2*x+1, sin(x), or sqrt(x).")
            ys_sorted = sorted(ys)
            # Robust auto-scaling: ignore extreme outliers from asymptotes.
            low, high = ys_sorted[int((len(ys_sorted)-1)*0.02)], ys_sorted[int((len(ys_sorted)-1)*0.98)]
            if math.isclose(low, high):
                low, high = min(ys), max(ys)
            if math.isclose(low, high): low, high = low-1, high+1
            pad = (high-low)*0.12
            ymin, ymax = low-pad, high+pad
            if not (math.isfinite(ymin) and math.isfinite(ymax)) or ymin >= ymax: ymin, ymax = -10, 10
            sx = lambda x: left + (x-xmin)/(xmax-xmin)*pw
            sy = lambda y: top + (ymax-y)/(ymax-ymin)*ph
            canvas.delete("all")
            canvas.create_rectangle(left, top, width-right, height-bottom, fill="white", outline="")
            xs, ys_step = nice_step(xmax-xmin, 10), nice_step(ymax-ymin, 8)
            x = math.ceil(xmin/xs)*xs
            while x <= xmax + xs*1e-6:
                px=sx(x); canvas.create_line(px,top,px,height-bottom,fill="#E8EEF7")
                canvas.create_text(px,height-bottom+16,text=fmt(x,xs),fill="#64748B",font=("Arial",9))
                x += xs
            y = math.ceil(ymin/ys_step)*ys_step
            while y <= ymax + ys_step*1e-6:
                py=sy(y); canvas.create_line(left,py,width-right,py,fill="#E8EEF7")
                canvas.create_text(left-9,py,text=fmt(y,ys_step),fill="#64748B",font=("Arial",9),anchor="e")
                y += ys_step
            if xmin <= 0 <= xmax:
                canvas.create_line(sx(0),top,sx(0),height-bottom,fill="#334155",width=2)
            if ymin <= 0 <= ymax:
                canvas.create_line(left,sy(0),width-right,sy(0),fill="#334155",width=2)
            canvas.create_rectangle(left,top,width-right,height-bottom,outline="#C9D5E7")
            canvas.create_text(width-right-8, height-bottom-10, text="x", fill="#334155", font=("Arial",10,"bold"), anchor="e")
            canvas.create_text(left+8, top+8, text="y", fill="#334155", font=("Arial",10,"bold"), anchor="w")
            previous=None
            for point in points:
                if point is None:
                    previous=None; continue
                px,py=sx(point[0]),sy(point[1])
                if previous and abs(py-previous[1]) < ph*0.45:
                    canvas.create_line(previous[0],previous[1],px,py,fill="#3157D5",width=3,smooth=False)
                previous=(px,py)
            current_range.update(xmin=xmin,xmax=xmax)
            status_var.set(f"y = {expression}     •     x from {fmt(xmin,xs)} to {fmt(xmax,xs)}     •     drag or use arrows to move")
        except Exception as exc:
            status_var.set("Check the function or X range, then press Graph.")
            messagebox.showerror("Couldn't graph that", str(exc), parent=graph_window)

    def apply_preset(*_):
        mapping = {"Parabola: x²":"x^2", "Line: 2x + 1":"2*x+1", "Absolute value: |x|":"abs(x)",
                   "Sine wave: sin(x)":"sin(x)", "Cosine wave: cos(x)":"cos(x)", "Cubic: x³":"x^3", "Square root: sqrt(x)":"sqrt(x)"}
        function_var.set(mapping.get(preset_var.get(), "x^2"))
        if preset_var.get() in ("Sine wave: sin(x)", "Cosine wave: cos(x)"):
            xmin_var.set("-2*pi"); xmax_var.set("2*pi")
        elif preset_var.get() == "Square root: sqrt(x)": xmin_var.set("0"); xmax_var.set("10")
        else: xmin_var.set("-10"); xmax_var.set("10")
        draw_graph()

    def zoom(factor):
        try:
            a,b=float(xmin_var.get()),float(xmax_var.get()); center=(a+b)/2; half=(b-a)*factor/2
            xmin_var.set(f"{center-half:.8g}"); xmax_var.set(f"{center+half:.8g}"); draw_graph()
        except ValueError: pass

    def pan(fraction):
        try:
            a,b=float(xmin_var.get()),float(xmax_var.get()); shift=(b-a)*fraction
            xmin_var.set(f"{a+shift:.8g}"); xmax_var.set(f"{b+shift:.8g}"); draw_graph()
        except ValueError: pass

    def reset_view():
        xmin_var.set("-10"); xmax_var.set("10"); draw_graph()

    def button(parent, label, command, primary=False):
        b=tk.Button(parent,text=label,command=command,font=("Arial",10,"bold" if primary else "normal"),
                    bg="#3157D5" if primary else "white",fg="white" if primary else "#263750",
                    activebackground="#2445B5" if primary else "#EAF0FF",activeforeground="white" if primary else "#263750",
                    relief="flat",bd=0,padx=13,pady=7,cursor="hand2")
        b.pack(side="left",padx=(0,6)); return b

    button(card, "Graph function", draw_graph, True).grid_forget() if False else None
    graph_btn=tk.Button(card,text="Graph  ↗",command=draw_graph,bg="#3157D5",fg="white",activebackground="#2445B5",activeforeground="white",relief="flat",font=("Arial",11,"bold"),padx=16,pady=7,cursor="hand2")
    graph_btn.grid(row=1,column=4,pady=(5,0),sticky="ew")
    toolbar_buttons=tk.Frame(toolbar,bg="#F3F6FC"); toolbar_buttons.pack(side="right")
    button(toolbar_buttons,"− Zoom out",lambda:zoom(1.35))
    button(toolbar_buttons,"+ Zoom in",lambda:zoom(0.74))
    button(toolbar_buttons,"←",lambda:pan(-0.2))
    button(toolbar_buttons,"→",lambda:pan(0.2))
    button(toolbar_buttons,"Reset view",reset_view)
    preset_var.trace_add("write", apply_preset)
    function_entry.bind("<Return>", lambda e: draw_graph())
    xmin_var.trace_add("write", lambda *_: None)
    canvas.bind("<Configure>", lambda e: graph_window.after_idle(draw_graph))
    canvas.bind("<MouseWheel>", lambda e: zoom(0.8 if e.delta > 0 else 1.25))
    canvas.bind("<Button-4>", lambda e: zoom(0.8))
    canvas.bind("<Button-5>", lambda e: zoom(1.25))
    graph_window.bind("<Left>", lambda e: pan(-0.12))
    graph_window.bind("<Right>", lambda e: pan(0.12))
    draw_graph()


# ---------------- MODERN UI ----------------
# A calm, high-contrast design using built-in Tkinter only (no extra packages).
BG = "#F4F7FB"
SURFACE = "#FFFFFF"
INK = "#172033"
MUTED = "#667085"
ACCENT = "#3157D5"
ACCENT_DARK = "#2445B5"
BORDER = "#DCE3EF"
PALE_BLUE = "#EAF0FF"
FONT = "Segoe UI"

root = tk.Tk()
root.title("Math Study | Learn with confidence")
root.geometry("940x820")
root.minsize(760, 700)
root.configure(bg=BG)

# ---------------- HOME SCREEN ----------------
# Dashboard-inspired home page: welcome banner, quick stats, practice card, and tool cards.
setup_frame = tk.Frame(root, bg=BG, padx=28, pady=20)

# Welcome banner inspired by the reference design.
welcome = tk.Frame(setup_frame, bg="#167F86", padx=24, pady=19)
welcome.pack(fill="x", pady=(0, 16))
welcome_left = tk.Frame(welcome, bg="#167F86")
welcome_left.pack(side="left", fill="x", expand=True)
tk.Label(welcome_left, text="WELCOME TO MATH STUDY", font=(FONT, 9, "bold"), fg="#C9F7F1", bg="#167F86").pack(anchor="w")
tk.Label(welcome_left, text="Small steps. Big progress.", font=(FONT, 23, "bold"), fg="#FFFFFF", bg="#167F86").pack(anchor="w", pady=(3, 3))
tk.Label(welcome_left, text="Practice at your pace and build confidence one question at a time.", font=(FONT, 10), fg="#E8FFFF", bg="#167F86", wraplength=580, justify="left").pack(anchor="w")
brand_mark = tk.Label(welcome, text="∑", font=(FONT, 38, "bold"), fg="#FFFFFF", bg="#167F86", padx=18)
brand_mark.pack(side="right", padx=(8, 0))

# Learning snapshot cards, calculated from locally saved quiz history.
stats_row = tk.Frame(setup_frame, bg=BG)
stats_row.pack(fill="x", pady=(0, 17))
for col in range(3):
    stats_row.grid_columnconfigure(col, weight=1, uniform="stats")

def dashboard_stats():
    sessions = progress_data.get("sessions", [])
    total_questions = sum(item.get("total", 0) for item in sessions)
    total_correct = sum(item.get("score", 0) for item in sessions)
    accuracy = round(total_correct / total_questions * 100) if total_questions else 0
    return len(sessions), accuracy, total_questions

def stat_card(parent, value, label, accent, column):
    card = tk.Frame(parent, bg=SURFACE, highlightbackground=BORDER, highlightthickness=1, padx=15, pady=12)
    card.grid(row=0, column=column, sticky="nsew", padx=(0 if column == 0 else 9, 0))
    tk.Label(card, text=value, font=(FONT, 21, "bold"), fg=accent, bg=SURFACE).pack(anchor="w")
    tk.Label(card, text=label, font=(FONT, 9), fg=MUTED, bg=SURFACE).pack(anchor="w", pady=(2, 0))
    return card

quiz_count, saved_accuracy, answered_count = dashboard_stats()
stat_card(stats_row, str(quiz_count), "QUIZZES COMPLETED", ACCENT, 0)
stat_card(stats_row, f"{saved_accuracy}%", "OVERALL ACCURACY", "#167F86", 1)
stat_card(stats_row, str(answered_count), "QUESTIONS ANSWERED", "#8B5CF6", 2)

# Main quiz card
setup_card = tk.Frame(setup_frame, bg=SURFACE, highlightbackground=BORDER, highlightthickness=1, padx=22, pady=19)
setup_card.pack(fill="x", pady=(0, 16))
practice_heading = tk.Frame(setup_card, bg=SURFACE)
practice_heading.pack(fill="x")
tk.Label(practice_heading, text="Let's practice", font=(FONT, 18, "bold"), fg=INK, bg=SURFACE).pack(side="left")
tk.Label(practice_heading, text="PERSONALIZED SESSION", font=(FONT, 8, "bold"), fg=ACCENT, bg=PALE_BLUE, padx=9, pady=5).pack(side="right")
tk.Label(setup_card, text="Choose what to work on, then start when you're ready.", font=(FONT, 10), fg=MUTED, bg=SURFACE).pack(anchor="w", pady=(4, 15))

settings_row = tk.Frame(setup_card, bg=SURFACE)
settings_row.pack(fill="x")
for col in range(3):
    settings_row.grid_columnconfigure(col, weight=1, uniform="settings")

topic_var = tk.StringVar(value=TOPICS[0])
difficulty_var = tk.StringVar(value="Easy")
question_var = tk.StringVar(value="10")

def add_setting(parent, title, variable, choices, column):
    cell = tk.Frame(parent, bg=SURFACE)
    cell.grid(row=0, column=column, sticky="ew", padx=(0 if column == 0 else 12, 0))
    tk.Label(cell, text=title, font=(FONT, 9, "bold"), fg=INK, bg=SURFACE).pack(anchor="w", pady=(0, 7))
    menu = tk.OptionMenu(cell, variable, *choices)
    menu.config(
        font=(FONT, 10), bg="#F8FAFD", fg=INK,
        activebackground=PALE_BLUE, activeforeground=INK,
        relief="flat", bd=0, highlightthickness=1,
        highlightbackground=BORDER, highlightcolor=ACCENT,
        anchor="w", width=17, padx=10, pady=8,
        cursor="hand2", indicatoron=True, compound="right",
    )
    dropdown_menu = menu["menu"]
    dropdown_menu.config(
        font=(FONT, 10), bg=SURFACE, fg=INK,
        activebackground=PALE_BLUE, activeforeground=ACCENT,
        bd=0, relief="flat", activeborderwidth=0,
        borderwidth=0, tearoff=0,
    )
    menu.bind("<Enter>", lambda _event, widget=menu: widget.config(bg=PALE_BLUE))
    menu.bind("<Leave>", lambda _event, widget=menu: widget.config(bg="#F8FAFD"))
    menu.pack(fill="x")
    return menu

add_setting(settings_row, "MATH TOPIC", topic_var, TOPICS, 0)
add_setting(settings_row, "DIFFICULTY", difficulty_var, DIFFICULTIES, 1)
add_setting(settings_row, "QUESTIONS", question_var, [str(i) for i in range(1, 11)], 2)

primary_row = tk.Frame(setup_card, bg=SURFACE)
primary_row.pack(fill="x", pady=(18, 0))

def style_button(button, primary=False, compact=False):
    button.configure(font=(FONT, 10 if compact else 11, "bold" if primary else "normal"),
                     bg=ACCENT if primary else SURFACE, fg="#FFFFFF" if primary else INK,
                     activebackground=ACCENT_DARK if primary else PALE_BLUE,
                     activeforeground="#FFFFFF" if primary else INK,
                     relief="flat", bd=0, highlightthickness=1,
                     highlightbackground=ACCENT if primary else BORDER,
                     cursor="hand2", padx=15, pady=9 if not compact else 7)
    base = ACCENT if primary else SURFACE
    hover = ACCENT_DARK if primary else PALE_BLUE
    button.bind("<Enter>", lambda _e, b=button, c=hover: b.configure(bg=c))
    button.bind("<Leave>", lambda _e, b=button, c=base: b.configure(bg=c))
    return button

start_button = tk.Button(primary_row, text="Start practicing  →", command=start_quiz)
style_button(start_button, primary=True)
start_button.pack(side="left", fill="x", expand=True, padx=(0, 8))
graph_button = tk.Button(primary_row, text="Graph a function", command=graph_function)
style_button(graph_button)
graph_button.pack(side="left", fill="x", expand=True, padx=(8, 0))

# Quick tools in separate dashboard cards.
tools_heading = tk.Frame(setup_frame, bg=BG)
tools_heading.pack(fill="x", pady=(0, 9))
tk.Label(tools_heading, text="Your learning tools", font=(FONT, 15, "bold"), fg=INK, bg=BG).pack(side="left")
tk.Label(tools_heading, text="KEEP BUILDING YOUR SKILLS", font=(FONT, 8, "bold"), fg=MUTED, bg=BG).pack(side="right", pady=(4, 0))
tools_grid = tk.Frame(setup_frame, bg=BG)
tools_grid.pack(fill="x")
for col in range(3):
    tools_grid.grid_columnconfigure(col, weight=1, uniform="tools")

def tool_tile(title, subtitle, command, column, icon, accent):
    tile = tk.Frame(tools_grid, bg=SURFACE, highlightbackground=BORDER, highlightthickness=1, padx=13, pady=12)
    tile.grid(row=0, column=column, sticky="nsew", padx=(0 if column == 0 else 8, 0))
    tk.Label(tile, text=icon, font=(FONT, 17, "bold"), fg=accent, bg=SURFACE).pack(anchor="w")
    tk.Label(tile, text=title, font=(FONT, 10, "bold"), fg=INK, bg=SURFACE).pack(anchor="w", pady=(5, 0))
    tk.Label(tile, text=subtitle, font=(FONT, 8), fg=MUTED, bg=SURFACE, wraplength=180, justify="left").pack(anchor="w", pady=(4, 8))
    b = tk.Button(tile, text="Open tool  →", command=command)
    style_button(b, compact=True)
    b.pack(anchor="w")
    return tile

tool_tile("Personalized practice", "Focus on a topic to strengthen", start_personalized_practice, 0, "✦", ACCENT)
tool_tile("Review mistakes", "Retry questions you missed", start_review_quiz, 1, "↻", "#D97706")
tool_tile("My progress", "Explore your quiz history", open_progress_dashboard, 2, "▥", "#8B5CF6")

footer = tk.Frame(setup_frame, bg=BG)
footer.pack(fill="x", pady=(13, 0))
tk.Label(footer, text="300 practice questions  ·  Saved on this device  ·  Works offline", font=(FONT, 8), fg=MUTED, bg=BG).pack(side="left")
reload_button = tk.Button(footer, text="Reload question bank", command=reload_database)
style_button(reload_button, compact=True)
reload_button.pack(side="right")

# ---------------- QUIZ SCREEN ----------------
quiz_frame = tk.Frame(root, bg=BG, padx=34, pady=30)
progress_label = tk.Label(quiz_frame, text="QUESTION 1 OF 10", font=(FONT, 10, "bold"), fg=MUTED, bg=BG)
progress_label.pack(pady=(22, 10))
timer_label = tk.Label(quiz_frame, text="Time: 00:00", font=(FONT, 12, "bold"), fg=ACCENT, bg=BG)
timer_label.pack(pady=(0, 20))
question_card = tk.Frame(quiz_frame, bg=SURFACE, highlightbackground=BORDER, highlightthickness=1, padx=28, pady=30)
question_card.pack(fill="x", pady=(0, 22))
question_label = tk.Label(question_card, text="Question", font=(FONT, 22, "bold"), fg=INK, bg=SURFACE, wraplength=790, justify="center")
question_label.pack(fill="x")
answer_area = tk.Frame(quiz_frame, bg=BG)
answer_area.pack(fill="x")
answer_buttons = []
for i in range(4):
    button = tk.Button(
        answer_area, text=f"{('A', 'B', 'C', 'D')[i]}     Answer choice",
        font=(FONT, 12), anchor="w", justify="left", wraplength=760,
        padx=18, pady=15, command=lambda: None,
        highlightthickness=1, highlightbackground=BORDER,
    )
    style_button(button)
    button.pack(fill="x", pady=6)
    answer_buttons.append(button)

# ---------------- RESULTS SCREEN ----------------
results_frame = tk.Frame(root, bg=BG, padx=34, pady=30)
results_card = tk.Frame(results_frame, bg=SURFACE, highlightbackground=BORDER, highlightthickness=1, padx=28, pady=34)
results_card.pack(fill="both", expand=True, padx=10, pady=10)
tk.Label(results_card, text="SESSION COMPLETE", font=(FONT, 10, "bold"), fg=ACCENT, bg=SURFACE).pack(pady=(30, 8))
tk.Label(results_card, text="Nice work!", font=(FONT, 28, "bold"), fg=INK, bg=SURFACE).pack(pady=(0, 10))
results_label = tk.Label(results_card, text="0 / 10", font=(FONT, 15), fg=MUTED, bg=SURFACE, justify="center")
results_label.pack(pady=18)
review_button = tk.Button(results_card, text="Review missed questions", command=start_review_quiz)
style_button(review_button)
review_button.pack(pady=5)
review_button.config(state="disabled")
progress_button = tk.Button(results_card, text="My progress", command=open_progress_dashboard)
style_button(progress_button)
progress_button.pack(pady=5)
new_quiz_button = tk.Button(results_card, text="Create another quiz  →", command=new_quiz)
style_button(new_quiz_button, primary=True)
new_quiz_button.pack(pady=(12, 22))

setup_frame.pack(fill="both", expand=True)
root.mainloop()
