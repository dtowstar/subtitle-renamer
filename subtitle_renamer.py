# -*- coding: utf-8 -*-
"""字幕批次改名工具：把字幕檔改成與最相近的影片同名。"""
import os
import re
import json
import difflib
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

VIDEO_EXT = {".mp4", ".mkv", ".avi", ".mov", ".wmv", ".flv", ".m4v", ".ts", ".webm", ".rmvb"}
SUB_EXT = {".ass", ".srt", ".ssa", ".sub", ".vtt", ".idx", ".sup"}
# 常見語言後綴，例如 xxx.chs.ass / xxx.zh-TW.srt
LANG_RE = re.compile(
    r"\.(chs|cht|sc|tc|gb|big5|jp|jpn|eng|en|zh|zh-cn|zh-tw|zh-hans|zh-hant|"
    r"chs&jpn|cht&jpn|jpsc|jptc|default|forced)$", re.I)

EP_PATTERNS = [
    re.compile(r"s\d{1,2}\s*e(\d{1,4})", re.I),          # S01E02
    re.compile(r"第\s*(\d{1,4})\s*[話话集回]"),            # 第02話
    re.compile(r"(?<![a-z])(?:ep|e)\s*(\d{1,4})\b", re.I),  # EP02 / E02
    re.compile(r"\[(\d{1,4})(?:v\d)?\]"),                  # [02] / [02v2]
    re.compile(r"\s-\s(\d{1,4})(?:v\d)?\b"),               # " - 02"
]


def split_lang(stem):
    """回傳 (主檔名, 語言後綴 例如 '.chs' 或 '')"""
    m = LANG_RE.search(stem)
    if m:
        return stem[:m.start()], m.group(0)
    return stem, ""


def episode_of(name):
    name = name.replace("_", " ").replace(".", " ")
    for p in EP_PATTERNS:
        m = p.search(name)
        if m:
            return int(m.group(1))
    # 退而求其次：取不像年份/解析度的獨立數字
    nums = [int(n) for n in re.findall(r"(?<![\dxXpP])(\d{1,3})(?![\dpP])", name)]
    nums = [n for n in nums if n not in (264, 265)]
    return nums[-1] if len(nums) == 1 else None


def normalize(name):
    name = re.sub(r"[\[\]\(\)【】_.\-]", " ", name.lower())
    return re.sub(r"\s+", " ", name).strip()


