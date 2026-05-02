import customtkinter as ctk
from tkinter import messagebox
from template_manager import TemplateError
OPTION_POOL = ['A', 'B', 'C', 'D', 'E', 'F']

class SetupView(ctk.CTkFrame):

    def __init__(self, parent, app):
        super().__init__(parent, fg_color='transparent')
        self.app = app
        self.tm = app.template_manager
        self._current_options: list[str] = ['A', 'B', 'C', 'D']
        self.option_vars: dict[str, ctk.BooleanVar] = {label: ctk.BooleanVar(value=label in self._current_options) for label in OPTION_POOL}
        self.option_buttons: dict[str, ctk.CTkButton] = {}
        self.answer_button_vars: list[dict[str, ctk.BooleanVar]] = []
        self.answer_buttons: list[dict[str, ctk.CTkButton]] = []
        self._build_ui()
        self._refresh_option_toggle_buttons()
        if self.tm.is_loaded():
            self._prefill_from_template()

    def _build_ui(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        header = ctk.CTkLabel(self, text='Template Setup', font=ctk.CTkFont(size=20, weight='bold'))
        header.grid(row=0, column=0, padx=24, pady=(24, 4), sticky='w')
        sub = ctk.CTkLabel(self, text='Define the number of questions, option labels, and correct answers. For multi-answer questions separate options with a comma (e.g. A, C).', font=ctk.CTkFont(size=12), text_color='gray', wraplength=700, justify='left')
        sub.grid(row=1, column=0, padx=24, pady=(0, 12), sticky='w')
        config_frame = ctk.CTkFrame(self)
        config_frame.grid(row=2, column=0, padx=24, pady=8, sticky='ew')
        config_frame.grid_columnconfigure(5, weight=1)
        ctk.CTkLabel(config_frame, text='Number of questions:').pack(side='left', padx=(12, 4), pady=12)
        self.num_q_entry = ctk.CTkEntry(config_frame, width=60)
        self.num_q_entry.insert(0, '20')
        self.num_q_entry.pack(side='left', padx=4, pady=12)
        self.num_q_entry.bind('<FocusOut>', lambda _e: self._validate_num_questions(show_dialog=False))
        ctk.CTkLabel(config_frame, text='Options:').pack(side='left', padx=(20, 6), pady=12)
        options_wrap = ctk.CTkFrame(config_frame, fg_color='transparent')
        options_wrap.pack(side='left', padx=(0, 8), pady=8)
        for idx, label in enumerate(OPTION_POOL):
            btn = ctk.CTkButton(options_wrap, text=label, width=36, height=30, command=lambda lbl=label: self._toggle_global_option(lbl))
            btn.grid(row=0, column=idx, padx=3, pady=2)
            self.option_buttons[label] = btn
        generate_btn = ctk.CTkButton(config_frame, text='Generate Fields', command=self._generate_answer_fields)
        generate_btn.pack(side='left', padx=16, pady=12)
        self.scroll_frame = ctk.CTkScrollableFrame(self, label_text='Correct Answers')
        self.scroll_frame.grid(row=3, column=0, padx=24, pady=8, sticky='nsew')
        self.grid_rowconfigure(3, weight=1)
        action_row = ctk.CTkFrame(self, fg_color='transparent')
        action_row.grid(row=4, column=0, padx=24, pady=(8, 24), sticky='ew')
        action_row.grid_columnconfigure(0, weight=1)
        reset_btn = ctk.CTkButton(action_row, text='Reset Calibration', command=self._reset_calibration, height=40, fg_color=('#8a5a00', '#6b4300'), hover_color=('#7a4f00', '#5a3900'))
        reset_btn.grid(row=0, column=0, sticky='w')
        save_btn = ctk.CTkButton(action_row, text='Save Template', command=self._save_template, height=40)
        save_btn.grid(row=0, column=1, sticky='e')

    def _validate_num_questions(self, show_dialog: bool=True) -> int | None:
        raw = self.num_q_entry.get().strip()
        if not raw:
            if show_dialog:
                messagebox.showerror('Invalid Input', 'Please enter the number of MCQs.')
            return None
        try:
            n = int(raw)
        except Exception:
            if show_dialog:
                messagebox.showerror('Invalid Input', 'Number of MCQs must be a whole number (e.g. 20).')
            return None
        if not 1 <= n <= 200:
            if show_dialog:
                messagebox.showerror('Invalid Input', 'Number of MCQs must be between 1 and 200.')
            return None
        return n

    def _toggle_global_option(self, label: str):
        var = self.option_vars[label]
        var.set(not var.get())
        selected = [l for l in OPTION_POOL if self.option_vars[l].get()]
        if len(selected) < 2:
            var.set(True)
            messagebox.showwarning('Options', 'At least 2 options are required.')
            return
        self._current_options = selected
        self._refresh_option_toggle_buttons()

    def _refresh_option_toggle_buttons(self):
        for label, btn in self.option_buttons.items():
            selected = self.option_vars[label].get()
            btn.configure(fg_color=('#3B8ED0', '#1F6AA5') if selected else ('gray70', 'gray30'), hover_color=('#36719f', '#144870') if selected else ('gray60', 'gray25'))

    def _toggle_answer_button(self, q_idx: int, option_label: str):
        var = self.answer_button_vars[q_idx][option_label]
        var.set(not var.get())
        self._refresh_answer_row_button(q_idx, option_label)

    def _reset_calibration(self):
        if not self.tm.is_loaded():
            messagebox.showwarning('No Template', 'Load/save a template first.')
            return
        try:
            self.tm.update_calibration(None)
            self.app.on_template_updated()
            messagebox.showinfo('Calibration Reset', 'Template calibration has been reset.\nNext grading run will auto-calibrate again.')
        except TemplateError as exc:
            messagebox.showerror('Template Error', str(exc))

    def _refresh_answer_row_button(self, q_idx: int, option_label: str):
        var = self.answer_button_vars[q_idx][option_label]
        btn = self.answer_buttons[q_idx][option_label]
        selected = var.get()
        btn.configure(fg_color=('#3B8ED0', '#1F6AA5') if selected else ('gray70', 'gray30'), hover_color=('#36719f', '#144870') if selected else ('gray60', 'gray25'))

    def _generate_answer_fields(self):
        n = self._validate_num_questions(show_dialog=True)
        if n is None:
            return
        options = [l for l in OPTION_POOL if self.option_vars[l].get()]
        if len(options) < 2:
            messagebox.showerror('Invalid Input', 'Please select at least 2 options.')
            return
        self._current_options = options
        for widget in self.scroll_frame.winfo_children():
            widget.destroy()
        self.answer_button_vars.clear()
        self.answer_buttons.clear()
        options_hint = f"(options: {', '.join(options)})"
        hint_label = ctk.CTkLabel(self.scroll_frame, text=f'Select correct option(s) for each question {options_hint}', font=ctk.CTkFont(size=11), text_color='gray')
        hint_label.grid(row=0, column=0, columnspan=2, pady=(4, 8), padx=8, sticky='w')
        for i in range(n):
            row = i + 1
            label = ctk.CTkLabel(self.scroll_frame, text=f'Q{i + 1}:', width=40, anchor='e')
            label.grid(row=row, column=0, padx=(12, 6), pady=4, sticky='e')
            btn_row = ctk.CTkFrame(self.scroll_frame, fg_color='transparent')
            btn_row.grid(row=row, column=1, padx=(0, 12), pady=2, sticky='w')
            row_vars: dict[str, ctk.BooleanVar] = {}
            row_buttons: dict[str, ctk.CTkButton] = {}
            for col, opt in enumerate(options):
                var = ctk.BooleanVar(value=False)
                btn = ctk.CTkButton(btn_row, text=opt, width=36, height=30, command=lambda q_idx=i, option_label=opt: self._toggle_answer_button(q_idx, option_label))
                btn.grid(row=0, column=col, padx=3, pady=2)
                row_vars[opt] = var
                row_buttons[opt] = btn
            self.answer_button_vars.append(row_vars)
            self.answer_buttons.append(row_buttons)
            for opt in options:
                self._refresh_answer_row_button(i, opt)

    def _save_template(self):
        if not self.answer_button_vars:
            messagebox.showwarning('No Fields', "Click 'Generate Fields' first to create answer selectors.")
            return
        options = self._current_options
        if not options:
            messagebox.showwarning('Error', 'Please generate fields first.')
            return
        correct_answers: list[list[int]] = []
        errors: list[str] = []
        option_index = {label: idx for idx, label in enumerate(options)}
        for i, row_vars in enumerate(self.answer_button_vars):
            selected_labels = [label for label in options if row_vars[label].get()]
            if not selected_labels:
                errors.append(f'Q{i + 1}: correct answer cannot be empty.')
                continue
            indices = sorted((option_index[label] for label in selected_labels))
            correct_answers.append(indices)
        if errors:
            messagebox.showerror('Invalid Answers', 'Fix the following errors:\n\n' + '\n'.join(errors[:10]))
            return
        try:
            self.tm.save(num_questions=len(self.answer_button_vars), options=options, correct_answers=correct_answers)
        except TemplateError as exc:
            messagebox.showerror('Template Error', str(exc))
            return
        self.app.on_template_updated()
        messagebox.showinfo('Saved', f"Template saved successfully.\n{len(self.answer_button_vars)} questions, options: {', '.join(options)}.")

    def _prefill_from_template(self):
        try:
            tmpl = self.tm.get_template()
        except Exception:
            return
        self.num_q_entry.delete(0, 'end')
        self.num_q_entry.insert(0, str(tmpl['num_questions']))
        tmpl_options = [str(o).upper() for o in tmpl['options']]
        for label in OPTION_POOL:
            self.option_vars[label].set(label in tmpl_options)
        self._current_options = [label for label in OPTION_POOL if self.option_vars[label].get()]
        self._refresh_option_toggle_buttons()
        self._generate_answer_fields()
        options = self._current_options
        for i, row_vars in enumerate(self.answer_button_vars):
            if i >= len(tmpl['correct_answers']):
                continue
            for label in options:
                row_vars[label].set(False)
            for idx in tmpl['correct_answers'][i]:
                if 0 <= idx < len(options):
                    row_vars[options[idx]].set(True)
            for label in options:
                self._refresh_answer_row_button(i, label)
