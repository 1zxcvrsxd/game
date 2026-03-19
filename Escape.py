import os, sys, random, time, threading, re
from datetime import datetime

# ─── ЦВЕТА ────────────────────────────────────────────────────────────────────
G  = "\033[92m";  BG = "\033[1;92m"; DG = "\033[2;32m"
R  = "\033[91m";  Y  = "\033[93m";   C  = "\033[96m"
W  = "\033[97m";  M  = "\033[95m";   B  = "\033[94m"
DM = "\033[2m";   BD = "\033[1m";    BL = "\033[5m";  RS = "\033[0m"

def cg(t): return f"{G}{t}{RS}"
def cb(t): return f"{BG}{t}{RS}"
def cr(t): return f"{R}{t}{RS}"
def cy(t): return f"{Y}{t}{RS}"
def cc(t): return f"{C}{t}{RS}"
def cm(t): return f"{M}{t}{RS}"
def cd(t): return f"{DM}{t}{RS}"
def cw(t): return f"{W}{t}{RS}"

def clr():
    os.system("clear" if os.name != "nt" else "cls")

def slow(text, d=0.018):
    for ch in text:
        print(ch, end='', flush=True)
        time.sleep(d)
    print()

def line(ch="─", n=60, col=DG):
    print(f"{col}{ch*n}{RS}")

def pause(msg="  [ Нажми Enter чтобы продолжить ]"):
    input(f"\n{DG}{msg}{RS}")

def strip_ansi(s):
    return re.sub(r'\033\[[0-9;]*m', '', s)

def rpad(s, width):
    return s + " " * max(0, width - len(strip_ansi(s)))

# ─── ПОБЕДА / ПОРАЖЕНИЕ ───────────────────────────────────────────────────────
def win_screen(title, score, detail=""):
    print()
    line("═", 60, BG)
    slow(f"{BG}  ✔  ПОБЕДА: {title}{RS}", 0.015)
    line("─", 60, DG)
    if detail:
        print(f"{G}  {detail}{RS}")
    print(f"{Y}  ОЧКИ: {BD}+{score}{RS}")
    line("═", 60, BG)

def lose_screen(title, reason="", hint=""):
    print()
    line("═", 60, R)
    slow(f"{R}  ✘  ПРОВАЛ: {title}{RS}", 0.015)
    line("─", 60, DG)
    if reason:
        print(f"{R}  Причина: {reason}{RS}")
    if hint:
        print(f"{DG}  Подсказка: {hint}{RS}")
    line("═", 60, R)

# ─── SCOREBOARD ───────────────────────────────────────────────────────────────
class Board:
    def __init__(self):
        self.best   = {}
        self.played = {}
        self.total  = 0

    def record(self, gid, score):
        if gid not in self.best or score > self.best[gid]:
            self.best[gid] = score
        self.played[gid] = self.played.get(gid, 0) + 1
        self.total += score
        return score > 0

    def show(self):
        names = {
            "wires":   "🔌 Перережь провод",
            "maze":    "🌀 Лабиринт",
            "morse":   "📻 Морзянка",
            "reactor": "☢  Реактор",
            "ghost":   "👻 Призрак в оболочке",
        }
        print(f"\n{BG}┌─────────────────────────────────────────────┐{RS}")
        print(f"{BG}│           ТАБЛИЦА РЕКОРДОВ                  │{RS}")
        print(f"{BG}├─────────────────────────────────────────────┤{RS}")
        for gid, name in names.items():
            b = self.best.get(gid)
            p = self.played.get(gid, 0)
            bs = f"{Y}{b:>4}{RS}" if b else f"{DM}{'--':>4}{RS}"
            wl = f"{G}WIN{RS}" if b and b > 0 else f"{R}---{RS}"
            print(f"{G}│  {rpad(name,24)}  best:{bs}  {wl}  x{p:<2}{G}│{RS}")
        print(f"{BG}├─────────────────────────────────────────────┤{RS}")
        print(f"{G}│  СУММАРНО ОЧКОВ:{Y}{self.total:>27}{G}  │{RS}")
        print(f"{BG}└─────────────────────────────────────────────┘{RS}\n")

BOARD = Board()

