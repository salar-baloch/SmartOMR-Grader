import customtkinter as ctk
from template_manager import TemplateManager
from setup_view import SetupView
from grade_view import GradeView
from results_view import ResultsView
ctk.set_appearance_mode('dark')
ctk.set_default_color_theme('blue')

class MCQGraderApp(ctk.CTk):

    def __init__(self):
        super().__init__()
        self._is_closing = False
        self.title('MCQ Grader  |  AI-Based Answer Sheet Evaluator')
        self.geometry('1100x700')
        self.minsize(900, 600)
        self.template_manager = TemplateManager()
        self.last_result = None
        try:
            self.template_manager.load()
        except Exception:
            pass
        self._build_layout()
        self._show_view('setup')
        self.protocol('WM_DELETE_WINDOW', self._on_close)
        try:
            self.tk.createcommand('tkerror', self._on_tk_background_error)
        except Exception:
            pass

    def _build_layout(self):
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self.sidebar = ctk.CTkFrame(self, width=200, corner_radius=0)
        self.sidebar.grid(row=0, column=0, sticky='nsew')
        self.sidebar.grid_propagate(False)
        title_label = ctk.CTkLabel(self.sidebar, text='MCQ Grader', font=ctk.CTkFont(size=18, weight='bold'))
        title_label.pack(pady=(24, 4), padx=16)
        subtitle_label = ctk.CTkLabel(self.sidebar, text='Computer Vision Evaluation', font=ctk.CTkFont(size=10), text_color='gray')
        subtitle_label.pack(pady=(0, 24), padx=16)
        self.nav_buttons = {}
        nav_items = [('setup', '1. Setup Template'), ('grade', '2. Grade Sheet'), ('results', '3. Results')]
        for key, label in nav_items:
            btn = ctk.CTkButton(self.sidebar, text=label, command=lambda k=key: self._show_view(k), anchor='w', corner_radius=8, height=40)
            btn.pack(pady=4, padx=16, fill='x')
            self.nav_buttons[key] = btn
        self.status_label = ctk.CTkLabel(self.sidebar, text='', font=ctk.CTkFont(size=11), wraplength=160)
        self.status_label.pack(side='bottom', pady=24, padx=12)
        self._update_status_label()
        self.content = ctk.CTkFrame(self, corner_radius=0, fg_color='transparent')
        self.content.grid(row=0, column=1, sticky='nsew', padx=0, pady=0)
        self.content.grid_columnconfigure(0, weight=1)
        self.content.grid_rowconfigure(0, weight=1)
        self.views = {'setup': SetupView(self.content, self), 'grade': GradeView(self.content, self), 'results': ResultsView(self.content, self)}
        for view in self.views.values():
            view.grid(row=0, column=0, sticky='nsew')

    def _show_view(self, key: str):
        active_color = ('#3B8ED0', '#1F6AA5')
        inactive_color = ('gray70', 'gray30')
        for k, btn in self.nav_buttons.items():
            btn.configure(fg_color=active_color if k == key else inactive_color)
        self.views[key].tkraise()
        if key == 'results' and self.last_result is not None:
            self.views['results'].display_result(self.last_result)

    def _update_status_label(self):
        if self.template_manager.is_loaded():
            tmpl = self.template_manager.get_template()
            self.status_label.configure(text=f"Template loaded\n{tmpl['num_questions']} questions\nOptions: {', '.join(tmpl['options'])}", text_color='green')
        else:
            self.status_label.configure(text='No template loaded.\nGo to Setup first.', text_color='orange')

    def on_template_updated(self):
        self._update_status_label()

    def on_grading_complete(self, result, option_labels):
        self.last_result = result
        self.option_labels = option_labels
        self.views['results'].display_result(result, option_labels)
        self._show_view('results')

    def on_new_image_selected(self):
        self.last_result = None
        self.views['results'].clear_result()

    def _on_close(self):
        if self._is_closing:
            return
        self._is_closing = True
        try:
            self.tk.eval('proc bgerror {msg} { }')
        except Exception:
            pass
        try:
            after_ids = self.tk.splitlist(self.tk.call('after', 'info'))
            for after_id in after_ids:
                try:
                    self.after_cancel(after_id)
                except Exception:
                    pass
        except Exception:
            pass
        try:
            self.quit()
        except Exception:
            pass
        try:
            self.destroy()
        except Exception:
            pass

    def _on_tk_background_error(self, *args):
        if self._is_closing:
            return ''
        try:
            message = ' '.join((str(a) for a in args))
            if message:
                print(f'Tk background error: {message}')
        except Exception:
            pass
        return ''
