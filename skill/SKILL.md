---
name: posture-assessment
description: 体态评估 skill。触发时机：用户运行 /posture-assessment 并提供照片目录路径。自动完成：运行分析脚本、加载知识库、生成结构化报告、存入用户档案、输出历史对比。
---

# 体态评估 Skill

## 触发格式

```
/posture-assessment /path/to/photos/
/posture-assessment /path/to/photos/ --user rjj
```

- 照片目录须包含 `front.jpg`、`back.jpg`、`side.jpg`（文件名固定）
- `--user` 省略时默认用户为 `sawa`

## 常量

```
PROJ_DIR = ~/posture-assessment
KNOWLEDGE_DIR = ~/posture-assessment/knowledge
USERS_DIR = ~/posture-assessment/users
```

## 执行步骤（按序完成，不可跳过）

### Step 1 — 解析参数

从用户输入中提取：
- `PHOTO_DIR`：照片目录的绝对路径
- `USER`：`--user` 后的值，默认 `sawa`

验证 `PHOTO_DIR/front.jpg`、`PHOTO_DIR/back.jpg`、`PHOTO_DIR/side.jpg` 均存在。
若缺少任一文件，告知用户并停止。

### Step 2 — 初始化用户目录

若 `USERS_DIR/USER/` 不存在：
```bash
mkdir -p USERS_DIR/USER/assessments
```
写入 `USERS_DIR/USER/profile.json`：
```json
{"name": "USER", "created": "今日日期", "note": ""}
```

### Step 3 — 确定本次输出目录

```python
TODAY = 今日日期（YYYY-MM-DD）
OUT_DIR = USERS_DIR/USER/assessments/TODAY
# 若已存在则追加后缀
if OUT_DIR exists:
    OUT_DIR = USERS_DIR/USER/assessments/TODAY-2
    # 若仍存在则 -3，以此类推
```

创建 OUT_DIR：
```bash
mkdir -p OUT_DIR
```

### Step 4 — 运行 analyze.py

```bash
python3 PROJ_DIR/analyze.py \
  --front PHOTO_DIR/front.jpg \
  --back  PHOTO_DIR/back.jpg \
  --side  PHOTO_DIR/side.jpg \
  --output OUT_DIR
```

完成后 OUT_DIR 应包含：
- `measurements.json`
- `front_annotated.jpg`、`back_annotated.jpg`、`side_annotated.jpg`

若脚本报错，展示错误并停止。

### Step 5 — 加载数据

用 Read 工具读取：
- `OUT_DIR/measurements.json`（本次测量数据）
- `KNOWLEDGE_DIR/thresholds.json`
- `KNOWLEDGE_DIR/problems.json`
- `KNOWLEDGE_DIR/exercises.json`
- `KNOWLEDGE_DIR/muscles.json`

用 Read 工具读取三张标注图做视觉分析：
- `OUT_DIR/front_annotated.jpg`
- `OUT_DIR/back_annotated.jpg`
- `OUT_DIR/side_annotated.jpg`

### Step 6 — 严重程度判断

对 measurements.json 中每个指标，按 thresholds.json 判断：

**higher_worse 指标**（shoulder_height_diff_px / hip_height_diff_px 取绝对值）：
- 绝对值 < mild → 正常
- mild ≤ 绝对值 < moderate → 轻度
- moderate ≤ 绝对值 < severe → 中度
- 绝对值 ≥ severe → 重度

**lower_worse 指标**（knee_hyperextension_deg）：
- 值 > mild（-5）→ 正常
- moderate（-10）< 值 ≤ mild（-5）→ 轻度
- severe（-15）< 值 ≤ moderate（-10）→ 中度
- 值 ≤ severe（-15）→ 重度

对应 measurements.json 中的 flags，匹配 problems.json 中的问题条目。

### Step 7 — 视觉补充

结合三张标注图，识别量化指标无法捕捉的问题：
- 圆肩外观（肩膀向前卷）
- 胸椎后凸（驼背弧度）
- 腹部前突程度
- 其他肉眼可见的体态偏差

将这些问题并入报告，标注"视觉观察"来源。

### Step 8 — 读取历史记录

扫描 `USERS_DIR/USER/assessments/` 下所有子目录（按日期排序），读取每个目录的 `measurements.json`，提取以下字段：
- `side.head_forward_deg`
- `side.pelvic_forward_offset_px`
- `side.knee_hyperextension_deg`
- `front.shoulder_height_diff_px`（取绝对值）
- `back.spine_lateral_deviation_px`（取绝对值）
- `front.hip_height_diff_px`（取绝对值）

统计本次为第 N 次评估。

### Step 9 — 生成 report.md

按以下固定结构生成报告，写入 `OUT_DIR/report.md`：

---

```markdown
# 体态评估报告 · USER
**日期：** YYYY-MM-DD  |  **评估次数：** 第 N 次

---

## 测量数据

| 指标 | 数值 | 正常范围 | 状态 |
|------|------|---------|------|
（列出所有指标，状态用：✅ 正常 / ⚠️ 轻度 / ❗ 中度 / 🔴 重度）

---

## 发现的体态问题

（按严重程度降序排列，重度→中度→轻度）

### N. 问题名称（严重程度）

- **测量值：** X（正常范围 Y）
- **成因：** ...（来自 problems.json 的 cause）
- **肌肉失衡：**
  - 紧张肌群：肌群名
    ![肌群名](../../../../knowledge/muscles/filename.ext)
    *肌群名* — muscles.json 中的 desc
  - 薄弱肌群：肌群名
    ![肌群名](../../../../knowledge/muscles/filename.ext)
    *肌群名* — muscles.json 中的 desc

（possible_scoliosis 问题只写分析，不列肌肉失衡，末尾加"建议就医专业评估"）

---

## 康复训练计划

### 针对「问题名称」

#### 拉伸

**动作名称**
- 做法：
  1. step 1
  2. step 2
- 组数：sets
- ⚠️ 注意：
  - cue 1
  - cue 2

#### 力量训练

**动作名称**
（同上格式）

（possible_scoliosis 跳过此章节）

---

## 历次评估对比

| 日期 | 头前倾° | 骨盆前移px | 膝超伸° | 肩高差px | 脊柱侧偏px |
|------|--------|-----------|--------|---------|-----------|
（列出所有历史记录，最新一行加粗）
| 变化 | ↑/↓ X | ↑/↓ X | ↑/↓ X | ↑/↓ X | ↑/↓ X |

（↓ = 数值减小，对 higher_worse 指标为改善；对 knee_hyperextension 接近0为改善）

**阶段总结：**
（根据各指标变化趋势，用2-4句话自然语言总结：哪些改善了、哪些恶化了、整体趋势评价、下阶段建议重点。若只有1次评估，则描述本次主要发现和建议优先处理的问题）

---

## 注意事项

以上建议仅供参考，基于体表照片分析存在一定局限性。如有关节疼痛、活动受限或症状加重，请停止训练并咨询专业医疗人员或物理治疗师。
```

---

### Step 10 — 完成提示

输出：
```
评估完成！
报告已保存至：OUT_DIR/report.md
本次评估次数：第 N 次

本次发现的问题（按严重程度）：
- [严重程度] 问题名称
- ...

建议优先处理：最严重的 1-2 个问题名称
```