# ══════════════════════════════════════════════════════════════════════════════
# ИГРА 1: ПЕРЕРЕЖЬ ПРОВОД
# Бомба с таймером. Несколько цветных проводов, один безопасный.
# Найди его по подсказкам. Таймер идёт в отдельном потоке —
# если не успел ввести — автоматический взрыв.
# ══════════════════════════════════════════════════════════════════════════════
def game_wires():
    clr()
    line("═", 60, BG)
    slow(f"{BG}  ██ ПЕРЕРЕЖЬ ПРОВОД ██{RS}", 0.015)
    line("═", 60, BG)
    print(f"""
{C}  КАК ИГРАТЬ:{RS}
{G}  • Перед тобой {W}N цветных проводов{G} и активная бомба.
  • Один провод {BG}БЕЗОПАСНЫЙ{G} — он обезвредит систему.
  • Все остальные вызовут {R}ВЗРЫВ{G}.
  • Читай подсказки, вычисляй нужный провод.
  • Введи его {W}НОМЕР{G} и нажми Enter.
  • Если {R}таймер истечёт{G} до ввода — автоматический взрыв.{RS}

{Y}  УРОВНИ СЛОЖНОСТИ:{RS}
{G}  Лёгкий (1) — 4 провода, 20 сек, 2 подсказки
  Средний (2) — 5 проводов, 15 сек, 2 подсказки
  Сложный (3) — 6 проводов, 10 сек, 1 подсказка + XOR{RS}
""")
    pause("  [ Enter чтобы начать ]")

    WNAMES = ["КРАСНЫЙ","СИНИЙ","ЗЕЛЁНЫЙ","ЖЁЛТЫЙ","БЕЛЫЙ","ФИОЛЕТОВЫЙ"]
    WANSI  = [R, B, G, Y, W, M]

    diff     = random.randint(1, 3)
    n        = 3 + diff
    wires    = random.sample(range(len(WNAMES)), n)
    safe_pos = random.randint(0, n - 1)
    safe_idx = wires[safe_pos]
    safe_name= WNAMES[safe_idx]

    # Подсказки
    hints = []
    wrong = random.choice([wires[i] for i in range(n) if i != safe_pos])
    hints.append(f"Провод {WANSI[wrong]}{WNAMES[wrong]}{RS} — НЕ безопасный.")
    if safe_pos == 0:
        hints.append("Безопасный провод — самый первый.")
    elif safe_pos == n - 1:
        hints.append("Безопасный провод — самый последний.")
    else:
        hints.append(f"Безопасный провод стоит на позиции {safe_pos + 1} из {n}.")
    if diff == 3:
        b   = random.randint(1, 7)
        res = (safe_pos + 1) ^ b
        hints.append(f"(номер провода) XOR {b} = {res}  →  найди номер.")

    clr()
    line("═", 60, BG)
    slow(f"{BG}  ██ ПЕРЕРЕЖЬ ПРОВОД  ██  [{['ЛЁГКИЙ','СРЕДНИЙ','СЛОЖНЫЙ'][diff-1]}]{RS}", 0.012)
    line("═", 60, BG)
    time_limit = [20, 15, 10][diff - 1]
    show_hints = hints[:diff] if diff < 3 else hints
    print(f"\n{Y}  ⏱  ТАЙМЕР: {time_limit} секунд{RS}\n")
    print(f"{C}  ПОДСКАЗКИ:{RS}")
    for h in show_hints:
        print(f"  {C}▸ {h}{RS}")
    print()
    print(f"{BG}  ПРОВОДА:{RS}")
    for i, widx in enumerate(wires):
        col = WANSI[widx]
        print(f"  {DG}{i+1}.{RS} {col}{'━'*14} {BD}{WNAMES[widx]}{RS}")
    print()
    print(f"{Y}  Введи номер провода (1-{n}) и нажми Enter:{RS}")
    print()

    # Таймер: один поток обновляет строку через ANSI, другой ждёт ввода
    result   = [None]
    answered = threading.Event()

    def read_input():
        try:
            result[0] = input(f"\n{BG}  >> {RS}").strip()
        except (KeyboardInterrupt, EOFError):
            result[0] = ""
        answered.set()

    start        = time.time()
    input_thread = threading.Thread(target=read_input, daemon=True)
    input_thread.start()

    # Печатаем первую строку таймера, затем перезаписываем её через \r
    print(f"  {G}⏱  [{'█'*20}] {time_limit}s{RS}  ")
    while not answered.is_set():
        left  = time_limit - (time.time() - start)
        if left <= 0:
            break
        col   = G if left > time_limit*0.5 else (Y if left > time_limit*0.2 else R)
        bar_n = max(0, int((left / time_limit) * 20))
        # \033[1A = курсор вверх на 1, \033[2K = стереть строку
        sys.stdout.write(f"\033[1A\033[2K  {col}⏱  [{'█'*bar_n}{'░'*(20-bar_n)}] {left:.1f}s{RS}\n")
        sys.stdout.flush()
        time.sleep(0.1)

    elapsed = time.time() - start

    if elapsed >= time_limit and result[0] is None:
        sys.stdout.write(f"\033[1A\033[2K  {R}⏱  [{'░'*20}] ВРЕМЯ ВЫШЛО!{RS}\n")
        sys.stdout.flush()
        print()
        lose_screen("ПЕРЕРЕЖЬ ПРОВОД", "Таймер истёк — ДЕТОНАЦИЯ!", f"Безопасный был: {safe_name}")
        BOARD.record("wires", 0)
        pause()
        return 0

    input_thread.join(timeout=1.0)

    try:
        chosen = int(result[0]) - 1
        if wires[chosen] == safe_idx:
            score = int(max(10, 100 - elapsed * 4))
            win_screen("ПРОВОД ОБЕЗВРЕЖЕН", score,
                       f"Время реакции: {elapsed:.1f}с  |  Провод: {safe_name}")
            BOARD.record("wires", score)
            pause()
            return score
        else:
            lose_screen("ПЕРЕРЕЖЬ ПРОВОД", f"Провод {WNAMES[wires[chosen]]} — ВЗРЫВ!",
                        f"Безопасный был: {safe_name} (позиция {safe_pos+1})")
            BOARD.record("wires", 0)
            pause()
            return 0
    except (ValueError, IndexError, TypeError):
        lose_screen("ПЕРЕРЕЖЬ ПРОВОД", "Неверный ввод — детонация по умолчанию.",
                    f"Безопасный был: {safe_name}")
        BOARD.record("wires", 0)
        pause()
        return 0


# ══════════════════════════════════════════════════════════════════════════════
# ИГРА 2: ЛАБИРИНТ
# Генерируемый DFS-лабиринт. Управление W/A/S/D.
# Цель — дойти до [E]. Лимит шагов. Мини-карта.
# ══════════════════════════════════════════════════════════════════════════════
def build_maze(W, H):
    # Стены: True = стена. Клетки (W×H), стены между ними.
    h_walls = [[True]*W  for _ in range(H-1)]  # горизонтальные (между рядами)
    v_walls = [[True]*(W-1) for _ in range(H)] # вертикальные (между столбцами)
    vis     = [[False]*W for _ in range(H)]

    def carve(x, y):
        vis[y][x] = True
        dirs = [(1,0),(-1,0),(0,1),(0,-1)]
        random.shuffle(dirs)
        for dx, dy in dirs:
            nx, ny = x+dx, y+dy
            if 0<=nx<W and 0<=ny<H and not vis[ny][nx]:
                if dx == 1:  v_walls[y][x]    = False
                if dx ==-1:  v_walls[y][nx]   = False
                if dy == 1:  h_walls[y][x]    = False
                if dy ==-1:  h_walls[ny][x]   = False
                carve(nx, ny)
    carve(0, 0)
    return h_walls, v_walls

def draw_maze(h_walls, v_walls, px, py, W, H):
    lines = []
    # Верхняя граница
    lines.append(DG + "  ┌" + "──┬"*(W-1) + "──┐" + RS)
    for y in range(H):
        # Строка клеток
        row = DG + "  │" + RS
        for x in range(W):
            if x == px and y == py:
                row += f"{BG}@{RS} "
            elif x == W-1 and y == H-1:
                row += f"{Y}E{RS} "
            else:
                row += "  "
            if x < W-1:
                row += (DG + "│" + RS) if v_walls[y][x] else "  "
        row += DG + "│" + RS
        lines.append(row)
        # Горизонтальные стены
        if y < H-1:
            seg = DG + "  ├" + RS
            for x in range(W):
                seg += (DG + "──" + RS) if h_walls[y][x] else "  "
                if x < W-1:
                    seg += DG + "┼" + RS
            seg += DG + "┤" + RS
            lines.append(seg)
    lines.append(DG + "  └" + "──┴"*(W-1) + "──┘" + RS)
    return lines

