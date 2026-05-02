from dataclasses import dataclass, field

def _is_answer_correct(detected: list[int], expected: list[int]) -> bool:
    detected_unique = sorted(set(detected))
    expected_unique = sorted(set(expected))
    if len(detected_unique) != 1:
        return False
    return detected_unique[0] in set(expected_unique)

@dataclass
class QuestionResult:
    question_number: int
    correct_options: list[int]
    detected_options: list[int]
    is_correct: bool
    is_unanswered: bool

@dataclass
class GradingResult:
    total_questions: int
    correct: int
    wrong: int
    unanswered: int
    score_percent: float
    question_results: list[QuestionResult] = field(default_factory=list)

    @property
    def attempted(self) -> int:
        return self.correct + self.wrong

def grade_sheet(detected_answers: list[list[int]], correct_answers: list[list[int]], option_labels: list[str]) -> GradingResult:
    n = min(len(detected_answers), len(correct_answers))
    question_results = []
    correct_count = 0
    wrong_count = 0
    unanswered_count = 0
    for i in range(n):
        detected = detected_answers[i]
        expected = correct_answers[i]
        is_unanswered = len(detected) == 0
        is_correct = not is_unanswered and _is_answer_correct(detected, expected)
        if is_unanswered:
            unanswered_count += 1
        elif is_correct:
            correct_count += 1
        else:
            wrong_count += 1
        question_results.append(QuestionResult(question_number=i + 1, correct_options=expected, detected_options=detected, is_correct=is_correct, is_unanswered=is_unanswered))
    attempted = correct_count + wrong_count
    score_percent = correct_count / n * 100 if n > 0 else 0.0
    return GradingResult(total_questions=n, correct=correct_count, wrong=wrong_count, unanswered=unanswered_count, score_percent=round(score_percent, 1), question_results=question_results)

def format_option_label(indices: list[int], option_labels: list[str]) -> str:
    if not indices:
        return 'None'
    labels = []
    for idx in indices:
        if 0 <= idx < len(option_labels):
            labels.append(option_labels[idx])
        else:
            labels.append(f'?{idx}')
    return ', '.join(labels)
