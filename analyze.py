import mediapipe as mp
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision
import cv2
import json
import math
import argparse
from datetime import datetime
from pathlib import Path

# Landmark indices (same as legacy API)
NOSE = 0
LEFT_EAR = 7
RIGHT_EAR = 8
LEFT_SHOULDER = 11
RIGHT_SHOULDER = 12
LEFT_HIP = 23
RIGHT_HIP = 24
LEFT_KNEE = 25
RIGHT_KNEE = 26
LEFT_ANKLE = 27
RIGHT_ANKLE = 28

POSE_CONNECTIONS = [
    (0,1),(1,2),(2,3),(3,7),(0,4),(4,5),(5,6),(6,8),
    (9,10),(11,12),(11,13),(13,15),(15,17),(15,19),(15,21),
    (17,19),(12,14),(14,16),(16,18),(16,20),(16,22),(18,20),
    (11,23),(12,24),(23,24),(23,25),(24,26),(25,27),(26,28),
    (27,29),(28,30),(29,31),(30,32),(27,31),(28,32),
]

MODEL_PATH = str(Path(__file__).parent / "pose_landmarker.task")


def make_landmarker():
    base_options = mp_python.BaseOptions(model_asset_path=MODEL_PATH)
    options = vision.PoseLandmarkerOptions(
        base_options=base_options,
        num_poses=1,
        min_pose_detection_confidence=0.4,
        min_pose_presence_confidence=0.4,
        min_tracking_confidence=0.4,
    )
    return vision.PoseLandmarker.create_from_options(options)


def calc_angle(a, b, c):
    ax, ay = a[0] - b[0], a[1] - b[1]
    cx, cy = c[0] - b[0], c[1] - b[1]
    mag = math.sqrt(ax**2 + ay**2) * math.sqrt(cx**2 + cy**2)
    if mag == 0:
        return 0.0
    return math.degrees(math.acos(max(-1.0, min(1.0, (ax * cx + ay * cy) / mag))))


def lm_px(landmarks, idx, w, h):
    p = landmarks[idx]
    return p.x * w, p.y * h


def draw_landmarks(img, landmarks, w, h):
    out = img.copy()
    for a, b in POSE_CONNECTIONS:
        if a < len(landmarks) and b < len(landmarks):
            x1, y1 = int(landmarks[a].x * w), int(landmarks[a].y * h)
            x2, y2 = int(landmarks[b].x * w), int(landmarks[b].y * h)
            cv2.line(out, (x1, y1), (x2, y2), (0, 0, 255), 2)
    for lm in landmarks:
        cx, cy = int(lm.x * w), int(lm.y * h)
        cv2.circle(out, (cx, cy), 4, (0, 255, 0), -1)
    return out


def load_image(img_path):
    """Load image with EXIF rotation correction via Pillow."""
    import PIL.Image
    import numpy as np
    pil_img = PIL.Image.open(str(img_path))
    # ImageOps.exif_transpose applies EXIF orientation automatically
    from PIL.ImageOps import exif_transpose
    pil_img = exif_transpose(pil_img)
    pil_img = pil_img.convert("RGB")
    img = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)
    return img


def detect(landmarker, img):
    h, w = img.shape[:2]
    rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
    result = landmarker.detect(mp_image)
    if not result.pose_landmarks:
        return None, h, w
    return result.pose_landmarks[0], h, w


def analyze_front(landmarker, img_path):
    img = load_image(img_path)
    landmarks, h, w = detect(landmarker, img)
    if landmarks is None:
        print("[WARN] No pose detected in front image.")
        return {}, img

    l_sh = lm_px(landmarks, LEFT_SHOULDER, w, h)
    r_sh = lm_px(landmarks, RIGHT_SHOULDER, w, h)
    l_hip = lm_px(landmarks, LEFT_HIP, w, h)
    r_hip = lm_px(landmarks, RIGHT_HIP, w, h)
    nose = lm_px(landmarks, NOSE, w, h)
    sh_mid_x = (l_sh[0] + r_sh[0]) / 2
    sh_mid_y = (l_sh[1] + r_sh[1]) / 2

    data = {
        "shoulder_height_diff_px": round(r_sh[1] - l_sh[1], 1),
        "hip_height_diff_px": round(r_hip[1] - l_hip[1], 1),
        "head_tilt_deg": round(
            math.degrees(math.atan2(nose[0] - sh_mid_x, sh_mid_y * 0.15 + 1)), 1
        ),
    }
    return data, draw_landmarks(img, landmarks, w, h)


def analyze_back(landmarker, img_path):
    img = load_image(img_path)
    landmarks, h, w = detect(landmarker, img)
    if landmarks is None:
        print("[WARN] No pose detected in back image.")
        return {}, img

    l_sh = lm_px(landmarks, LEFT_SHOULDER, w, h)
    r_sh = lm_px(landmarks, RIGHT_SHOULDER, w, h)
    l_hip = lm_px(landmarks, LEFT_HIP, w, h)
    r_hip = lm_px(landmarks, RIGHT_HIP, w, h)
    sh_mid_x = (l_sh[0] + r_sh[0]) / 2
    hip_mid_x = (l_hip[0] + r_hip[0]) / 2

    data = {
        "shoulder_height_diff_px": round(r_sh[1] - l_sh[1], 1),
        "hip_height_diff_px": round(r_hip[1] - l_hip[1], 1),
        "spine_lateral_deviation_px": round(sh_mid_x - hip_mid_x, 1),
    }
    return data, draw_landmarks(img, landmarks, w, h)