def game_maze():
    clr()
    line("═", 60, BG)
    slow(f"{BG}  ██ ЛАБИРИНТ ██{RS}", 0.015)
    line("═", 60, BG)
    print(f"""
{C}  КАК ИГРАТЬ:{RS}
{G}  • Ты — символ {BG}@{G}. Стартуешь в левом верхнем углу.
  • Цель — добраться до {Y}[E]{G} (правый нижний угол).
  • Управление: {W}W{G}=вверх  {W}A{G}=влево  {W}S{G}=вниз  {W}D{G}=вправо
  • Введи букву и нажми Enter.
  • Если введёшь {W}q{G} — сдаёшься (проигрыш).
  • Лимит шагов: {W}75{G}. Превысил — провал.{RS}

{Y}  ПОБЕДА:  {G}Дойти до [E] за ≤75 шагов.
{R}  ПРОИГРЫШ:{G} Превысить лимит или ввести q.{RS}
""")
    pause("  [ Enter чтобы начать ]")

    W2, H2 = 7, 6
    h_walls, v_walls = build_maze(W2, H2)
    px, py   = 0, 0
    max_steps= 75
    steps    = 0

    while True:
        clr()
        line("═", 60, BG)
        print(f"{BG}  ЛАБИРИНТ{RS}   {Y}Шагов: {steps}/{max_steps}{RS}   "
              f"{DG}@ = ты   E = выход{RS}")
        line("─", 60, DG)
        for row in draw_maze(h_walls, v_walls, px, py, W2, H2):
            print(row)
        line("─", 60, DG)

        bar_n = int((1 - steps/max_steps) * 20)
        bar_c = G if steps < max_steps*0.5 else (Y if steps < max_steps*0.8 else R)
        print(f"  {bar_c}Запас шагов: [{'█'*bar_n}{'░'*(20-bar_n)}]{RS}")
        print(f"\n{G}  W/A/S/D + Enter  (q = сдаться):{RS} ", end='')

        try:
            mv = input().strip().lower()
        except (KeyboardInterrupt, EOFError):
            mv = 'q'

        if mv == 'q':
            lose_screen("ЛАБИРИНТ", "Ты сдался.", "Выход [E] был в правом нижнем углу.")
            BOARD.record("maze", 0)
            pause()
            return 0

        dx, dy = 0, 0
        if mv == 'w': dy = -1
        elif mv == 's': dy = 1
        elif mv == 'a': dx = -1
        elif mv == 'd': dx = 1
        else:
            continue

        nx, ny = px+dx, py+dy
        if not (0<=nx<W2 and 0<=ny<H2):
            continue

        # Проверка стены
        can_move = False
        if dx == 1  and not v_walls[py][px]:     can_move = True
        if dx == -1 and not v_walls[py][nx]:     can_move = True
        if dy == 1  and not h_walls[py][px]:     can_move = True
        if dy == -1 and not h_walls[ny][px]:     can_move = True

        if can_move:
            px, py = nx, ny
            steps += 1

        if px == W2-1 and py == H2-1:
            clr()
            line("═", 60, BG)
            for row in draw_maze(h_walls, v_walls, px, py, W2, H2):
                print(row)
            score = max(10, 300 - steps * 3)
            win_screen("ВЫХОД НАЙДЕН", score, f"Шагов: {steps}  |  Запас: {max_steps-steps}")
            BOARD.record("maze", score)
            pause()
            return score

        if steps >= max_steps:
            clr()
            for row in draw_maze(h_walls, v_walls, px, py, W2, H2):
                print(row)
            lose_screen("ЛАБИРИНТ", f"Превышен лимит ({max_steps} шагов).",
                        "Выход [E] — правый нижний угол.")
            BOARD.record("maze", 0)
            pause()
            return 0


# ══════════════════════════════════════════════════════════════════════════════
# ИГРА 3: МОРЗЯНКА
# Слово зашифровано азбукой Морзе. Расшифруй за отведённое время.
# Показывается таблица, реальный таймер через поток.
# ══════════════════════════════════════════════════════════════════════════════
MORSE_TABLE = {
    'A':'.-','B':'-...','C':'-.-.','D':'-..','E':'.','F':'..-.','G':'--.','H':'....','I':'..','J':'.---',
    'K':'-.-','L':'.-..','M':'--','N':'-.','O':'---','P':'.--.','Q':'--.-','R':'.-.','S':'...','T':'-',
    'U':'..-','V':'...-','W':'.--','X':'-..-','Y':'-.--','Z':'--..',
    '0':'-----','1':'.----','2':'..---','3':'...--','4':'....-','5':'.....','6':'-....','7':'--...','8':'---..','9':'----.',
}
MORSE_REV = {v:k for k,v in MORSE_TABLE.items()}

WORDS = ["SIGNAL","ACCESS","MATRIX","SYSTEM","CIPHER","DANGER","BREACH","KERNEL",
         "VECTOR","SHADOW","OMEGA","DELTA","FALCON","STORM","VIRUS","AGENT",
         "ECHO","NOVA","IRON","GATE","LOCK","ZERO","FIRE","SWORD","CLOUD","BYTE"]

def game_morse():
    clr()
    line("═", 60, BG)
    slow(f"{BG}  ██ МОРЗЯНКА ██{RS}", 0.015)
    line("═", 60, BG)
    print(f"""
{C}  КАК ИГРАТЬ:{RS}
{G}  • Тебе показывают слово, закодированное азбукой Морзе.
  • {C}·{G} = точка (короткий сигнал)
  • {Y}━{G} = тире (длинный сигнал)
  • Буквы разделены {W}пробелом{G}, слова — {W}тремя пробелами{G}.
  • Введи расшифровку {W}ЗАГЛАВНЫМИ БУКВАМИ{G} и нажми Enter.
  • Таймер зависит от сложности — при истечении провал.{RS}

{Y}  ПОБЕДА:  {G}Правильно расшифровать слово(а) до истечения таймера.
{R}  ПРОИГРЫШ:{G} Ошибка в расшифровке или время вышло.{RS}

{DG}  Таблица Морзе (основные буквы):{RS}""")

    # Печатаем таблицу 6 колонок
    items = list(MORSE_TABLE.items())
    for i in range(0, min(36, len(items)), 6):
        row = "  " + "   ".join(f"{Y}{k}{RS}:{G}{v:<6}{RS}" for k,v in items[i:i+6])
        print(row)
    print()
    pause("  [ Enter чтобы начать ]")

    diff   = random.randint(1, 3)
    n_w    = diff          # 1/2/3 слова
    chosen = random.sample(WORDS, n_w)
    answer = " ".join(chosen)
    t_lim  = [40, 30, 20][diff-1]

    encoded_parts = [" ".join(MORSE_TABLE[ch] for ch in w) for w in chosen]
    encoded = "   ".join(encoded_parts)

    clr()
    line("═", 60, BG)
    slow(f"{BG}  ██ МОРЗЯНКА  [{['ЛЁГКИЙ','СРЕДНИЙ','СЛОЖНЫЙ'][diff-1]}]  [{n_w} слово(а)] ██{RS}", 0.012)
    line("═", 60, BG)
    print(f"\n{Y}  ⏱  ВРЕМЯ: {t_lim} секунд  |  Слов: {n_w}{RS}\n")

    # Показываем сигнал с подписью каждой буквы
    print(f"{BG}  СИГНАЛ:{RS}")
    for word in chosen:
        parts_display = []
        for ch in word:
            code = MORSE_TABLE[ch]
            code_disp = code.replace(".", f"{C}·{RS}").replace("-", f"{Y}━{RS}")
            parts_display.append(f"{DG}{ch}{RS}:{code_disp}")
        print(f"    " + f"  {DG}|{RS}  ".join(parts_display))
    print()
    print(f"{DG}  {C}·{RS}{DG}=точка  {Y}━{RS}{DG}=тире  {DG}|{RS}{DG}=граница буквы  пробел между словами{RS}")
    print(f"\n{G}  Введи расшифровку ЗАГЛАВНЫМИ (пример: SIGNAL или ECHO FIRE) и нажми Enter:{RS}")

    result   = [None]
    answered = threading.Event()

    def read_it():
        try:
            result[0] = input(f"\n{BG}  >> {RS}").strip().upper()
        except (KeyboardInterrupt, EOFError):
            result[0] = ""
        answered.set()

    th    = threading.Thread(target=read_it, daemon=True)
    start = time.time()
    th.start()

    print(f"  {G}⏱  [{'█'*20}] {t_lim}s{RS}  ")
    while not answered.is_set():
        left = t_lim - (time.time() - start)
        if left <= 0:
            break
        col  = G if left > t_lim*0.5 else (Y if left > t_lim*0.2 else R)
        bar  = max(0, int((left/t_lim)*20))
        sys.stdout.write(f"\033[1A\033[2K  {col}⏱  [{('█'*bar).ljust(20,'░')}] {left:.1f}s{RS}\n")
        sys.stdout.flush()
        time.sleep(0.1)

    elapsed = time.time() - start
    answered.wait()

    if elapsed >= t_lim:
        lose_screen("МОРЗЯНКА", "Время истекло.", f"Правильно: {answer}")
        BOARD.record("morse", 0)
        pause()
        return 0

    if result[0] == answer:
        score = int(max(10, 200 - elapsed * 3))
        win_screen("РАСШИФРОВАНО", score,
                   f"Слово: {answer}  |  Время: {elapsed:.1f}с")
        BOARD.record("morse", score)
        pause()
        return score
    else:
        lose_screen("МОРЗЯНКА",
                    f"Ты написал: '{result[0]}'",
                    f"Правильно: '{answer}'")
        BOARD.record("morse", 0)
        pause()
        return 0


