import cv2
import numpy as np
from preprocessing import load_image, preprocess_pipeline
from sheet_detector import detect_and_rectify, SheetNotFoundError
from bubble_detector import analyse_bubbles, NoBubblesFoundError
from grader import grade_sheet, GradingResult, format_option_label
from template_manager import TemplateManager

class PipelineError(Exception):
    pass

def run_pipeline(image_path: str, template_manager: TemplateManager) -> dict:
    template = template_manager.get_template()
    try:
        raw_img = load_image(image_path)
    except FileNotFoundError as exc:
        raise PipelineError(str(exc))
    stages = preprocess_pipeline(raw_img)
    try:
        warped_bgr, corners = detect_and_rectify(raw_img, stages['edges'])
    except SheetNotFoundError as exc:
        raise PipelineError(f'Sheet detection failed: {exc}\n\nTips:\n  - Place the sheet on a contrasting background (dark table works well).\n  - Ensure all four corners of the sheet are visible.\n  - Avoid heavy shadows across the sheet.')
    debug_corners = raw_img.copy()
    corners_to_draw = np.asarray(corners)
    if corners_to_draw.size > 0:
        corners_to_draw = corners_to_draw.reshape(-1, 1, 2).astype(np.int32)
        cv2.drawContours(debug_corners, [corners_to_draw], -1, (0, 255, 0), 3)
    warped_stages = preprocess_pipeline(warped_bgr)
    warped_thresh = warped_stages['thresh']
    try:
        detected_answers, detected_calibration = analyse_bubbles(warped_thresh, num_questions=template['num_questions'], num_options=len(template['options']), warped_bgr=warped_bgr, calibration=template.get('calibration'), return_calibration=True)
    except NoBubblesFoundError as exc:
        raise PipelineError(f'Bubble detection failed: {exc}\n\nTips:\n  - Ensure the sheet has printed bubble circles (not squares).\n  - Use higher contrast printing or better lighting.')
    try:
        if detected_calibration is not None and template.get('calibration') != detected_calibration:
            template_manager.update_calibration(detected_calibration)
            template = template_manager.get_template()
    except Exception:
        pass
    result = grade_sheet(detected_answers=detected_answers, correct_answers=template['correct_answers'], option_labels=template['options'])
    annotated = _draw_result_overlay(warped_bgr.copy(), warped_thresh, result, template['options'])
    debug_images = {'1_original': raw_img, '2_corners': debug_corners, '3_warped': warped_bgr, '4_threshold': warped_thresh, '5_annotated': annotated}
    return {'result': result, 'warped_image': annotated, 'debug_images': debug_images, 'option_labels': template['options']}

def _draw_result_overlay(warped: np.ndarray, thresh: np.ndarray, result: GradingResult, options: list[str]) -> np.ndarray:
    h, w = warped.shape[:2]
    n = result.total_questions
    banner_h = int(h * 0.08)
    if n == 0:
        return warped
    binary = (thresh > 0).astype(np.uint8)
    row_energy = binary.sum(axis=1)
    active_rows = np.where(row_energy >= max(5, int(0.08 * np.max(row_energy))))[0]
    if len(active_rows) > 0:
        pad = int(h * 0.02)
        grid_top = max(banner_h + 4, int(active_rows.min()) - pad)
        grid_bottom = min(h - 1, int(active_rows.max()) + pad)
    else:
        grid_top = max(banner_h + 4, int(h * 0.1))
        grid_bottom = int(h * 0.9)
    if grid_bottom <= grid_top:
        grid_top = int(h * 0.1)
        grid_bottom = int(h * 0.9)
    row_height = (grid_bottom - grid_top) // n
    for q_result in result.question_results:
        idx = q_result.question_number - 1
        y1 = grid_top + idx * row_height
        y2 = y1 + row_height - 2
        if q_result.is_unanswered:
            color = (0, 215, 255)
        elif q_result.is_correct:
            color = (0, 200, 80)
        else:
            color = (0, 60, 230)
        cv2.rectangle(warped, (4, y1), (w - 4, y2), color, 2)
        label = f'Q{q_result.question_number}'
        cv2.putText(warped, label, (8, y1 + row_height // 2 + 4), cv2.FONT_HERSHEY_SIMPLEX, 0.4, color, 1, cv2.LINE_AA)
        det_txt = format_option_label(q_result.detected_options, options)
        key_txt = format_option_label(q_result.correct_options, options)
        info_txt = f'Det:{det_txt}  Key:{key_txt}'
        cv2.putText(warped, info_txt, (70, y1 + row_height // 2 + 4), cv2.FONT_HERSHEY_SIMPLEX, 0.4, color, 1, cv2.LINE_AA)
    score_text = f'Score: {result.correct}/{result.total_questions}  ({result.score_percent}%)'
    cv2.rectangle(warped, (0, 0), (w, banner_h), (30, 30, 30), -1)
    cv2.putText(warped, score_text, (10, int(banner_h * 0.75)), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2, cv2.LINE_AA)
    return warped
