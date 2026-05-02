import json
import os
DEFAULT_TEMPLATE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'template.json')
MIN_QUESTIONS = 1
MAX_QUESTIONS = 200
MIN_OPTIONS = 2
MAX_OPTIONS = 8

class TemplateError(Exception):
    pass

class TemplateManager:

    def __init__(self, path: str=DEFAULT_TEMPLATE_PATH):
        self._path = path
        self._template = None

    def load(self) -> bool:
        if not os.path.exists(self._path):
            return False
        try:
            with open(self._path, 'r', encoding='utf-8') as f:
                data = json.load(f)
        except json.JSONDecodeError as exc:
            raise TemplateError(f'Template file is not valid JSON: {exc}')
        self._validate(data)
        self._template = data
        return True

    def save(self, num_questions: int, options: list[str], correct_answers: list[list[int]]) -> None:
        existing_calibration = None
        if self._template is not None:
            existing_calibration = self._template.get('calibration')
        data = {'num_questions': num_questions, 'options': options, 'correct_answers': correct_answers}
        if isinstance(existing_calibration, dict):
            row_ratios = existing_calibration.get('row_center_ratios', [])
            col_ratios = existing_calibration.get('col_center_ratios', [])
            if len(row_ratios) == num_questions and len(col_ratios) == len(options):
                data['calibration'] = existing_calibration
        self._validate(data)
        os.makedirs(os.path.dirname(self._path) or '.', exist_ok=True)
        with open(self._path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2)
        self._template = data

    def update_calibration(self, calibration: dict | None) -> None:
        if self._template is None:
            raise TemplateError('No template loaded. Cannot update calibration.')
        data = dict(self._template)
        data['calibration'] = calibration
        self._validate(data)
        os.makedirs(os.path.dirname(self._path) or '.', exist_ok=True)
        with open(self._path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2)
        self._template = data

    def get_template(self) -> dict:
        if self._template is None:
            raise TemplateError('No template loaded. Please set up a template before grading.')
        return self._template

    def is_loaded(self) -> bool:
        return self._template is not None

    def clear(self) -> None:
        self._template = None

    def _validate(self, data: dict) -> None:
        required_keys = {'num_questions', 'options', 'correct_answers'}
        missing = required_keys - data.keys()
        if missing:
            raise TemplateError(f'Template is missing fields: {missing}')
        n = data['num_questions']
        if not isinstance(n, int) or not MIN_QUESTIONS <= n <= MAX_QUESTIONS:
            raise TemplateError(f'num_questions must be an integer between {MIN_QUESTIONS} and {MAX_QUESTIONS}. Got: {n}')
        opts = data['options']
        if not isinstance(opts, list) or not MIN_OPTIONS <= len(opts) <= MAX_OPTIONS:
            raise TemplateError(f'options must be a list with {MIN_OPTIONS}-{MAX_OPTIONS} items.')
        ans = data['correct_answers']
        if not isinstance(ans, list):
            raise TemplateError('correct_answers must be a list.')
        if len(ans) != n:
            raise TemplateError(f'correct_answers has {len(ans)} entries but num_questions is {n}. They must match.')
        num_opts = len(opts)
        for i, entry in enumerate(ans):
            if not isinstance(entry, list):
                raise TemplateError(f'correct_answers[{i}] must be a list of option indices.')
            if len(entry) == 0:
                raise TemplateError(f'correct_answers[{i}] is empty. Please set at least one correct option per question.')
            if len(set(entry)) != len(entry):
                raise TemplateError(f'correct_answers[{i}] contains duplicate indices.')
            for idx in entry:
                if not isinstance(idx, int) or not 0 <= idx < num_opts:
                    raise TemplateError(f'correct_answers[{i}] contains invalid index {idx}. Valid range is 0-{num_opts - 1}.')
        if 'calibration' in data and data['calibration'] is not None:
            cal = data['calibration']
            if not isinstance(cal, dict):
                raise TemplateError('calibration must be an object.')
            if cal.get('version') != 1:
                raise TemplateError('calibration.version must be 1.')
            row_ratios = cal.get('row_center_ratios')
            col_ratios = cal.get('col_center_ratios')
            if not isinstance(row_ratios, list) or not isinstance(col_ratios, list):
                raise TemplateError('calibration must contain row_center_ratios and col_center_ratios lists.')
            if len(row_ratios) != n:
                raise TemplateError(f'calibration.row_center_ratios must have {n} entries.')
            if len(col_ratios) != num_opts:
                raise TemplateError(f'calibration.col_center_ratios must have {num_opts} entries.')
            for rv in row_ratios:
                if not isinstance(rv, (int, float)) or not 0.0 <= float(rv) <= 1.0:
                    raise TemplateError('calibration row ratios must be numbers in [0, 1].')
            for cv in col_ratios:
                if not isinstance(cv, (int, float)) or not 0.0 <= float(cv) <= 1.0:
                    raise TemplateError('calibration col ratios must be numbers in [0, 1].')