def score(video_stem, sub_stem):
    ve, se = episode_of(video_stem), episode_of(sub_stem)
    sim = difflib.SequenceMatcher(None, normalize(video_stem), normalize(sub_stem)).ratio()
    if ve is not None and se is not None:
        return 0.6 + 0.4 * sim if ve == se else sim * 0.3
    return sim


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("字幕批次改名工具")
        self.geometry("1100x620")
        base = getattr(__import__("sys"), "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
        try:
            self.iconbitmap(os.path.join(base, "icon.ico"))
        except tk.TclError:
            pass
        self.folder = ""
        self.videos, self.subs = [], []
        self.pairs = {}  # video -> sub 或 None

        top = ttk.Frame(self, padding=8)
        top.pack(fill="x")
        ttk.Button(top, text="選擇資料夾", command=self.choose).pack(side="left")
        self.path_var = tk.StringVar(value="（尚未選擇）")
        ttk.Label(top, textvariable=self.path_var).pack(side="left", padx=8)

        opt = ttk.Frame(self, padding=(8, 0))
        opt.pack(fill="x")
        self.keep_lang = tk.BooleanVar(value=True)
        self.recursive = tk.BooleanVar(value=False)
        self.min_score = tk.DoubleVar(value=0.35)
        ttk.Checkbutton(opt, text="保留語言後綴（.chs/.cht 等）", variable=self.keep_lang,
                        command=self.refresh).pack(side="left")
        ttk.Checkbutton(opt, text="包含子資料夾", variable=self.recursive,
                        command=self.scan).pack(side="left", padx=12)
        ttk.Label(opt, text="最低相似度：").pack(side="left")
        ttk.Spinbox(opt, from_=0.0, to=1.0, increment=0.05, width=5,
                    textvariable=self.min_score, command=self.match).pack(side="left")

        cols = ("video", "sub", "new", "score", "status")
        self.tree = ttk.Treeview(self, columns=cols, show="headings")
        for c, t, w in zip(cols, ("影片", "目前字幕", "改名後", "相似度", "狀態"),
                           (300, 300, 300, 60, 100)):
            self.tree.heading(c, text=t)
            self.tree.column(c, width=w, anchor="w" if c not in ("score", "status") else "center")
        self.tree.tag_configure("ok", foreground="#1a7f37")
        self.tree.tag_configure("same", foreground="#666666")
        self.tree.tag_configure("miss", foreground="#cf222e", background="#ffecec")
        self.tree.tag_configure("orphan", foreground="#9a6700", background="#fff8e1")
        sb = ttk.Scrollbar(self, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.pack(side="left", fill="both", expand=True, padx=(8, 0), pady=8)
        sb.pack(side="left", fill="y", pady=8)
        self.tree.bind("<Double-1>", self.edit_pair)

        bottom = ttk.Frame(self, padding=8)
        bottom.place(relx=1.0, rely=1.0, anchor="se")
        self.summary = tk.StringVar()
        ttk.Label(self, textvariable=self.summary, padding=8).place(relx=0, rely=1.0, anchor="sw")
        ttk.Button(bottom, text="復原上次改名", command=self.undo).pack(side="right", padx=4)
        ttk.Button(bottom, text="開始改名", command=self.rename).pack(side="right", padx=4)
        ttk.Button(bottom, text="重新掃描", command=self.scan).pack(side="right", padx=4)
        self.tree.pack_configure(pady=(8, 50))
        sb.pack_configure(pady=(8, 50))

        ttk.Label(self, text="提示：雙擊影片列可手動指定字幕", foreground="#666").place(
            relx=0.5, rely=1.0, anchor="s", y=-14)

    # ---------- 掃描與配對 ----------
    def choose(self):
        d = filedialog.askdirectory()
        if d:
            self.folder = d
            self.path_var.set(d)
            self.scan()

    def list_files(self):
        out = []
        if self.recursive.get():
            for root, _, files in os.walk(self.folder):
                out += [os.path.join(root, f) for f in files]
        else:
            out = [os.path.join(self.folder, f) for f in os.listdir(self.folder)]
        return [f for f in out if os.path.isfile(f)]

    def scan(self):
        if not self.folder:
            return
        files = self.list_files()
        self.videos = sorted(f for f in files if os.path.splitext(f)[1].lower() in VIDEO_EXT)
        self.subs = sorted(f for f in files if os.path.splitext(f)[1].lower() in SUB_EXT)
        self.match()

    def match(self):
        try:
            th = float(self.min_score.get())
        except (tk.TclError, ValueError):
            th = 0.35
        cands = []
        for v in self.videos:
            vs = os.path.splitext(os.path.basename(v))[0]
            for s in self.subs:
                if self.recursive.get() and os.path.dirname(v) != os.path.dirname(s):
                    continue
                ss = split_lang(os.path.splitext(os.path.basename(s))[0])[0]
                sc = score(vs, ss)
                if sc >= th:
                    cands.append((sc, v, s))
        cands.sort(reverse=True)
        # 每部影片配一個主要字幕；同一部影片的其他語言版本(相同主檔名)也一起帶上
        self.pairs = {v: [] for v in self.videos}
        self.scores = {}
        used = set()
        for sc, v, s in cands:
            if s in used:
                continue
            if not self.pairs[v]:
                self.pairs[v].append(s)
                self.scores[v] = sc
                used.add(s)
            else:
                base0 = split_lang(os.path.splitext(os.path.basename(self.pairs[v][0]))[0])[0]
                base = split_lang(os.path.splitext(os.path.basename(s))[0])[0]
                if base == base0:  # 同一份字幕的不同語言/格式
                    self.pairs[v].append(s)
                    used.add(s)
        self.refresh()

    def new_name(self, video, sub):
        vstem = os.path.splitext(os.path.basename(video))[0]
        sstem, ext = os.path.splitext(os.path.basename(sub))
        lang = split_lang(sstem)[1] if self.keep_lang.get() else ""
        return os.path.join(os.path.dirname(sub), vstem + lang + ext)

    def plan(self):
        """回傳 [(舊路徑, 新路徑)]，只含需要改名的"""
        out = []
        for v, subs in self.pairs.items():
            for s in subs:
                n = self.new_name(v, s)
                if os.path.normcase(n) != os.path.normcase(s):
                    out.append((s, n))
        return out

    def refresh(self):
        self.tree.delete(*self.tree.get_children())
        if not hasattr(self, "pairs"):
            return
        used = {s for subs in self.pairs.values() for s in subs}
        miss = 0
        for v in self.videos:
            subs = self.pairs.get(v, [])
            vn = os.path.basename(v)
            if not subs:
                miss += 1
                self.tree.insert("", "end", iid=v, values=(vn, "—", "—", "", "缺少字幕"), tags=("miss",))
                continue
            for i, s in enumerate(subs):
                n = self.new_name(v, s)
                same = os.path.normcase(n) == os.path.normcase(s)
                self.tree.insert("", "end", iid=v if i == 0 else f"{v}|{s}",
                                 values=(vn if i == 0 else "  ↳", os.path.basename(s),
                                         os.path.basename(n),
                                         f"{self.scores.get(v, 0):.2f}" if i == 0 else "",
                                         "已一致" if same else "將改名"),
                                 tags=("same" if same else "ok",))
        orphans = [s for s in self.subs if s not in used]
        for s in orphans:
            self.tree.insert("", "end", iid="orphan|" + s,
                             values=("—", os.path.basename(s), "—", "", "未配對字幕"), tags=("orphan",))
        self.summary.set(f"影片 {len(self.videos)}｜字幕 {len(self.subs)}｜將改名 {len(self.plan())}"
                         f"｜缺字幕 {miss}｜多餘字幕 {len(orphans)}")

    # ---------- 手動指定 ----------
    def edit_pair(self, event):
        iid = self.tree.identify_row(event.y)
        if not iid or iid not in self.pairs:
            return
        v = iid
        win = tk.Toplevel(self)
        win.title("指定字幕")
        win.geometry("700x400")
        ttk.Label(win, text="影片：" + os.path.basename(v), padding=6).pack(anchor="w")
        lb = tk.Listbox(win, selectmode="extended")
        lb.pack(fill="both", expand=True, padx=6)
        cand = sorted(self.subs, key=lambda s: -score(
            os.path.splitext(os.path.basename(v))[0],
            split_lang(os.path.splitext(os.path.basename(s))[0])[0]))
        for s in cand:
            lb.insert("end", os.path.basename(s))
            if s in self.pairs[v]:
                lb.selection_set("end")

        def ok():
            chosen = [cand[i] for i in lb.curselection()]
            for other, subs in self.pairs.items():  # 從其他影片移除
                if other != v:
                    self.pairs[other] = [s for s in subs if s not in chosen]
            self.pairs[v] = chosen
            self.scores[v] = 1.0 if chosen else 0
            win.destroy()
            self.refresh()

        f = ttk.Frame(win, padding=6)
        f.pack(fill="x")
        ttk.Button(f, text="確定（可多選，全不選＝不配對）", command=ok).pack(side="right")

    # ---------- 改名 / 復原 ----------
    # 復原紀錄集中存在 %LOCALAPPDATA%\SubtitleRenamer\undo.json，不在影片資料夾留下檔案
    LOG_FILE = os.path.join(os.environ.get("LOCALAPPDATA") or os.path.expanduser("~"),
                            "SubtitleRenamer", "undo.json")

    def load_logs(self):
        try:
            with open(self.LOG_FILE, encoding="utf-8") as f:
                return json.load(f)
        except (OSError, ValueError):
            return {}

    def save_logs(self, logs):
        os.makedirs(os.path.dirname(self.LOG_FILE), exist_ok=True)
        with open(self.LOG_FILE, "w", encoding="utf-8") as f:
            json.dump(logs, f, ensure_ascii=False, indent=1)

    def folder_key(self):
        return os.path.normcase(os.path.abspath(self.folder))

    def rename(self):
        plan = self.plan()
        if not plan:
            messagebox.showinfo("提示", "沒有需要改名的字幕。")
            return
        targets = [n for _, n in plan]
        dup = {n for n in targets if targets.count(n) > 1}
        if dup:
            messagebox.showerror("衝突", "以下新檔名重複，請調整配對或勾選保留語言後綴：\n"
                                 + "\n".join(os.path.basename(d) for d in dup))
            return
        if not messagebox.askyesno("確認", f"即將改名 {len(plan)} 個字幕檔，確定嗎？"):
            return
        sources = {os.path.normcase(o) for o, _ in plan}
        done, errors = [], []
        # 先改成暫存名，避免互換名稱時互相覆蓋
        temp = []
        for i, (o, n) in enumerate(plan):
            if os.path.exists(n) and os.path.normcase(n) not in sources:
                errors.append(f"{os.path.basename(n)} 已存在，略過")
                continue
            t = f"{o}.__tmp{i}__"
            try:
                os.rename(o, t)
                temp.append((o, t, n))
            except OSError as e:
                errors.append(f"{os.path.basename(o)}：{e}")
        for o, t, n in temp:
            try:
                os.rename(t, n)
                done.append((o, n))
            except OSError as e:
                os.rename(t, o)
                errors.append(f"{os.path.basename(o)}：{e}")
        if done:
            logs = self.load_logs()
            logs[self.folder_key()] = done
            self.save_logs(logs)
        msg = f"完成 {len(done)} 個。"
        if errors:
            msg += "\n\n失敗：\n" + "\n".join(errors)
        messagebox.showinfo("結果", msg)
        self.scan()

    def undo(self):
        logs = self.load_logs()
        done = logs.get(self.folder_key()) if self.folder else None
        if not done:
            messagebox.showinfo("提示", "這個資料夾沒有改名紀錄。")
            return
        if not messagebox.askyesno("確認", f"要把 {len(done)} 個字幕改回原名嗎？"):
            return
        n_ok = 0
        for o, n in reversed(done):
            if os.path.exists(n) and not os.path.exists(o):
                os.rename(n, o)
                n_ok += 1
        del logs[self.folder_key()]
        self.save_logs(logs)
        messagebox.showinfo("結果", f"已復原 {n_ok} 個。")
        self.scan()


if __name__ == "__main__":
    App().mainloop()
