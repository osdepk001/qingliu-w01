"""将本地 BOM 写入离线预算页。默认只更新 docs/cost.html 内的 JSON。"""
import argparse
import csv
from decimal import Decimal
import io
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent.parent
CSV_FILE = ROOT / "docs" / "bom.csv"
WEB_FILE = ROOT / "docs" / "cost.html"
BASE = "配置分组 位号或标识 名称 封装或型号 规格 数量 单位 假设单价_元 预算小计_元 备注_非实时报价".split()
EXTRA = "制造商参考 参考型号 立创编号 来料检查 资料链接".split()
GROUPS = ("共用主机", "干测附件", "水实验", "辅助盒")
SLOT = re.compile(r'(<script id="bom" type="application/json">)(.*?)(</script>)', re.S)


def read_bom(handle):
    """保留原始文本、顺序和参考字段，先精确核对人民币分位与计入组别。"""
    rows = list(csv.reader(handle, strict=True))
    if not rows or rows[0] not in (BASE, BASE + EXTRA):
        raise ValueError("不匹配 10 列或 15 列物料表头")
    sums = {group: Decimal(0) for group in GROUPS}
    names = set()
    for line, row in enumerate(rows[1:], 2):
        if len(row) != len(rows[0]):
            raise ValueError(f"第 {line} 行列数不符")
        if row[0] not in sums or any(not row[i].strip() for i in (1, 2, 6)):
            raise ValueError(f"第 {line} 行分组、标识、名称或单位不正确")
        if not re.fullmatch(r'[0-9]+', row[5]) or not 1 <= int(row[5]) <= 999999:
            raise ValueError(f"第 {line} 行须使用正整数数量")
        if not all(re.fullmatch(r'[0-9]+(?:\.[0-9]{1,2})?', row[i]) for i in (7, 8)):
            raise ValueError(f"第 {line} 行金额须非负且最多两位小数")
        price, total = Decimal(row[7]), Decimal(row[8])
        if price > Decimal("99999.99") or price * int(row[5]) != total:
            raise ValueError(f"第 {line} 行单价过大或单价乘数量与小计不符")
        names.add(row[0])
        sums[row[0]] += total
    if names != set(GROUPS):
        raise ValueError("物料表缺少分组")
    return rows, sums


def embed(html, rows):
    """把尖括号编码为 JSON 转义序列，防止资料文本提前闭合数据块。"""
    if len(SLOT.findall(html)) != 1:
        raise ValueError("页面须有且仅有一个 bom 数据块")
    raw = json.dumps(rows, ensure_ascii=False, separators=(",", ":"))
    raw = raw.replace("<", r"\u003c").replace(">", r"\u003e").replace("&", r"\u0026")
    result = SLOT.sub(lambda match: match[1] + raw + match[3], html)
    if json.loads(SLOT.search(result)[2]) != rows:
        raise ValueError("预算页面数据回读校验失败")
    return result


def self_test():
    def parse(rows):
        handle = io.StringIO(newline="")
        csv.writer(handle).writerows(rows)
        handle.seek(0)
        return read_bom(handle)

    for columns in (BASE, BASE + EXTRA):
        sample = [columns]
        for group in reversed(GROUPS):
            sample.append([group, "F1 F2", "保险丝", "直插", "规格", "2", "只", "1.50", "3.00",
                           '夹具, "备注"\n</script>'] + ["A&B"] * (len(columns) - len(BASE)))
        rows, sums = parse(sample)
        stub = '<script id="bom" type="application/json">[]</script>'
        rendered = embed(stub, rows)
        if rows != sample or any(s != 3 for s in sums.values()) or rendered.count("</script>") != 1:
            raise ValueError("表格转义回归失败")
        if embed(rendered, rows) != rendered:
            raise ValueError("同步未保持幂等")
        for i, bad in [(0, "未知分组"), (5, "0"), (7, "-1.50"), (7, "0.001"), (8, "2.99")]:
            broken = [r[:] for r in sample]
            broken[1][i] = bad
            try:
                parse(broken)
            except ValueError:
                continue
            raise ValueError("错误物料没有被拒绝")
    print("通过 10 和 15 列表头、重排、引号换行、数据块转义、重复同步与数值边界测试")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--check", action="store_true", help="仅核对页面和 BOM 是否同步")
    group.add_argument("--self-test", action="store_true", help="只用内存中的虚构数据测试同步逻辑")
    args = parser.parse_args()
    if args.self_test:
        self_test()
        return
    with CSV_FILE.open(encoding="utf-8-sig", newline="") as handle:
        rows, sums = read_bom(handle)
    previous = WEB_FILE.read_text(encoding="utf-8")
    updated = embed(previous, rows)
    if previous != updated:
        if args.check:
            raise SystemExit("预算页和 BOM 不一致，请执行 python3 -B tools/sync_cost.py")
        WEB_FILE.write_text(updated, encoding="utf-8")
    main_cost, dry, wet, optional = (sums[k] for k in GROUPS)
    print(f"预算页与 BOM 一致，共 {len(rows)-1} 行 {len(rows[0])} 列。"
          f"主机 {main_cost:.2f}，干测 {main_cost+dry:.2f}，"
          f"含辅助盒水实验 {main_cost+wet+optional:.2f}，全部配齐 {sum(sums.values()):.2f} 元。")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, csv.Error, OSError) as err:
        raise SystemExit(f"未能同步。{err}")