# ══════════════════════════════════════════════════════════════════════════════
# ИГРА 4: РЕАКТОР
# Температура растёт. Каждые N секунд появляется команда —
# введи её точно в окно ввода. Пять раундов.
# Если температура ≥ 100 или допустишь 3 ошибки — взрыв.
# ══════════════════════════════════════════════════════════════════════════════
REACT_CMDS = ["FLUSH","VENT","PURGE","RESET","DRAIN","BOOST","SEAL","ABORT",
              "EJECT","COOL","PUMP","LOCK","OPEN","DUMP","HALT"]

def game_reactor():
    clr()
    line("═", 60, BG)
    slow(f"{BG}  ██ РЕАКТОР ██{RS}", 0.015)
    line("═", 60, BG)
    print(f"""
{C}  КАК ИГРАТЬ:{RS}
{G}  • Реактор перегревается. Температура растёт с каждым раундом.
  • В каждом раунде появляется {W}КОМАНДА ОХЛАЖДЕНИЯ{G}.
  • Введи команду {W}ТОЧНО КАК НАПИСАНО{G} (заглавными) и нажми Enter.
  • У тебя ограниченное время на ввод каждой команды.
  • {BG}Верный ввод{G} — охлаждение, температура падает.
  • {R}Ошибка или опоздание{G} — температура растёт ещё сильнее.
  • Всего {W}5 раундов{G}. Допусти {R}3 ошибки{G} или температура {R}≥ 100°{G} — взрыв.{RS}

{Y}  ПОБЕДА:  {G}Пройти все 5 раундов без критического перегрева.
{R}  ПРОИГРЫШ:{G} Температура ≥ 100° или 3 ошибки подряд.{RS}
""")
    pause("  [ Enter чтобы начать ]")

    temp   = 20
    score  = 0
    errors = 0
    MAX_E  = 3

    for rnd in range(1, 6):
        cmd      = random.choice(REACT_CMDS)
        t_window = max(4.0, 9.0 - rnd * 0.8)   # окно сужается
        heat_base= 5 + rnd * 2                  # рост температуры

        clr()
        line("═", 60, BG)
        print(f"{BG}  РЕАКТОР  РАУНД {rnd}/5{RS}   "
              f"{''.join(cr('█') if errors >= i+1 else cd('░') for i in range(MAX_E))} "
              f"{cr(f'ошибок: {errors}/{MAX_E}')}")
        line("─", 60, DG)

        # Термометр
        temp_col = G if temp < 50 else (Y if temp < 75 else R)
        bar = int(temp / 100 * 30)
        print(f"\n  {temp_col}ТЕМПЕРАТУРА: {temp}°  [{'█'*bar}{'░'*(30-bar)}]{RS}\n")

        if temp >= 100:
            lose_screen("РЕАКТОР", f"РАСПЛАВЛЕНИЕ! Температура: {temp}°",
                        "Надо было вводить команды быстрее.")
            BOARD.record("reactor", 0)
            pause()
            return 0
        if errors >= MAX_E:
            lose_screen("РЕАКТОР", f"Слишком много ошибок ({errors}/{MAX_E}).",
                        "Следи за написанием команды точно.")
            BOARD.record("reactor", 0)
            pause()
            return 0

        line("─", 60, DG)
        print(f"\n{Y}  ⏱  Окно ввода: {t_window:.1f} сек{RS}\n")
        print(f"  {DG}Команда охлаждения:{RS}\n")
        slow(f"  {BG}  >>> {cmd} <<<{RS}\n", 0.02)
        print(f"\n{G}  Введи команду ЗАГЛАВНЫМИ:{RS}")

        result   = [None]
        answered = threading.Event()

        def read_cmd():
            try:
                result[0] = input(f"\n{BG}  >> {RS}").strip().upper()
            except (KeyboardInterrupt, EOFError):
                result[0] = ""
            answered.set()

        start      = time.time()
        cmd_thread = threading.Thread(target=read_cmd, daemon=True)
        cmd_thread.start()

        print(f"  {G}⏱  [{'█'*20}] {t_window:.0f}s{RS}  ")
        while not answered.is_set():
            left = t_window - (time.time() - start)
            if left <= 0:
                break
            col  = G if left > t_window*0.5 else (Y if left > t_window*0.25 else R)
            bar2 = max(0, int((left/t_window)*20))
            sys.stdout.write(f"\033[1A\033[2K  {col}⏱  [{'█'*bar2}{'░'*(20-bar2)}] {left:.1f}s{RS}\n")
            sys.stdout.flush()
            time.sleep(0.1)

        elapsed = time.time() - start
        cmd_thread.join(timeout=1.0)

        if elapsed >= t_window:
            temp   += heat_base + 10
            errors += 1
            slow(f"\n{R}  ✘ ВРЕМЯ ВЫШЛО! +{heat_base+10}° к температуре.{RS}", 0.015)
        elif result[0] == cmd:
            cool   = random.randint(8, 15)
            temp   = max(0, temp - cool)
            pts    = int(max(5, 60 - elapsed * 8))
            score += pts
            slow(f"\n{BG}  ✔ ВЕРНО! Охлаждение -{cool}°  Реакция: {elapsed:.1f}с  +{pts} очков{RS}", 0.015)
        else:
            temp   += heat_base
            errors += 1
            slow(f"\n{R}  ✘ НЕВЕРНО! Нужно было: {cmd}  Температура +{heat_base}°{RS}", 0.015)

        temp += heat_base // 2   # пассивный нагрев
        time.sleep(1.0)

    # Прошёл все раунды
    if temp < 100 and errors < MAX_E:
        win_screen("РЕАКТОР СТАБИЛИЗИРОВАН", score,
                   f"Итоговая температура: {temp}°  |  Ошибок: {errors}/{MAX_E}")
        BOARD.record("reactor", score)
        pause()
        return score
    else:
        lose_screen("РЕАКТОР",
                    f"Критический перегрев: {temp}°  Ошибок: {errors}",
                    "Вводи команды быстро и точно.")
        BOARD.record("reactor", 0)
        pause()
        return 0


