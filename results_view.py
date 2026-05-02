import customtkinter as ctk
import matplotlib
matplotlib.use('TkAgg')
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.patches as mpatches
from grader import GradingResult, format_option_label

class ResultsView(ctk.CTkFrame):

    def __init__(self, parent, app):
        super().__init__(parent, fg_color='transparent')
        self.app = app
        self._chart_canvas = None
        self._option_labels = ['A', 'B', 'C', 'D']
        self._build_ui()
        self.clear_result()
    def display(self):
        print("Hello from ResultsView")

    def _build_ui(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)
        ctk.CTkLabel(self, text='Results Dashboard', font=ctk.CTkFont(size=20, weight='bold')).grid(row=0, column=0, padx=24, pady=(24, 4), sticky='w')
        self.card_frame = ctk.CTkFrame(self, fg_color='transparent')
        self.card_frame.grid(row=1, column=0, padx=24, pady=8, sticky='ew')
        for i in range(4):
            self.card_frame.grid_columnconfigure(i, weight=1)
        self.metric_labels = {}
        metrics = [('score', 'Score', ''), ('correct', 'Correct', 'green'), ('wrong', 'Wrong', 'red'), ('unanswered', 'Unanswered', 'orange')]
        for col, (key, title, color) in enumerate(metrics):
            card = ctk.CTkFrame(self.card_frame)
            card.grid(row=0, column=col, padx=6, pady=4, sticky='ew')
            ctk.CTkLabel(card, text=title, font=ctk.CTkFont(size=12), text_color='gray').pack(pady=(12, 2), padx=12)
            val_label = ctk.CTkLabel(card, text='--', font=ctk.CTkFont(size=26, weight='bold'), text_color=color if color else None)
            val_label.pack(pady=(0, 12), padx=12)
            self.metric_labels[key] = val_label
        lower = ctk.CTkFrame(self, fg_color='transparent')
        lower.grid(row=2, column=0, padx=24, pady=8, sticky='nsew')
        lower.grid_columnconfigure(0, weight=1)
        lower.grid_columnconfigure(1, weight=2)
        lower.grid_rowconfigure(0, weight=1)
        self.chart_frame = ctk.CTkFrame(lower)
        self.chart_frame.grid(row=0, column=0, sticky='nsew', padx=(0, 8))
        ctk.CTkLabel(self.chart_frame, text='Result breakdown will\nappear after grading.', text_color='gray').pack(expand=True)
        table_outer = ctk.CTkFrame(lower)
        table_outer.grid(row=0, column=1, sticky='nsew')
        table_outer.grid_rowconfigure(1, weight=1)
        table_outer.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(table_outer, text='Per-Question Breakdown', font=ctk.CTkFont(size=14, weight='bold')).grid(row=0, column=0, padx=12, pady=(12, 4), sticky='w')
        self.table_scroll = ctk.CTkScrollableFrame(table_outer, fg_color='transparent')
        self.table_scroll.grid(row=1, column=0, sticky='nsew', padx=8, pady=8)
        self.table_scroll.grid_columnconfigure((0, 1, 2, 3), weight=1)

    def display_result(self, result: GradingResult, option_labels: list[str]=None):
        if option_labels:
            self._option_labels = option_labels
        self._update_metric_cards(result)
        self._draw_pie_chart(result)
        self._populate_table(result)

    def clear_result(self):
        for key in ('score', 'correct', 'wrong', 'unanswered'):
            self.metric_labels[key].configure(text='--')
        for widget in self.chart_frame.winfo_children():
            widget.destroy()
        if self._chart_canvas is not None:
            plt.close('all')
            self._chart_canvas = None
        ctk.CTkLabel(self.chart_frame, text='Result breakdown will\nappear after grading.', text_color='gray').pack(expand=True)
        for widget in self.table_scroll.winfo_children():
            widget.destroy()
        headers = ['Q#', 'Correct', 'Detected', 'Status']
        for col, h in enumerate(headers):
            ctk.CTkLabel(self.table_scroll, text=h, font=ctk.CTkFont(size=12, weight='bold'), text_color='gray').grid(row=0, column=col, padx=8, pady=(4, 6), sticky='w')

    def _update_metric_cards(self, result: GradingResult):
        self.metric_labels['score'].configure(text=f'{result.score_percent}%')
        self.metric_labels['correct'].configure(text=str(result.correct))
        self.metric_labels['wrong'].configure(text=str(result.wrong))
        self.metric_labels['unanswered'].configure(text=str(result.unanswered))

    def _draw_pie_chart(self, result: GradingResult):
        for widget in self.chart_frame.winfo_children():
            widget.destroy()
        if self._chart_canvas is not None:
            plt.close('all')
            self._chart_canvas = None
        labels = []
        sizes = []
        colors = []
        data = [('Correct', result.correct, '#2ecc71'), ('Wrong', result.wrong, '#e74c3c'), ('Unanswered', result.unanswered, '#f39c12')]
        for label, value, color in data:
            if value > 0:
                labels.append(f'{label} ({value})')
                sizes.append(value)
                colors.append(color)
        if not sizes:
            ctk.CTkLabel(self.chart_frame, text='No data.', text_color='gray').pack(expand=True)
            return
        fig, ax = plt.subplots(figsize=(3.6, 3.2))
        fig.patch.set_facecolor('#2b2b2b')
        ax.set_facecolor('#2b2b2b')
        wedges, texts, autotexts = ax.pie(sizes, labels=None, colors=colors, autopct='%1.0f%%', startangle=90, wedgeprops={'edgecolor': '#2b2b2b', 'linewidth': 1.5})
        for autotext in autotexts:
            autotext.set_color('white')
            autotext.set_fontsize(10)
        ax.set_title(f'Score: {result.correct}/{result.total_questions}', color='white', fontsize=11, pad=8)
        patches = [mpatches.Patch(color=colors[i], label=labels[i]) for i in range(len(labels))]
        ax.legend(handles=patches, loc='lower center', bbox_to_anchor=(0.5, -0.18), ncol=3, fontsize=8, frameon=False, labelcolor='white')
        fig.tight_layout()
        canvas = FigureCanvasTkAgg(fig, master=self.chart_frame)
        canvas.draw()
        canvas.get_tk_widget().pack(fill='both', expand=True, padx=4, pady=4)
        self._chart_canvas = canvas

    def _populate_table(self, result: GradingResult):
        for widget in self.table_scroll.winfo_children():
            widget.destroy()
        headers = ['Q#', 'Correct', 'Detected', 'Status']
        for col, h in enumerate(headers):
            ctk.CTkLabel(self.table_scroll, text=h, font=ctk.CTkFont(size=12, weight='bold'), text_color='gray').grid(row=0, column=col, padx=8, pady=(4, 6), sticky='w')
        option_labels = self._option_labels
        for row_idx, qr in enumerate(result.question_results, start=1):
            correct_str = format_option_label(qr.correct_options, option_labels)
            detected_str = format_option_label(qr.detected_options, option_labels)
            if qr.is_unanswered:
                status_text = 'Unanswered'
                status_color = 'orange'
            elif qr.is_correct:
                status_text = 'Correct'
                status_color = 'green'
            else:
                status_text = 'Wrong'
                status_color = 'red'
            row_data = [(f'Q{qr.question_number}', None), (correct_str, 'gray'), (detected_str, None), (status_text, status_color)]
            for col, (text, color) in enumerate(row_data):
                kwargs = {}
                if color:
                    kwargs['text_color'] = color
                ctk.CTkLabel(self.table_scroll, text=text, font=ctk.CTkFont(size=11), **kwargs).grid(row=row_idx, column=col, padx=8, pady=2, sticky='w')
