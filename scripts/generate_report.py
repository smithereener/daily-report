
#!/usr/bin/env python3
"""
Report Generator - 从每日日报数据生成周报/月报/季报/年报

Usage:
  python3 scripts/generate_report.py --type weekly   --end 2026-06-22
  python3 scripts/generate_report.py --type monthly  --year 2026 --month 6
  python3 scripts/generate_report.py --type quarterly --year 2026 --quarter 2
  python3 scripts/generate_report.py --type yearly   --year 2026
  python3 scripts/generate_report.py --type weekly   --end 2026-06-22 --out data/reports/weekly/w2026w26.md
"""

import os
import sys
import json
import argparse
from datetime import datetime, timedelta, date
from collections import defaultdict

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DAILY_DIR = os.path.join(PROJECT_ROOT, "data", "daily")
TASKS_FILE = os.path.join(PROJECT_ROOT, "data", "tasks", "tasks.json")
REPORTS_DIR = os.path.join(PROJECT_ROOT, "data", "reports")


def load_tasks():
    """加载任务列表"""
    with open(TASKS_FILE, "r") as f:
        return json.load(f)


def load_daily_reports():
    """加载所有日报文件"""
    reports = {}
    if not os.path.isdir(DAILY_DIR):
        return reports
    for fname in sorted(os.listdir(DAILY_DIR)):
        if not fname.endswith(".json"):
            continue
        fpath = os.path.join(DAILY_DIR, fname)
        try:
            with open(fpath, "r") as f:
                data = json.load(f)
            day = fname.replace(".json", "")
            reports[day] = data
        except (json.JSONDecodeError, IOError) as e:
            print(f"  [warn] 跳过 {fname}: {e}", file=sys.stderr)
    return reports


def filter_reports(reports, start_date, end_date):
    """按日期范围筛选日报"""
    return {
        day: data
        for day, data in reports.items()
        if start_date <= day <= end_date
    }


