"""
从 Wikipedia REST API 下载肌群示意图到 knowledge/muscles/
用法: python3 fetch_muscles.py
"""
import json
import urllib.request
import urllib.parse
import os
import time

OUTPUT_DIR = "knowledge/muscles"

WIKI_TITLES = {
    "iliopsoas": "Iliopsoas",
    "rectus_femoris": "Rectus_femoris_muscle",
    "gluteus_maximus": "Gluteus_maximus_muscle",
    "transversus_abdominis": "Transversus_abdominis_muscle",
    "hamstrings": "Hamstring",
    "quadriceps_femoris": "Quadriceps_femoris_muscle",
    "gluteus_medius": "Gluteus_medius_muscle",
    "sternocleidomastoid": "Sternocleidomastoid_muscle",
    "pectoralis_minor": "Pectoralis_minor_muscle",
    "longus_colli": "Longus_colli_muscle",
    "trapezius": "Trapezius_muscle",
    "rhomboid_major": "Rhomboid_major_muscle",
    "serratus_anterior": "Serratus_anterior_muscle",
    "quadratus_lumborum": "Quadratus_lumborum_muscle",
}

def get_thumbnail_url(wiki_title):
    encoded = urllib.parse.quote(wiki_title)
    api_url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{encoded}"
    req = urllib.request.Request(api_url, headers={"User-Agent": "PostureAssessment/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read())
            thumb = data.get("thumbnail", {})
            return thumb.get("source")
    except Exception as e:
        print(f"  [ERR] API 请求失败: {e}")
        return None

def download_image(url, dest_path):
    req = urllib.request.Request(url, headers={"User-Agent": "PostureAssessment/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            with open(dest_path, "wb") as f:
                f.write(resp.read())
        return True
    except Exception as e:
        print(f"  [ERR] 下载失败: {e}")
        return False

def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    downloaded = {}

    with open("knowledge/muscles.json", encoding="utf-8") as f:
        muscles = json.load(f)

    for zh_name, info in muscles.items():
        en = info["en"]
        dest = info["image"]

        if dest in downloaded:
            print(f"[SKIP] {zh_name} → 已下载 {dest}")
            continue

        if os.path.exists(dest):
            print(f"[SKIP] {zh_name} → 文件已存在")
            downloaded[dest] = True
            continue

        wiki_title = WIKI_TITLES.get(en)
        if not wiki_title:
            print(f"[SKIP] {zh_name} → 无 Wikipedia 标题映射")
            continue

        print(f"[DOWN] {zh_name} ({wiki_title}) ...")
        url = get_thumbnail_url(wiki_title)
        if not url:
            print(f"  [FAIL] 未找到缩略图")
            continue

        ext = url.split(".")[-1].split("?")[0].lower()
        actual_dest = dest.replace(".png", f".{ext}") if ext != "png" else dest

        if download_image(url, actual_dest):
            if actual_dest != dest:
                print(f"  → 保存为 {actual_dest}（非 PNG，请手动更新 muscles.json）")
            else:
                print(f"  → 保存为 {actual_dest}")
            downloaded[dest] = True
        else:
            print(f"  [FAIL] {zh_name}")

        time.sleep(0.5)

    print(f"\n完成。已下载 {len(downloaded)} 张图片到 {OUTPUT_DIR}/")

if __name__ == "__main__":
    main()
