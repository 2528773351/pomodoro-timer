#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
桌面番茄钟 - Pomodoro Timer
============================
一个简洁美观的桌面番茄钟应用，基于 Python + tkinter。
功能：25分钟工作 / 5分钟短休息 / 15分钟长休息
"""

import tkinter as tk
from tkinter import messagebox
import math
import time
import threading
import os
import sys

# ─── 配置 ─────────────────────────────────────────────
WORK_MIN = 25          # 工作时间（分钟）
SHORT_BREAK_MIN = 5    # 短休息（分钟）
LONG_BREAK_MIN = 15    # 长休息（分钟）
LONG_BREAK_INTERVAL = 4  # 每 N 个番茄后长休息

# 颜色主题
COLOR_WORK = "#E65C4E"       # 番茄红
COLOR_SHORT_BREAK = "#4CAF50"  # 清新绿
COLOR_LONG_BREAK = "#2196F3"   # 海洋蓝
COLOR_BG = "#FAFAFA"          # 背景色
COLOR_TEXT = "#333333"        # 文字色
COLOR_BUTTON_BG = "#F0F0F0"   # 按钮背景
COLOR_PROGRESS_BG = "#E0E0E0" # 进度环背景


class PomodoroTimer:
    def __init__(self, root):
        self.root = root
        self.root.title("🍅 番茄钟")
        self.root.geometry("400x520")
        self.root.minsize(340, 460)
        self.root.configure(bg=COLOR_BG)

        # 设置窗口图标（尝试多种方式）
        try:
            # 设置应用 ID（Windows 任务栏）
            self.root.iconbitmap(default=None)
        except:
            pass

        # ── 状态变量 ──
        self.work_sec = WORK_MIN * 60
        self.short_break_sec = SHORT_BREAK_MIN * 60
        self.long_break_sec = LONG_BREAK_MIN * 60

        self.total_seconds = self.work_sec
        self.remaining = self.total_seconds
        self.running = False
        self.paused = False
        self.mode = "work"       # work / short_break / long_break
        self.session_count = 0   # 已完成的番茄数
        self.after_id = None     # tkinter 定时器 ID

        # ── 构建界面 ──
        self._build_ui()

        # 初始化显示
        self._update_display()

        # 窗口居中
        self.root.update_idletasks()
        w = self.root.winfo_width()
        h = self.root.winfo_height()
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        x = (sw - w) // 2
        y = (sh - h) // 2
        self.root.geometry(f"+{x}+{y}")

        # 关闭窗口事件
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    # ─── UI 构建 ────────────────────────────────────────
    def _build_ui(self):
        # 主容器
        main = tk.Frame(self.root, bg=COLOR_BG)
        main.pack(fill=tk.BOTH, expand=True, padx=30, pady=20)

        # ── 标题 ──
        self.title_label = tk.Label(
            main, text="🍅 专注工作",
            font=("Microsoft YaHei UI", 16, "bold"),
            bg=COLOR_BG, fg=COLOR_TEXT
        )
        self.title_label.pack(pady=(0, 10))

        # ── 进度圆环画布 ──
        self.canvas_size = 240
        self.canvas = tk.Canvas(
            main, width=self.canvas_size, height=self.canvas_size,
            bg=COLOR_BG, highlightthickness=0
        )
        self.canvas.pack(pady=10)

        # ── 时间数字（在 canvas 中央用 label 叠加）──
        self.time_label = tk.Label(
            self.canvas, text="25:00",
            font=("Consolas", 42, "bold"),
            bg=COLOR_BG, fg=COLOR_TEXT
        )
        # 用 place 把 label 放在 canvas 中央
        self.time_label.place(
            x=self.canvas_size // 2,
            y=self.canvas_size // 2,
            anchor=tk.CENTER
        )

        # ── 番茄计数 ──
        self.count_label = tk.Label(
            main, text="🍅 × 0",
            font=("Microsoft YaHei UI", 12),
            bg=COLOR_BG, fg="#999999"
        )
        self.count_label.pack(pady=(5, 10))

        # ── 按钮区 ──
        btn_frame = tk.Frame(main, bg=COLOR_BG)
        btn_frame.pack(pady=5)

        self.start_btn = tk.Button(
            btn_frame, text="▶ 开始", width=9, height=2,
            font=("Microsoft YaHei UI", 11),
            bg=COLOR_WORK, fg="white", bd=0,
            activebackground="#D04A3E", activeforeground="white",
            cursor="hand2", command=self._toggle_run
        )
        self.start_btn.pack(side=tk.LEFT, padx=4)

        self.skip_btn = tk.Button(
            btn_frame, text="⏭ 跳过", width=9, height=2,
            font=("Microsoft YaHei UI", 11),
            bg=COLOR_BUTTON_BG, fg=COLOR_TEXT, bd=0,
            activebackground="#DADADA", activeforeground=COLOR_TEXT,
            cursor="hand2", command=self._skip
        )
        self.skip_btn.pack(side=tk.LEFT, padx=4)

        self.reset_btn = tk.Button(
            btn_frame, text="↺ 重置", width=9, height=2,
            font=("Microsoft YaHei UI", 11),
            bg=COLOR_BUTTON_BG, fg=COLOR_TEXT, bd=0,
            activebackground="#DADADA", activeforeground=COLOR_TEXT,
            cursor="hand2", command=self._reset
        )
        self.reset_btn.pack(side=tk.LEFT, padx=4)

        # ── 模式切换 ──
        mode_frame = tk.Frame(main, bg=COLOR_BG)
        mode_frame.pack(pady=(15, 5))

        mode_label = tk.Label(
            mode_frame, text="模式切换：",
            font=("Microsoft YaHei UI", 10),
            bg=COLOR_BG, fg="#888888"
        )
        mode_label.pack(side=tk.LEFT)

        self.work_mode_btn = tk.Button(
            mode_frame, text="🍅 工作", width=8,
            font=("Microsoft YaHei UI", 9),
            bg=COLOR_WORK, fg="white", bd=0,
            cursor="hand2", command=lambda: self._switch_mode("work")
        )
        self.work_mode_btn.pack(side=tk.LEFT, padx=2)

        self.short_break_btn = tk.Button(
            mode_frame, text="☕ 短休", width=8,
            font=("Microsoft YaHei UI", 9),
            bg=COLOR_BUTTON_BG, fg=COLOR_TEXT, bd=0,
            cursor="hand2", command=lambda: self._switch_mode("short_break")
        )
        self.short_break_btn.pack(side=tk.LEFT, padx=2)

        self.long_break_btn = tk.Button(
            mode_frame, text="🌊 长休", width=8,
            font=("Microsoft YaHei UI", 9),
            bg=COLOR_BUTTON_BG, fg=COLOR_TEXT, bd=0,
            cursor="hand2", command=lambda: self._switch_mode("long_break")
        )
        self.long_break_btn.pack(side=tk.LEFT, padx=2)

        # ── 置顶复选框 ──
        self.top_var = tk.BooleanVar(value=False)
        top_cb = tk.Checkbutton(
            main, text="窗口置顶", variable=self.top_var,
            font=("Microsoft YaHei UI", 9),
            bg=COLOR_BG, fg="#999999",
            selectcolor=COLOR_BG,
            command=self._toggle_top
        )
        top_cb.pack(pady=(10, 0))

        # 初始绘制圆环
        self._draw_ring(1.0)

    # ─── 圆环绘制 ──────────────────────────────────────
    def _draw_ring(self, fraction):
        """绘制进度圆环。fraction: 0.0 ~ 1.0"""
        self.canvas.delete("ring")

        cx = self.canvas_size // 2
        cy = self.canvas_size // 2
        radius = 95
        width = 10

        # 背景环
        self.canvas.create_arc(
            cx - radius, cy - radius,
            cx + radius, cy + radius,
            start=90, extent=-359.999,
            style=tk.ARC, width=width,
            outline=COLOR_PROGRESS_BG,
            tags="ring"
        )

        # 没有进度就不画前景环
        if fraction <= 0:
            return

        # 前景环（从顶部逆时针走）
        extent = -fraction * 360
        color = self._current_color()
        self.canvas.create_arc(
            cx - radius, cy - radius,
            cx + radius, cy + radius,
            start=90, extent=extent,
            style=tk.ARC, width=width,
            outline=color,
            tags="ring"
        )

    def _current_color(self):
        if self.mode == "work":
            return COLOR_WORK
        elif self.mode == "short_break":
            return COLOR_SHORT_BREAK
        else:
            return COLOR_LONG_BREAK

    # ─── 显示更新 ──────────────────────────────────────
    def _update_display(self):
        """更新时间数字和圆环"""
        minutes = self.remaining // 60
        seconds = self.remaining % 60
        self.time_label.config(text=f"{minutes:02d}:{seconds:02d}")

        fraction = self.remaining / self.total_seconds if self.total_seconds > 0 else 0
        self._draw_ring(fraction)

        # 更新进度条颜色
        color = self._current_color()
        self.time_label.config(fg=color)

    def _update_title_mode(self):
        """更新顶部模式标题"""
        if self.mode == "work":
            self.title_label.config(text="🍅 专注工作", fg=COLOR_WORK)
        elif self.mode == "short_break":
            self.title_label.config(text="☕ 休息一下", fg=COLOR_SHORT_BREAK)
        else:
            self.title_label.config(text="🌊 好好休息", fg=COLOR_LONG_BREAK)

        # 按钮高亮状态
        self.work_mode_btn.config(
            bg=COLOR_WORK if self.mode == "work" else COLOR_BUTTON_BG,
            fg="white" if self.mode == "work" else COLOR_TEXT
        )
        self.short_break_btn.config(
            bg=COLOR_SHORT_BREAK if self.mode == "short_break" else COLOR_BUTTON_BG,
            fg="white" if self.mode == "short_break" else COLOR_TEXT
        )
        self.long_break_btn.config(
            bg=COLOR_LONG_BREAK if self.mode == "long_break" else COLOR_BUTTON_BG,
            fg="white" if self.mode == "long_break" else COLOR_TEXT
        )

    # ─── 计时核心 ──────────────────────────────────────
    def _tick(self):
        """每一秒的回调"""
        if not self.running or self.paused:
            self.after_id = None
            return

        if self.remaining <= 0:
            self.running = False
            self._timer_done()
            return

        self.remaining -= 1
        self._update_display()
        self.after_id = self.root.after(1000, self._tick)

    def _toggle_run(self):
        """开始 / 暂停"""
        if not self.running:
            # 开始
            self.running = True
            self.paused = False
            self.start_btn.config(text="⏸ 暂停", bg="#FF9800", activebackground="#E68A00")
            self._update_display()
            self.after_id = self.root.after(200, self._tick)
        elif not self.paused:
            # 暂停
            self.paused = True
            self.start_btn.config(text="▶ 继续", bg=COLOR_WORK, activebackground="#D04A3E")
        else:
            # 继续
            self.paused = False
            self.start_btn.config(text="⏸ 暂停", bg="#FF9800", activebackground="#E68A00")
            self.after_id = self.root.after(200, self._tick)

    def _timer_done(self):
        """计时结束"""
        self._update_display()

        if self.mode == "work":
            self.session_count += 1
            self.count_label.config(text=self._tomato_string())

            # 判断下个阶段
            if self.session_count % LONG_BREAK_INTERVAL == 0:
                self._switch_mode("long_break")
                self._flash_notify("🍅 番茄完成！", "该长休息了，休息 15 分钟吧！")
            else:
                self._switch_mode("short_break")
                self._flash_notify("🍅 番茄完成！", "休息 5 分钟吧！")

        else:
            self._switch_mode("work")
            self._flash_notify("🔔 休息结束！", "开始新的番茄钟吧！")

        self.start_btn.config(text="▶ 开始", bg=COLOR_WORK, activebackground="#D04A3E")
        self.running = False
        self.paused = False

    def _flash_notify(self, title, message):
        """弹出通知并闪烁任务栏"""
        # 窗口闪烁
        try:
            self.root.attributes('-topmost', True)
            self.root.attributes('-topmost', self.top_var.get())
        except:
            pass

        # 弹窗提示
        messagebox.showinfo(title, message)

    def _tomato_string(self):
        """返回番茄计数字符串"""
        full = self.session_count % LONG_BREAK_INTERVAL
        if full == 0:
            full = LONG_BREAK_INTERVAL
        tomatos = "🍅" * full + "○" * (LONG_BREAK_INTERVAL - full)
        return f"🍅 × {self.session_count}   [{tomatos}]"

    # ─── 模式切换 ──────────────────────────────────────
    def _switch_mode(self, mode):
        """切换到指定模式"""
        if self.running and not self.paused:
            # 正在运行中，先暂停
            self.paused = True

        self.mode = mode
        self.running = False
        self.paused = False

        if mode == "work":
            self.total_seconds = self.work_sec
        elif mode == "short_break":
            self.total_seconds = self.short_break_sec
        else:
            self.total_seconds = self.long_break_sec

        self.remaining = self.total_seconds
        self._update_title_mode()
        self._update_display()
        self.start_btn.config(text="▶ 开始", bg=COLOR_WORK, activebackground="#D04A3E")

        # 取消之前的定时器
        if self.after_id:
            self.root.after_cancel(self.after_id)
            self.after_id = None

    def _skip(self):
        """跳过当前阶段"""
        if not self.running:
            # 没在跑，确认是否跳过
            return
        # 直接触发完成
        if self.after_id:
            self.root.after_cancel(self.after_id)
            self.after_id = None
        self.remaining = 0
        self._timer_done()

    def _reset(self):
        """重置当前计时"""
        if self.after_id:
            self.root.after_cancel(self.after_id)
            self.after_id = None
        self.running = False
        self.paused = False
        self.remaining = self.total_seconds
        self._update_display()
        self.start_btn.config(text="▶ 开始", bg=COLOR_WORK, activebackground="#D04A3E")

    def _toggle_top(self):
        """切换窗口置顶"""
        self.root.attributes('-topmost', self.top_var.get())

    def _on_close(self):
        """关闭窗口时的处理"""
        if self.after_id:
            self.root.after_cancel(self.after_id)
        self.root.destroy()


def main():
    root = tk.Tk()
    app = PomodoroTimer(root)
    root.mainloop()


if __name__ == "__main__":
    main()