def analyze_side(landmarker, img_path):
    img = load_image(img_path)
    landmarks, h, w = detect(landmarker, img)
    if landmarks is None:
        print("[WARN] No pose detected in side image.")
        return {}, img

    l_ear_v = landmarks[LEFT_EAR].visibility
    r_ear_v = landmarks[RIGHT_EAR].visibility
    if l_ear_v >= r_ear_v:
        ear_x = landmarks[LEFT_EAR].x * w
        sh_x = landmarks[LEFT_SHOULDER].x * w
        sh_y = landmarks[LEFT_SHOULDER].y * h
        hip_pt = lm_px(landmarks, LEFT_HIP, w, h)
        knee_pt = lm_px(landmarks, LEFT_KNEE, w, h)
        ankle_pt = lm_px(landmarks, LEFT_ANKLE, w, h)
    else:
        ear_x = landmarks[RIGHT_EAR].x * w
        sh_x = landmarks[RIGHT_SHOULDER].x * w
        sh_y = landmarks[RIGHT_SHOULDER].y * h
        hip_pt = lm_px(landmarks, RIGHT_HIP, w, h)
        knee_pt = lm_px(landmarks, RIGHT_KNEE, w, h)
        ankle_pt = lm_px(landmarks, RIGHT_ANKLE, w, h)

    head_offset_x = sh_x - ear_x
    head_forward_deg = math.degrees(math.atan2(head_offset_x, sh_y * 0.2 + 1))
    knee_angle = calc_angle(hip_pt, knee_pt, ankle_pt)

    l_hip = lm_px(landmarks, LEFT_HIP, w, h)
    r_hip = lm_px(landmarks, RIGHT_HIP, w, h)
    l_sh = lm_px(landmarks, LEFT_SHOULDER, w, h)
    r_sh = lm_px(landmarks, RIGHT_SHOULDER, w, h)
    hip_mid_x = (l_hip[0] + r_hip[0]) / 2
    sh_mid_x = (l_sh[0] + r_sh[0]) / 2

    data = {
        "head_forward_deg": round(abs(head_forward_deg), 1),
        "knee_angle_deg": round(knee_angle, 1),
        "knee_hyperextension_deg": round(knee_angle - 180, 1),
        "pelvic_forward_offset_px": round(hip_mid_x - sh_mid_x, 1),
    }
    return data, draw_landmarks(img, landmarks, w, h)


def determine_flags(m):
    flags = []
    front = m.get("front", {})
    back = m.get("back", {})
    side = m.get("side", {})

    if abs(front.get("shoulder_height_diff_px", 0)) > 15:
        flags.append("shoulder_imbalance")
    if abs(front.get("hip_height_diff_px", 0)) > 15:
        flags.append("pelvic_lateral_tilt")
    if abs(back.get("spine_lateral_deviation_px", 0)) > 20:
        flags.append("possible_scoliosis")
    if side.get("head_forward_deg", 0) > 15:
        flags.append("head_forward_posture")
    if side.get("knee_hyperextension_deg", 0) < -5:
        flags.append("knee_hyperextension")
    pfo = side.get("pelvic_forward_offset_px", 0)
    if pfo > 20:
        flags.append("pelvic_anterior_tilt")
    elif pfo < -20:
        flags.append("pelvic_posterior_tilt")

    return flags


def main():
    parser = argparse.ArgumentParser(description="Posture Analysis — static image mode")
    parser.add_argument("--front", required=True)
    parser.add_argument("--back", required=True)
    parser.add_argument("--side", required=True)
    parser.add_argument("--output", default="output")
    args = parser.parse_args()

    out_dir = Path(args.output)
    out_dir.mkdir(exist_ok=True)

    landmarker = make_landmarker()
    measurements = {"timestamp": datetime.now().isoformat()}

    for view, path, fn in [
        ("front", args.front, analyze_front),
        ("back", args.back, analyze_back),
        ("side", args.side, analyze_side),
    ]:
        print(f"Analyzing {view}...")
        result = fn(landmarker, path)
        data, annotated = result if len(result) == 2 else ({}, None)
        measurements[view] = data
        if annotated is not None:
            cv2.imwrite(str(out_dir / f"{view}_annotated.jpg"), annotated)
        print(f"  {data}")

    measurements["flags"] = determine_flags(measurements)
    print(f"\nFlags: {measurements['flags']}")

    with open(out_dir / "measurements.json", "w", encoding="utf-8") as f:
        json.dump(measurements, f, indent=2, ensure_ascii=False)

    print(f"\n完成！结果保存在 {out_dir}/")


if __name__ == "__main__":
    main()