def compute_date_range(report_type, **kwargs):
    """根据报告类型计算起止日期"""
    today = date.today()

    if report_type == "weekly":
        end_str = kwargs.get("end")
        if end_str:
            end = datetime.strptime(end_str, "%Y-%m-%d").date()
        else:
            end = today
        start = end - timedelta(days=end.weekday())  # 回到周一
        return start.isoformat(), end.isoformat()

    elif report_type == "monthly":
        y = int(kwargs.get("year", today.year))
        m = int(kwargs.get("month", today.month))
        start = date(y, m, 1)
        if m == 12:
            end = date(y + 1, 1, 1) - timedelta(days=1)
        else:
            end = date(y, m + 1, 1) - timedelta(days=1)
        return start.isoformat(), end.isoformat()

    elif report_type == "quarterly":
        y = int(kwargs.get("year", today.year))
        q = int(kwargs.get("quarter", (today.month - 1) // 3 + 1))
        start_month = (q - 1) * 3 + 1
        start = date(y, start_month, 1)
        if start_month + 3 > 12:
            end = date(y + 1, 1, 1) - timedelta(days=1)
        else:
            end = date(y, start_month + 3, 1) - timedelta(days=1)
        return start.isoformat(), end.isoformat()

    elif report_type == "yearly":
        y = int(kwargs.get("year", today.year))
        start = date(y, 1, 1).isoformat()
        end = date(y, 12, 31).isoformat()
        return start, end

    raise ValueError(f"Unknown report type: {report_type}")


def aggregate_by_task(filtered_reports, tasks_data):
    """按任务聚合所有日报数据"""
    task_map = {}
    for t in tasks_data.get("tasks", []):
        tid = t["id"]
        task_map[tid] = {
            "name": t["name"],
            "category": t.get("category", "Other"),
            "priority": t.get("priority", "medium"),
            "status": t.get("status", "active"),
            "days_worked": 0,
            "progress_entries": [],
            "blocks": [],
            "english_scores": [],
        }

    for day, data in filtered_reports.items():
        for entry in data.get("tasks", []):
            tid = entry.get("id")
            if tid not in task_map:
                # 当日任务不在 tasks.json 中也记录
                if tid not in task_map:
                    task_map[tid] = {
                        "name": entry.get("name", tid),
                        "category": "Other",
                        "priority": "medium",
                        "status": "active",
                        "days_worked": 0,
                        "progress_entries": [],
                        "blocks": [],
                        "english_scores": [],
                    }
            task_map[tid]["days_worked"] += 1
            if entry.get("progress"):
                task_map[tid]["progress_entries"].append((day, entry["progress"]))
            for b in entry.get("blocks", []):
                task_map[tid]["blocks"].append((day, b))

        es = data.get("english_score", {})
        if es and es.get("overall"):
            for tid in task_map:
                task_map[tid]["english_scores"].append(es["overall"])

    return task_map


def build_report_markdown(report_type, date_range, task_map, tasks_data, filtered_reports):
    """生成报告 Markdown"""
    start_str, end_str = date_range
    lines = []

    type_labels = {
        "weekly": "周报",
        "monthly": "月报",
        "quarterly": "季报",
        "yearly": "年报",
    }
    label = type_labels.get(report_type, report_type)

    lines.append(f"# {label} ({start_str} ~ {end_str})")
    lines.append("")
    lines.append(f"**生成日期**: {date.today().isoformat()}")
    lines.append(f"**覆盖天数**: {len(filtered_reports)} 个工作日")
    lines.append("")

    # === 摘要 ===
    lines.append("## 工作摘要")
    lines.append("")
    active = [t for t in task_map.values() if t["status"] == "active"]
    completed = [t for t in task_map.values() if t["status"] == "completed"]
    lines.append(f"- 活跃任务: {len(active)}")
    lines.append(f"- 已完成任务: {len(completed)}")
    lines.append(f"- 总工作天数: {sum(t['days_worked'] for t in task_map.values())}")
    lines.append("")

    # === 任务详情 ===
    lines.append("## 任务进展")
    lines.append("")
    for tid, info in sorted(task_map.items()):
        lines.append(f"### {info['name']} ({info['category']})")
        lines.append(f"- 状态: {info['status']} | 优先级: {info['priority']} | 工作天数: {info['days_worked']}")
        lines.append("")

        if info["progress_entries"]:
            lines.append("**进展记录**:")
            for day, prog in info["progress_entries"]:
                lines.append(f"- {day}: {prog}")
        if info["blocks"]:
            lines.append("")
            lines.append("**遇到的困难**:")
            for day, blk in info["blocks"]:
                lines.append(f"- {day}: {blk}")
        lines.append("")

    # === 英文进步追踪 ===
    all_scores = []
    for day, data in filtered_reports.items():
        es = data.get("english_score", {})
        if es and es.get("overall"):
            all_scores.append((day, es))

    if all_scores:
        lines.append("## 英文表达进步跟踪")
        lines.append("")
        lines.append("| 日期 | 流利度 | 语法 | 词汇 | 总分 |")
        lines.append("|------|--------|------|------|------|")
        for day, es in all_scores:
            lines.append(
                f"| {day} | {es.get('fluency', '-')} | {es.get('grammar', '-')} "
                f"| {es.get('vocabulary', '-')} | {es.get('overall', '-')} |"
            )
        lines.append("")

        # 平均值
        avg_f = sum(es.get("fluency", 0) for _, es in all_scores) / len(all_scores)
        avg_g = sum(es.get("grammar", 0) for _, es in all_scores) / len(all_scores)
        avg_v = sum(es.get("vocabulary", 0) for _, es in all_scores) / len(all_scores)
        avg_o = sum(es.get("overall", 0) for _, es in all_scores) / len(all_scores)
        lines.append(f"**平均**: 流利度 {avg_f:.1f} | 语法 {avg_g:.1f} | 词汇 {avg_v:.1f} | **总分 {avg_o:.1f}**")
        lines.append("")

    # === 改进建议汇总 ===
    all_tips = []
    for day, data in filtered_reports.items():
        for tip in data.get("improvement_tips", []):
            all_tips.append((day, tip))
    if all_tips:
        lines.append("## 改进建议汇总")
        lines.append("")
        for day, tip in all_tips:
            lines.append(f"- [{day}] {tip}")
        lines.append("")

    return "\n".join(lines)


def save_report(report_type, date_range, markdown, output_path=None):
    """保存报告到文件"""
    if output_path:
        path = output_path
    else:
        type_dirs = {"weekly": "weekly", "monthly": "monthly",
                     "quarterly": "quarterly", "yearly": "yearly"}
        subdir = type_dirs.get(report_type, "other")
        dir_path = os.path.join(REPORTS_DIR, subdir)
        os.makedirs(dir_path, exist_ok=True)
        start_str = date_range[0]
        path = os.path.join(dir_path, f"{report_type}_{start_str}.md")

    with open(path, "w") as f:
        f.write(markdown)
    return path


def main():
    parser = argparse.ArgumentParser(description="生成工作汇总报告")
    parser.add_argument("--type", required=True,
                        choices=["weekly", "monthly", "quarterly", "yearly"])
    parser.add_argument("--end", help="周报截止日期 YYYY-MM-DD")
    parser.add_argument("--year", help="年份")
    parser.add_argument("--month", help="月份 (1-12)")
    parser.add_argument("--quarter", help="季度 (1-4)")
    parser.add_argument("--out", help="输出文件路径")

    args = parser.parse_args()

    tasks_data = load_tasks()
    all_reports = load_daily_reports()

    kwargs = {}
    for k in ["end", "year", "month", "quarter"]:
        v = getattr(args, k, None)
        if v:
            kwargs[k] = v

    date_range = compute_date_range(args.type, **kwargs)
    filtered = filter_reports(all_reports, date_range[0], date_range[1])

    print(f"\n📊 正在生成 {args.type} 报告...")
    print(f"   日期范围: {date_range[0]} ~ {date_range[1]}")
    print(f"   找到 {len(filtered)} 天日报")

    if not filtered:
        print("   ⚠️  该时间段内没有日报数据")
        return

    task_map = aggregate_by_task(filtered, tasks_data)
    markdown = build_report_markdown(args.type, date_range, task_map, tasks_data, filtered)
    saved_path = save_report(args.type, date_range, markdown, args.out)

    print(f"   ✅ 已保存至: {saved_path}")
    print()
    print(markdown)


if __name__ == "__main__":
    main()