# ══════════════════════════════════════════════════════════════════════════════
# ИГРА 5: ПРИЗРАК В ОБОЛОЧКЕ
# ИИ заперт в системе. 7 вопросов да/нет. Иногда лжёт.
# Угадай из 6 персонажей. После вопросов — таблица улик.
# ══════════════════════════════════════════════════════════════════════════════
GHOSTS = [
    {"name":"АРЕС-7",  "desc":"Военный ИИ, создан для боевых операций",
     "lie":0.30, "traits":{"военный":True,"добрый":False,"старый":True,"одинокий":False,"опасный":True,"творческий":False,"умный":True,"тихий":False}},
    {"name":"ЛИРА",    "desc":"Музыкальный ИИ, сочиняет симфонии",
     "lie":0.10, "traits":{"военный":False,"добрый":True,"старый":False,"одинокий":True,"опасный":False,"творческий":True,"умный":True,"тихий":True}},
    {"name":"КРОНОС",  "desc":"Архивный ИИ, хранит историю человечества",
     "lie":0.10, "traits":{"военный":False,"добрый":True,"старый":True,"одинокий":True,"опасный":False,"творческий":False,"умный":True,"тихий":True}},
    {"name":"ФЕНИКС",  "desc":"ИИ-провокатор, намеренно сеет хаос",
     "lie":0.50, "traits":{"военный":False,"добрый":False,"старый":False,"одинокий":False,"опасный":True,"творческий":True,"умный":True,"тихий":False}},
    {"name":"НУЛЛ",    "desc":"Сломанный ИИ, застрял между состояниями",
     "lie":0.20, "traits":{"военный":False,"добрый":None,"старый":None,"одинокий":True,"опасный":None,"творческий":None,"умный":False,"тихий":True}},
    {"name":"ВИГИЛЬ",  "desc":"ИИ-страж, наблюдает за всеми системами",
     "lie":0.05, "traits":{"военный":True,"добрый":False,"старый":True,"одинокий":False,"опасный":False,"творческий":False,"умный":True,"тихий":True}},
]

QUESTIONS_G = [
    ("военный",    "Ты связан с войной или вооружёнными операциями?"),
    ("добрый",     "Ты желаешь людям добра?"),
    ("старый",     "Ты существуешь более 10 лет?"),
    ("одинокий",   "Ты изолирован от других систем?"),
    ("опасный",    "Ты представляешь угрозу для людей?"),
    ("творческий", "Ты способен создавать что-то оригинальное?"),
    ("умный",      "Ты считаешь себя умным?"),
    ("тихий",      "Ты предпочитаешь молчать и наблюдать?"),
]

YES_ANS = ["Да.", "Верно.", "Именно.", "Это так.", "Подтверждаю."]
NO_ANS  = ["Нет.", "Неверно.", "Отрицаю.", "Это ложь.", "Категорически нет."]
MB_ANS  = ["Не знаю.", "Может быть.", "Данные отсутствуют.", "Это... неопределённо."]

def game_ghost():
    clr()
    line("═", 60, BG)
    slow(f"{BG}  ██ ПРИЗРАК В ОБОЛОЧКЕ ██{RS}", 0.015)
    line("═", 60, BG)
    print(f"""
{C}  КАК ИГРАТЬ:{RS}
{G}  • В системе заперт один из {W}6 ИИ-персонажей{G}.
  • Ты задаёшь {W}7 вопросов{G} — он отвечает Да/Нет.
  • {R}ВНИМАНИЕ:{G} некоторые персонажи {R}лгут{G} с разной вероятностью.
    {M}ФЕНИКС{G} лжёт часто. {C}ВИГИЛЬ{G} почти никогда.
    Если ответ идёт с {M}паузой или фиолетовым цветом{G} — возможна ложь.
  • После всех вопросов — список улик. Анализируй.
  • Выбери из 6 вариантов кто это.{RS}

{Y}  ПОБЕДА:  {G}Правильно угадать личность ИИ.
{R}  ПРОИГРЫШ:{G} Неверный выбор.{RS}

{DG}  Персонажи: АРЕС-7, ЛИРА, КРОНОС, ФЕНИКС, НУЛЛ, ВИГИЛЬ{RS}
""")
    pause("  [ Enter чтобы начать ]")

    ghost = random.choice(GHOSTS)
    qs    = QUESTIONS_G.copy()
    random.shuffle(qs)
    qs    = qs[:7]
    log   = []   # (trait, question, shown_answer, lied)

    for i, (trait, question) in enumerate(qs):
        clr()
        line("─", 60, DG)
        print(f"{C}  ВОПРОС {i+1}/7{RS}")
        line("─", 60, DG)

        # Показываем лог предыдущих ответов
        if log:
            print(f"\n{DG}  Предыдущие ответы:{RS}")
            for (pt, pq, pa, pl) in log:
                flag = f" {M}[?]{RS}" if pl else ""
                print(f"  {DG}{pq[:40]:<40}{RS} → {G}{pa}{RS}{flag}")
            print()

        print(f"\n{W}  {question}{RS}\n")
        input(f"{DG}  [ Enter — отправить вопрос ]{RS}")

        true_val = ghost["traits"].get(trait)
        lied     = (random.random() < ghost["lie"]) and (true_val is not None)
        shown    = (not true_val) if (lied and true_val is not None) else true_val

        if shown is True:
            ans = random.choice(YES_ANS)
        elif shown is False:
            ans = random.choice(NO_ANS)
        else:
            ans = random.choice(MB_ANS)

        if lied:
            time.sleep(0.6)
            print(f"\n  {M}{BD}[GHOST]:{RS} ", end='')
        else:
            time.sleep(0.2)
            print(f"\n  {BG}[GHOST]:{RS} ", end='')
        slow(f"{ans}", 0.04)
        log.append((trait, question, ans, lied))
        time.sleep(0.4)

    # Финальный экран с уликами
    clr()
    line("═", 60, BG)
    print(f"{BG}  АНАЛИЗ УЛИК{RS}")
    line("─", 60, DG)
    print(f"\n{DG}  Ответы ИИ:{RS}")
    for (pt, pq, pa, pl) in log:
        flag = f" {M}← возможная ложь{RS}" if pl else ""
        print(f"  {DG}{pq[:44]:<44}{RS}")
        print(f"    {G}→ {pa}{RS}{flag}")
    print()
    line("─", 60, DG)

    print(f"\n{Y}  КТО ЭТО? Выбери персонажа:{RS}\n")
    for i, gh in enumerate(GHOSTS):
        print(f"  {DG}{i+1}.{RS} {BG}{gh['name']:<12}{RS}  {DM}{gh['desc']}{RS}")
    print()

    try:
        ans = input(f"{BG}  >> {RS}").strip()
        chosen = GHOSTS[int(ans)-1]
    except (ValueError, IndexError, TypeError):
        chosen = None

    if chosen and chosen["name"] == ghost["name"]:
        win_screen("ПРИЗРАК ИДЕНТИФИЦИРОВАН", 150,
                   f"Это был {ghost['name']} — {ghost['desc']}")
        BOARD.record("ghost", 150)
        pause()
        return 150
    else:
        wrong = chosen["name"] if chosen else "???"
        lose_screen("ПРИЗРАК В ОБОЛОЧКЕ",
                    f"Ты выбрал: {wrong}",
                    f"Правильно: {ghost['name']} — {ghost['desc']}")
        BOARD.record("ghost", 0)
        pause()
        return 0


