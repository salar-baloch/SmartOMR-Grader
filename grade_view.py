import os
import threading
import customtkinter as ctk
from tkinter import filedialog, messagebox
from PIL import Image
import cv2
import numpy as np
from pipeline import run_pipeline, PipelineError
from preprocessing import load_image

class GradeView(ctk.CTkFrame):

    def __init__(self, parent, app):
        super().__init__(parent, fg_color='transparent')
        self.app = app
        self.image_path = None
        self._build_ui()

    def _build_ui(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)
        ctk.CTkLabel(self, text='Grade Answer Sheet', font=ctk.CTkFont(size=20, weight='bold')).grid(row=0, column=0, padx=24, pady=(24, 4), sticky='w')
        ctk.CTkLabel(self, text='Upload a photo or scan of a completed MCQ answer sheet. The sheet should be clearly visible on a contrasting background.', font=ctk.CTkFont(size=12), text_color='gray', wraplength=700, justify='left').grid(row=1, column=0, padx=24, pady=(0, 12), sticky='w')
        content = ctk.CTkFrame(self, fg_color='transparent')
        content.grid(row=2, column=0, sticky='nsew', padx=24, pady=8)
        content.grid_columnconfigure(0, weight=0)
        content.grid_columnconfigure(1, weight=1)
        content.grid_rowconfigure(0, weight=1)
        controls = ctk.CTkFrame(content, width=260)
        controls.grid(row=0, column=0, sticky='nsew', padx=(0, 12))
        controls.grid_propagate(False)
        controls.grid_rowconfigure(10, weight=1)
        ctk.CTkLabel(controls, text='Image Source', font=ctk.CTkFont(size=14, weight='bold')).grid(row=0, column=0, padx=16, pady=(16, 8), sticky='w')
        self.upload_btn = ctk.CTkButton(controls, text='Browse Image...', command=self._browse_image, height=40)
        self.upload_btn.grid(row=1, column=0, padx=16, pady=4, sticky='ew')
        self.file_label = ctk.CTkLabel(controls, text='No file selected', font=ctk.CTkFont(size=11), text_color='gray', wraplength=230)
        self.file_label.grid(row=2, column=0, padx=16, pady=(2, 12), sticky='w')
        ctk.CTkLabel(controls, text='Template', font=ctk.CTkFont(size=14, weight='bold')).grid(row=3, column=0, padx=16, pady=(8, 4), sticky='w')
        self.template_status = ctk.CTkLabel(controls, text='', font=ctk.CTkFont(size=11), wraplength=230)
        self.template_status.grid(row=4, column=0, padx=16, pady=(0, 12), sticky='w')
        ctk.CTkLabel(controls, text='Preview Step', font=ctk.CTkFont(size=14, weight='bold')).grid(row=5, column=0, padx=16, pady=(8, 4), sticky='w')
        self.step_var = ctk.StringVar(value='1_original')
        self.step_menu = ctk.CTkOptionMenu(controls, values=['1_original'], variable=self.step_var, command=self._on_step_changed)
        self.step_menu.grid(row=6, column=0, padx=16, pady=4, sticky='ew')
        self.grade_btn = ctk.CTkButton(controls, text='Run Grading', command=self._run_grading, height=44, font=ctk.CTkFont(size=14, weight='bold'))
        self.grade_btn.grid(row=7, column=0, padx=16, pady=(16, 4), sticky='ew')
        self.progress_label = ctk.CTkLabel(controls, text='', font=ctk.CTkFont(size=11), text_color='gray', wraplength=230)
        self.progress_label.grid(row=8, column=0, padx=16, pady=4, sticky='w')
        preview_frame = ctk.CTkFrame(content)
        preview_frame.grid(row=0, column=1, sticky='nsew')
        preview_frame.grid_columnconfigure(0, weight=1)
        preview_frame.grid_rowconfigure(0, weight=1)
        self.image_label = ctk.CTkLabel(preview_frame, text='Image preview will appear here after upload.', text_color='gray')
        self.image_label.grid(row=0, column=0, sticky='nsew', padx=8, pady=8)
        self._debug_images = {}
        self._photo_ref = None
        self._refresh_template_status()

    def _browse_image(self):
        path = filedialog.askopenfilename(title='Select MCQ Sheet Image', filetypes=[('Image files', '*.jpg *.jpeg *.png *.bmp *.tiff *.tif'), ('All files', '*.*')])
        if not path:
            return
        self.image_path = path
        self.file_label.configure(text=os.path.basename(path))
        try:
            img = load_image(path)
            self._debug_images = {'1_original': img}
            self.step_menu.configure(values=['1_original'])
            self.step_var.set('1_original')
            self._show_image_in_preview(img)
            self.progress_label.configure(text='', text_color='gray')
            if hasattr(self.app, 'on_new_image_selected'):
                self.app.on_new_image_selected()
        except Exception as exc:
            messagebox.showerror('Image Error', str(exc))

    def _run_grading(self):
        if not self.image_path:
            messagebox.showwarning('No Image', 'Please select an image first.')
            return
        if not self.app.template_manager.is_loaded():
            messagebox.showwarning('No Template', 'No template is loaded. Please go to Setup and save a template first.')
            return
        self.grade_btn.configure(state='disabled', text='Processing...')
        self.progress_label.configure(text='Running computer vision pipeline...', text_color='gray')
        thread = threading.Thread(target=self._pipeline_thread, daemon=True)
        thread.start()

    def _pipeline_thread(self):
        try:
            output = run_pipeline(self.image_path, self.app.template_manager)
            self._safe_after(lambda: self._on_pipeline_success(output))
        except PipelineError as exc:
            error_message = str(exc)
            self._safe_after(lambda msg=error_message: self._on_pipeline_error(msg))
        except Exception as exc:
            error_message = f'Unexpected error: {exc}\n\nPlease check the image and template.'
            self._safe_after(lambda msg=error_message: self._on_pipeline_error(msg))

    def _on_pipeline_success(self, output: dict):
        if not self.winfo_exists() or getattr(self.app, '_is_closing', False):
            return
        self.grade_btn.configure(state='normal', text='Run Grading')
        self.progress_label.configure(text=f"Done. Score: {output['result'].correct}/{output['result'].total_questions}", text_color='green')
        self._debug_images = output['debug_images']
        step_names = list(self._debug_images.keys())
        self.step_menu.configure(values=step_names)
        self.step_var.set('5_annotated')
        self._show_image_in_preview(self._debug_images['5_annotated'])
        self.app.on_grading_complete(output['result'], output['option_labels'])

    def _on_pipeline_error(self, message: str):
        if not self.winfo_exists() or getattr(self.app, '_is_closing', False):
            return
        self.grade_btn.configure(state='normal', text='Run Grading')
        self.progress_label.configure(text='Error - see dialog.', text_color='red')
        messagebox.showerror('Grading Error', message)

    def _on_step_changed(self, step_name: str):
        img = self._debug_images.get(step_name)
        if img is not None:
            self._show_image_in_preview(img)

    def _show_image_in_preview(self, img: np.ndarray):
        if len(img.shape) == 2:
            pil_img = Image.fromarray(img)
        else:
            pil_img = Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
        max_w, max_h = (600, 540)
        pil_img.thumbnail((max_w, max_h), Image.LANCZOS)
        ctk_img = ctk.CTkImage(light_image=pil_img, dark_image=pil_img, size=pil_img.size)
        self._photo_ref = ctk_img
        self.image_label.configure(image=ctk_img, text='')

    def _refresh_template_status(self):
        if self.app.template_manager.is_loaded():
            tmpl = self.app.template_manager.get_template()
            self.template_status.configure(text=f"{tmpl['num_questions']} questions, options: {', '.join(tmpl['options'])}", text_color='green')
        else:
            self.template_status.configure(text='Not loaded. Go to Setup.', text_color='orange')

    def _safe_after(self, callback):
        if not self.winfo_exists() or getattr(self.app, '_is_closing', False):
            return
        try:
            self.after(0, callback)
        except Exception:
            pass

    def tkraise(self, *args, **kwargs):
        self._refresh_template_status()
        super().tkraise(*args, **kwargs)
