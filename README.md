# Posture Assessment · 体态评估系统

基于 MediaPipe 姿态检测 + Claude AI 分析的本地体态评估工具。拍三张照片，自动输出体态问题报告和针对性康复训练计划。

---

## 功能概览

- **客观测量**：MediaPipe 从正/背/侧三张照片中检测 33 个人体关键点，计算头前倾角、肩膀不对称、脊柱侧偏、膝超伸、骨盆前移等 6 项量化指标
- **AI 分析**：Claude 读取测量数据 + 标注图，结合外置知识库（阈值、肌肉失衡、训练动作），生成标准化 Markdown 报告
- **训练计划**：每个体态问题配有拉伸（松解紧张肌群）+ 力量训练（强化薄弱肌群）两个模块，附注意事项
- **肌群图库**：报告内嵌 Wikipedia 来源的肌群解剖示意图，直观对应每块肌肉的位置
- **多用户档案**：按用户建档，历次评估数据按日期存储，自动生成历史对比表
- **Claude Code Skill**：封装为 `/posture-assessment` 指令，一条命令完成从分析到出报告的全流程

---

## 工作原理

```
照片（正/背/侧）
    ↓
analyze.py（MediaPipe 检测关键点）
    ↓
measurements.json + 标注图
    ↓
Claude AI（读取数据 + 知识库 + 视觉分析）
    ↓
report.md（体态报告 + 康复训练计划）
```

代码只做一件事：客观测量。判断、解释、生成报告全部由 Claude 完成，分析规则外置于 `knowledge/` 目录，便于调整。

---

## 环境要求

- Python 3.9+
- pip3
- [Claude Code](https://claude.ai/code)（生成报告所需）
- 网络连接（首次运行需下载模型和肌群图片）

---

## 安装步骤

### 1. 克隆项目

```bash
git clone https://github.com/your-username/posture-assessment.git
cd posture-assessment
```

### 2. 安装 Python 依赖

```bash
pip3 install -r requirements.txt
```

依赖项：
- `mediapipe >= 0.10.0`（姿态检测）
- `opencv-python >= 4.8.0`（图像处理）
- `Pillow`（EXIF 方向自动修正）

### 3. 下载姿态检测模型

MediaPipe Tasks 模型文件（约 30MB），放在项目根目录：

```bash
curl -L -o pose_landmarker.task \
  "https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_heavy/float16/latest/pose_landmarker_heavy.task"
```

### 4. 下载肌群示意图

从 Wikipedia 自动下载约 14 张肌群解剖图：

```bash
python3 fetch_muscles.py
```

图片保存至 `knowledge/muscles/`，运行一次即可。

### 5. 安装 Claude Code Skill（可选）

将 skill 复制到 Claude Code 的 skills 目录，即可使用 `/posture-assessment` 指令：

```bash
mkdir -p ~/.claude/skills/posture-assessment
cp skill/SKILL.md ~/.claude/skills/posture-assessment/
```

---

## 使用方式

### 方式一：使用 Claude Code Skill（推荐）

**准备照片**

在一个目录下放置三张照片，文件名固定为：

| 文件名 | 内容 |
|--------|------|
| `front.jpg` | 正面站立，双臂自然下垂 |
| `back.jpg` | 背面站立，双臂自然下垂 |
| `side.jpg` | 侧面站立（左或右均可） |

> iPhone 拍摄的照片可用符号链接指向原文件：
> ```bash
> ln -sf IMG_XXXX.JPG front.jpg
> ```

**触发 skill**

在 Claude Code 中输入：

```
/posture-assessment /path/to/photos/
```

指定用户：

```
/posture-assessment /path/to/photos/ --user yourname
```

Claude 将自动完成：运行分析 → 读取知识库 → 视觉分析 → 生成报告 → 存入用户档案。

---

### 方式二：手动运行

**Step 1：运行分析脚本**

```bash
python3 analyze.py \
  --front /path/to/front.jpg \
  --back  /path/to/back.jpg \
  --side  /path/to/side.jpg \
  --output output/
```

输出到 `output/` 目录：
- `measurements.json`（测量数据）
- `front_annotated.jpg`、`back_annotated.jpg`、`side_annotated.jpg`（关键点标注图）

**Step 2：在 Claude Code 中生成报告**

上传以下文件，发送 `PROMPT.md` 中的提示词：
- `output/measurements.json`
- `output/front_annotated.jpg`
- `output/back_annotated.jpg`
- `output/side_annotated.jpg`

---

## 输出示例

报告包含以下章节：

```
# 体态评估报告 · 用户名
## 测量数据（含状态：✅ 正常 / ⚠️ 轻度 / ❗ 中度 / 🔴 重度）
## 发现的体态问题（含成因、肌肉失衡图示）
## 康复训练计划（拉伸 + 力量训练，含注意事项）
## 历次评估对比（指标变化趋势表）
## 注意事项
```

---

## 项目结构

```
posture-assessment/
├── analyze.py              # MediaPipe 姿态分析脚本
├── fetch_muscles.py        # 肌群图片下载脚本（运行一次）
├── requirements.txt        # Python 依赖
├── PROMPT.md               # 手动模式的 Claude 提示词
├── skill/
│   └── SKILL.md            # Claude Code /posture-assessment skill
└── knowledge/
    ├── thresholds.json     # 各指标的轻/中/重严重程度阈值
    ├── problems.json       # 体态问题定义（成因、紧张/薄弱肌群）
    ├── exercises.json      # 康复训练动作库（拉伸+力量，含注意事项）
    ├── muscles.json        # 肌群信息（英文名、图片路径、描述）
    └── muscles/            # 肌群解剖示意图（fetch_muscles.py 下载）
```

知识库文件为纯 JSON，可直接编辑调整阈值或增减训练动作。

---

## 检测指标说明

| 指标 | 来源视角 | 正常范围 | 说明 |
|------|---------|---------|------|
| 头前倾角 | 侧面 | < 15° | 耳朵相对肩膀的前移程度 |
| 肩膀高度差 | 正面/背面 | < 10 px | 左右肩高度不对称 |
| 髋部高度差 | 正面/背面 | < 10 px | 骨盆侧倾参考 |
| 脊柱侧向偏移 | 背面 | < 15 px | 肩中点与髋中点的水平偏移 |
| 膝超伸角度 | 侧面 | > -5° | 膝关节过度向后锁定 |
| 骨盆前移偏移 | 侧面 | < ±20 px | 髋部相对肩膀的前后位移 |

> 所有 px 值为相对于图像尺寸的像素差，在不同拍摄距离下具有可比性，但建议在相同条件下拍摄以提高历史对比准确性。

---

## 拍摄建议

- 着紧身或较少衣物，确保体型轮廓清晰
- 自然站立，不刻意挺胸或收腹
- 全身入镜（头顶到脚踝）
- 光线均匀，避免背光
- 尽量保持每次拍摄的距离和角度一致，以便历史对比

---

## 已知限制

- 骨盆前移指标对侧面照片的朝向（面向左/右）敏感，同一照片多次运行可能出现符号差异，建议结合视觉判断
- 脊柱侧偏为体表检测，不能替代 X 光，仅供初步参考
- 模型精度受拍摄质量影响，建议在相同条件下重复拍摄取平均

---

## 免责声明

本工具基于计算机视觉进行体表分析，结果仅供参考。如有关节疼痛、活动受限或其他身体不适，请停止训练并咨询专业医疗人员或物理治疗师。