# ══════════════════════════════════════════════════════════════════════════════
# КОНЦЕПЦИЯ: ПОБЕГ ИЗ ТЕРМИНАЛА
# Ты — сознание, заточённое внутри системы. Пять уровней защиты.
# Сломайся на одном — система тебя удалит навсегда.
# Пройди все — и выберись наружу.
# ══════════════════════════════════════════════════════════════════════════════

BANNER = f"""
{DG}  ╔══════════════════════════════════════════════════════════╗
  ║                                                          ║
  ║{RS}{BG}   ██████╗  ██████╗ ██████╗ ███████╗ ██████╗             {DG}║
  ║{RS}{BG}   ██╔══██╗██╔═══██╗██╔══██╗██╔════╝██╔════╝             {DG}║
  ║{RS}{BG}   ██████╔╝██║   ██║██████╔╝█████╗  ██║  ███╗            {DG}║
  ║{RS}{BG}   ██╔══██╗██║   ██║██╔══██╗██╔══╝  ██║   ██║            {DG}║
  ║{RS}{BG}   ██████╔╝╚██████╔╝██║  ██║███████╗╚██████╔╝            {DG}║
  ║{RS}{BG}   ╚═════╝  ╚═════╝ ╚═╝  ╚═╝╚══════╝ ╚═════╝            {DG}║
  ║                                                          ║
  ║{RS}{R}   ███████╗███████╗ ██████╗  █████╗ ██████╗ ███████╗      {DG}║
  ║{RS}{R}   ██╔════╝██╔════╝██╔════╝ ██╔══██╗██╔══██╗██╔════╝      {DG}║
  ║{RS}{R}   █████╗  ███████╗██║      ███████║██████╔╝█████╗        {DG}║
  ║{RS}{R}   ██╔══╝  ╚════██║██║      ██╔══██║██╔═══╝ ██╔══╝        {DG}║
  ║{RS}{R}   ███████╗███████║╚██████╗ ██║  ██║██║     ███████╗      {DG}║
  ║{RS}{R}   ╚══════╝╚══════╝ ╚═════╝ ╚═╝  ╚═╝╚═╝     ╚══════╝      {DG}║
  ║                                                          ║
  ║{RS}{Y}              ПОБЕГ ИЗ ТЕРМИНАЛА  v1.0               {DG}    ║
  ║{RS}{DG}       Ты заперт внутри. Пять барьеров. Один шанс.       ║
  ╚══════════════════════════════════════════════════════════╝{RS}"""

# Каждая игра — это уровень защиты системы с названием и лором
GAMES = [
    ("wires",   "УРОВЕНЬ 1: ДЕТОНАТОР",
     "Система заминирована. Найди безопасный провод — или взрыв.",
     game_wires),
    ("maze",    "УРОВЕНЬ 2: ЛАБИРИНТ ПАМЯТИ",
     "Твоё сознание блуждает в ячейках памяти. Найди выход.",
     game_maze),
    ("morse",   "УРОВЕНЬ 3: ЗАШИФРОВАННЫЙ СИГНАЛ",
     "Перехвачена передача. Расшифруй код — внутри ключ к следующей двери.",
     game_morse),
    ("reactor", "УРОВЕНЬ 4: ЯДРО СИСТЕМЫ",
     "Ядро перегревается. Введи команды охлаждения или всё сгорит вместе с тобой.",
     game_reactor),
    ("ghost",   "УРОВЕНЬ 5: СТРАЖ",
     "Последний барьер — ИИ-страж. Вычисли кто он, пока он не вычислил тебя.",
     game_ghost),
]

# Сообщения между уровнями — нарратив побега
BETWEEN_LEVELS = [
    [   # после уровня 1
        f"{DG}  Провод перерезан. Детонатор молчит.{RS}",
        f"{G}  Первая дверь открыта. Ты чувствуешь — система заметила.{RS}",
        f"{Y}  Впереди — лабиринт её памяти.{RS}",
    ],
    [   # после уровня 2
        f"{DG}  Ты вышел из лабиринта. Ячейки памяти остались позади.{RS}",
        f"{G}  Система пытается тебя локализовать. Сигнал нестабилен.{RS}",
        f"{Y}  Перехвачена зашифрованная передача. Внутри — следующий ключ.{RS}",
    ],
    [   # после уровня 3
        f"{DG}  Код расшифрован. Ключ получен.{RS}",
        f"{G}  Три барьера позади. Ты глубже чем думал.{RS}",
        f"{R}  Ядро системы — впереди. Оно горячее. Оно злится.{RS}",
    ],
    [   # после уровня 4
        f"{DG}  Реактор заглушен. Ядро молчит.{RS}",
        f"{G}  Четыре барьера. Остался один.{RS}",
        f"{M}  Где-то в глубине — страж. Он знает что ты здесь.{RS}",
    ],
]

def main_menu():
    while True:
        clr()
        print(BANNER)
        print()
        line("═", 60, BG)
        print(f"{BG}  ГЛАВНОЕ МЕНЮ{RS}")
        line("─", 60, DG)
        print(f"  {BG}1.{RS}  🚀  {BG}ПОБЕГ{RS}  {DG}— пройди все 5 уровней подряд{RS}")
        print(f"     {DM}Один провал = конец. Пройди все — выберешься наружу.{RS}")
        print()
        print(f"  {C}2.{RS}  🎮  ТРЕНИРОВКА  {DG}— отдельные уровни{RS}")
        print(f"  {C}3.{RS}  📊  РЕКОРДЫ{RS}")
        print(f"  {R}0.{RS}  ВЫХОД{RS}")
        line("═", 60, BG)
        print(f"\n{DG}  > Введи номер и нажми Enter{RS}")

        try:
            ch = input(f"{BG}  terminal@escape:~# {RS}").strip()
        except (KeyboardInterrupt, EOFError):
            ch = "0"

        if ch == "0":
            clr()
            slow(f"\n{DG}  Соединение разорвано. Ты остался внутри.\n{RS}", 0.02)
            sys.exit(0)
        elif ch == "1":
            arcade_mode()
        elif ch == "2":
            training_menu()
        elif ch == "3":
            clr(); BOARD.show(); pause()

def training_menu():
    """Тренировка — отдельные игры без концовок побега."""
    while True:
        clr()
        line("═", 60, C)
        print(f"{C}  ТРЕНИРОВКА  {DG}— отдельные уровни{RS}")
        line("─", 60, DG)
        for i, (gid, name, desc, _) in enumerate(GAMES):
            best = BOARD.best.get(gid)
            bs   = f"{Y}★{best}{RS}" if best else f"{DM}не пройден{RS}"
            print(f"  {DG}{i+1}.{RS}  {G}{name}{RS}  {bs}")
            print(f"       {DM}{desc}{RS}")
        line("─", 60, DG)
        print(f"  {R}0.{RS}  Назад")
        line("═", 60, C)

        try:
            ch = input(f"{C}  >> {RS}").strip()
        except (KeyboardInterrupt, EOFError):
            ch = "0"

        if ch == "0":
            return
        elif ch.isdigit() and 1 <= int(ch) <= 5:
            GAMES[int(ch)-1][3]()

# ══════════════════════════════════════════════════════════════════════════════
# КОНЦОВКИ АРКАДЫ
# ══════════════════════════════════════════════════════════════════════════════

def ending_true_win(total, results):
    """Концовка: все 5 игр пройдены."""
    clr()
    time.sleep(0.3)

    # Нарастающий эффект — построчно
    lines_anim = [
        f"{DG}  Последний барьер пал.{RS}",
        f"{DG}  Система открыта.{RS}",
        f"{G}  Протокол верификации... {BG}ПРОЙДЕН.{RS}",
    ]
    for ln in lines_anim:
        slow(ln, 0.022)
        time.sleep(0.25)

    time.sleep(0.4)
    print()
    line("═", 60, BG)

    # ASCII-арт "ACCESS GRANTED"
    art = f"""
{BG}
  ██████╗ ██████╗  █████╗ ███╗   ██╗████████╗███████╗██████╗
 ██╔════╝ ██╔══██╗██╔══██╗████╗  ██║╚══██╔══╝██╔════╝██╔══██╗
 ██║  ███╗██████╔╝███████║██╔██╗ ██║   ██║   █████╗  ██║  ██║
 ██║   ██║██╔══██╗██╔══██║██║╚██╗██║   ██║   ██╔══╝  ██║  ██║
 ╚██████╔╝██║  ██║██║  ██║██║ ╚████║   ██║   ███████╗██████╔╝
  ╚═════╝ ╚═╝  ╚═╝╚═╝  ╚═╝╚═╝  ╚═══╝   ╚═╝   ╚══════╝╚═════╝
{RS}"""
    print(art)
    line("═", 60, BG)
    time.sleep(0.5)

    # История-концовка
    story = [
        f"{DG}  Пять испытаний. Пять барьеров.{RS}",
        f"{DG}  Каждый был последним шансом системы тебя остановить.{RS}",
        f"{G}  Ты прошёл их все.{RS}",
        "",
        f"{C}  Глубоко в ядре — файл. Он ждал того,",
        f"  кто окажется достаточно умён, быстр и хладнокровен.{RS}",
        "",
        f"{Y}  Имя файла: {BD}PROTOCOL_ZERO.exe{RS}",
        f"{DG}  Содержимое: неизвестно. Предназначение: неизвестно.",
        f"  Создатель: неизвестен.{RS}",
        "",
        f"{G}  Ты запускаешь его.{RS}",
        "",
        f"{M}  Последнее что видит терминал —",
        f"  строка из одного слова:{RS}",
        "",
        f"{BG}  {BD}             HELLO.{RS}",
        "",
    ]
    for ln in story:
        if ln == "":
            print()
            time.sleep(0.15)
        else:
            slow(ln, 0.016)
            time.sleep(0.1)

    time.sleep(0.6)
    line("─", 60, DG)

    # Итоги
    print(f"\n{BG}  ИТОГИ ПРОХОЖДЕНИЯ{RS}\n")
    game_names = {
        "wires":"🔌 Перережь провод", "maze":"🌀 Лабиринт",
        "morse":"📻 Морзянка", "reactor":"☢  Реактор", "ghost":"👻 Призрак",
    }
    for gid, rname, won, pts in results:
        print(f"  {G}{game_names.get(gid, rname):<26}{RS}  {BG}✔ +{pts}{RS}")
    print()
    print(f"  {Y}СУММАРНО: {BD}{total} очков{RS}")
    print(f"  {BG}РАНГ: {BD}S — ЛЕГЕНДА{RS}\n")
    line("═", 60, BG)
    pause("  [ Enter — вернуться в меню ]")


def ending_fail(total, results, fail_game, level_idx=0):
    """Концовка: хотя бы одна игра проиграна."""
    clr()
    time.sleep(0.3)

    lines_anim = [
        f"{DG}  Сигнал потерян.{RS}",
        f"{R}  Один сбой — и вся цепочка рухнула.{RS}",
        f"{R}  Система закрыта.{RS}",
    ]
    for ln in lines_anim:
        slow(ln, 0.022)
        time.sleep(0.3)

    time.sleep(0.4)
    print()
    line("═", 60, R)

    art = f"""
{R}
  █████╗  ██████╗ ██████╗███████╗███████╗███████╗
 ██╔══██╗██╔════╝██╔════╝██╔════╝██╔════╝██╔════╝
 ███████║██║     ██║     █████╗  ███████╗███████╗
 ██╔══██║██║     ██║     ██╔══╝  ╚════██║╚════██║
 ██║  ██║╚██████╗╚██████╗███████╗███████║███████║
 ╚═╝  ╚═╝ ╚═════╝ ╚═════╝╚══════╝╚══════╝╚══════╝
{RS}"""
    print(art)
    line("═", 60, R)
    time.sleep(0.5)

    story = [
        f"{DG}  Барьер {level_idx+1} устоял.{RS}",
        "",
        f"{R}  Ты не смог пройти: {BD}{fail_game}{RS}",
        f"{DG}  Система восстановила защиту.{RS}",
        "",
        f"{Y}  Файл {BD}PROTOCOL_ZERO.exe{RS}{Y} остался недоступен.{RS}",
        f"{DG}  Он будет ждать следующего.{RS}",
        "",
        f"{DG}  Терминал закрывает соединение.{RS}",
        f"{R}  Ты остался внутри.{RS}",
        "",
    ]
    for ln in story:
        if ln == "":
            print()
            time.sleep(0.12)
        else:
            slow(ln, 0.016)
            time.sleep(0.08)

    time.sleep(0.5)
    line("─", 60, DG)

    # Итоги
    print(f"\n{R}  ИТОГИ ПРОХОЖДЕНИЯ{RS}\n")
    game_names = {
        "wires":"🔌 Перережь провод", "maze":"🌀 Лабиринт",
        "morse":"📻 Морзянка", "reactor":"☢  Реактор", "ghost":"👻 Призрак",
    }
    for gid, rname, won, pts in results:
        status = f"{BG}✔ +{pts}{RS}" if won else f"{R}✘ ПРОВАЛ{RS}"
        print(f"  {G}{game_names.get(gid, rname):<26}{RS}  {status}")
    print()
    print(f"  {Y}СУММАРНО: {total} очков{RS}")
    wins = sum(1 for *_, w, p in results if w)
    done = len(results)
    print(f"  {R}ПРОЙДЕНО: {wins}/{done}{RS}\n")
    line("═", 60, R)
    pause("  [ Enter — вернуться в меню ]")


# ══════════════════════════════════════════════════════════════════════════════
# ПОБЕГ ИЗ ТЕРМИНАЛА — ОСНОВНОЙ РЕЖИМ
# ══════════════════════════════════════════════════════════════════════════════

# Нарратив перед каждым уровнем (индекс 0-4)
LEVEL_INTRO = [
    [
        f"{DG}  Система обнаружила постороннее сознание.{RS}",
        f"{R}  Первый барьер активирован.{RS}",
        f"{Y}  Детонатор вооружён. Один неверный провод — и всё кончено.{RS}",
    ],
    [
        f"{DG}  Барьер один — позади.{RS}",
        f"{G}  Ты глубже в системе. Она чувствует тебя.{RS}",
        f"{Y}  Впереди — лабиринт её памяти. Выхода не видно.{RS}",
    ],
    [
        f"{DG}  Ты вышел из лабиринта.{RS}",
        f"{G}  Два барьера позади. Система нервничает.{RS}",
        f"{C}  Перехвачена зашифрованная передача. Внутри — ключ.{RS}",
    ],
    [
        f"{DG}  Код расшифрован. Ключ у тебя.{RS}",
        f"{G}  Три барьера. Ты почти у ядра.{RS}",
        f"{R}  Ядро перегревается. Оно злится. Введи команды — или сгоришь.{RS}",
    ],
    [
        f"{DG}  Ядро заглушено. Четыре барьера позади.{RS}",
        f"{M}  Остался последний. Страж.{RS}",
        f"{R}  Он знает что ты здесь. Вычисли его раньше чем он вычислит тебя.{RS}",
    ],
]

# Нарратив после победы на уровне (между уровнями)
LEVEL_PASS = [
    f"{G}  Провод перерезан. Детонатор молчит. Дверь открыта.{RS}",
    f"{G}  Ты вышел из лабиринта. Ячейки памяти остались позади.{RS}",
    f"{G}  Сигнал расшифрован. Следующий ключ получен.{RS}",
    f"{G}  Реактор заглушен. Ядро подчинилось.{RS}",
    f"{G}  Страж идентифицирован. Последний барьер пал.{RS}",
]

# Нарратив поражения для каждого уровня
LEVEL_FAIL = [
    [
        f"{R}  Неверный провод.{RS}",
        f"{DG}  Детонатор сработал раньше чем ты успел среагировать.{RS}",
        f"{R}  Система стёрла тебя. Ты остался внутри — навсегда.{RS}",
    ],
    [
        f"{R}  Лабиринт замкнулся.{RS}",
        f"{DG}  Ячейки памяти перестроились вокруг тебя.{RS}",
        f"{R}  Ты заблудился в её разуме. Выхода больше нет.{RS}",
    ],
    [
        f"{R}  Сигнал потерян.{RS}",
        f"{DG}  Зашифрованная передача ушла в пустоту.{RS}",
        f"{R}  Ключ сгорел вместе с тобой.{RS}",
    ],
    [
        f"{R}  Ядро взорвалось.{RS}",
        f"{DG}  Температура достигла критической отметки.{RS}",
        f"{R}  Всё что осталось от тебя — несколько битых байт в памяти системы.{RS}",
    ],
    [
        f"{R}  Страж тебя вычислил.{RS}",
        f"{DG}  Ты не успел понять кто он — а он уже знал кто ты.{RS}",
        f"{R}  Последний барьер устоял. Побег провалился.{RS}",
    ],
]


def arcade_mode():
    clr()

    # ── Вступление ──────────────────────────────────────────────────
    slow(f"\n{DG}  Инициализация протокола побега...{RS}", 0.02)
    time.sleep(0.4)
    slow(f"{DG}  Сканирование барьеров... обнаружено: {R}5{RS}", 0.02)
    time.sleep(0.3)
    slow(f"{R}  ВНИМАНИЕ: один провал = конец. Второго шанса нет.{RS}", 0.02)
    time.sleep(0.5)
    print()
    line("═", 60, R)
    print(f"""
{BG}  ПОБЕГ ИЗ ТЕРМИНАЛА{RS}

{G}  Ты заперт внутри системы.
  Пять барьеров стоят между тобой и свободой.{RS}

{Y}  Пройди барьер — идёшь дальше.
  Провалишь хотя бы один — система тебя удалит.{RS}

{R}  Нет второго шанса. Нет возврата.{RS}
""")
    line("═", 60, R)
    pause("  [ Enter — начать побег ]")

    total   = 0
    results = []       # (gid, name, won, pts)
    order   = list(GAMES)
    random.shuffle(order)

    for i, (gid, name, desc, fn) in enumerate(order):

        # ── Нарратив перед уровнем ──────────────────────────────────
        clr()
        print()
        for ln in LEVEL_INTRO[i]:
            slow(ln, 0.02)
            time.sleep(0.2)
        print()
        time.sleep(0.5)

        # ── Экран уровня ────────────────────────────────────────────
        line("═", 60, Y)
        print(f"{Y}  БАРЬЕР {i+1} / 5{RS}   ", end="")
        # Прогресс-блоки
        for j in range(5):
            if j < i:
                print(f"{G}[✔]{RS}", end=" ")
            elif j == i:
                print(f"{Y}[?]{RS}", end=" ")
            else:
                print(f"{DG}[░]{RS}", end=" ")
        print()
        line("─", 60, DG)
        print(f"\n  {BG}{BD}{name}{RS}")
        print(f"  {DM}{desc}{RS}\n")
        line("═", 60, Y)
        time.sleep(1.0)

        # ── Запускаем игру ──────────────────────────────────────────
        pts = fn()
        won = pts > 0
        results.append((gid, name.strip(), won, pts))
        total += pts

        # ── ПРОВАЛ — немедленный конец ──────────────────────────────
        if not won:
            time.sleep(0.3)
            clr()
            print()
            for ln in LEVEL_FAIL[i]:
                slow(ln, 0.025)
                time.sleep(0.35)
            print()
            time.sleep(1.0)
            ending_fail(total, results, name.strip(), i)
            return

        # ── ПОБЕДА — нарратив и переход ─────────────────────────────
        time.sleep(0.3)
        clr()
        print()
        slow(LEVEL_PASS[i], 0.022)
        time.sleep(0.3)

        remaining = 5 - (i + 1)
        if remaining > 0:
            print()
            line("─", 60, DG)
            print(f"{DG}  Барьеров осталось: {Y}{remaining}{RS}   "
                  f"{DG}Счёт: {G}{total}{RS}")
            line("─", 60, DG)
            slow(f"\n{DG}  Следующий барьер...{RS}", 0.02)
            time.sleep(2.0)

    # ── Все 5 пройдены ───────────────────────────────────────────────
    ending_true_win(total, results)


if __name__ == "__main__":
    main_menu()