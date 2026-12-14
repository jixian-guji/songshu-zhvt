# -*- coding: utf-8 -*-
r"""《宋书》底本解析器
底本：C:/git/daizhigev20/史藏/正史/宋书.txt（点校本白文，带全角标点，无注）

结构（100 卷）：
  卷首目录   L0..L103「卷一 本纪第一」共 100 行（无篇名）
  正文篇名行 本纪第一　武帝上 / 志第一　志序  历上 / 列传第四十二　刘穆之  王弘
              （部类＋序数＋全角空格＋篇名，篇名可含多个全角空格分隔的人名）
  正文段     2 个全角空格缩进，含句读标点

切分策略：正文篇名行（i>103）为锚点；篇名即同行全角空格后的全部内容。
卷次：本纪 1–10 / 志 11–40 / 列传 41–100（部类内序数 + 偏移）。
"""
import re
import json
import os
import sys

W = os.path.dirname(os.path.abspath(__file__))
os.chdir(W)

SRC = "C:/git/daizhigev20/史藏/正史/宋书.txt"

# 正文篇名行：本纪第一　武帝上（部类、序数、全角空格、篇名）
RE_HEAD = re.compile(r"^(本纪|志|列传)第([一二三四五六七八九十百]+)[\s\u3000]+(.+?)\s*$")
# 卷首目录行：卷一 本纪第一
RE_TOC = re.compile(r"^(卷[一二三四五六七八九十百]+)\s+(本纪|志|列传)第([一二三四五六七八九十百]+)\s*$")

CN = {"〇": 0, "零": 0, "一": 1, "二": 2, "三": 3, "四": 4,
      "五": 5, "六": 6, "七": 7, "八": 8, "九": 9}


def cn2int(s):
    total, num = 0, 0
    for ch in s:
        if ch in CN:
            num = CN[ch]
        elif ch == "十":
            total += (num if num else 1) * 10
            num = 0
        elif ch == "百":
            total += (num if num else 1) * 100
            num = 0
    return total + num


def cn_str(n):
    """int → 中文数字，与底本卷次写法一致（一百 / 一百一十）。"""
    if n < 10:
        return CN.get(str(n), str(n)) if isinstance(n, str) else "零一二三四五六七八九"[n]
    d = "零一二三四五六七八九"
    if n < 20:
        return "十" + (d[n % 10] if n % 10 else "")
    if n < 100:
        return d[n // 10] + "十" + (d[n % 10] if n % 10 else "")
    r = n % 100
    return "一百" + (("零" + d[r]) if r < 10 and r else (d[r // 10] + "十" + (d[r % 10] if r % 10 else "") if r else ""))


def parse():
    lines = open(SRC, encoding="utf-8-sig").read().splitlines()

    # ① 卷首目录（100 行）→ 卷次字串与部类序数
    toc = []
    for l in lines[:110]:
        m = RE_TOC.match(l.strip())
        if m:
            toc.append((m.group(1), m.group(2), m.group(3)))
    assert len(toc) == 100, "目录行数 %d ≠ 100" % len(toc)

    # ② 正文篇名行（跳过目录区）
    marks = []
    for i, l in enumerate(lines):
        if i <= 103:
            continue
        m = RE_HEAD.match(l.strip())
        if m:
            marks.append((i, m.group(1), m.group(2), m.group(3).strip(), l.strip()))
    assert len(marks) == 100, "正文篇名行数 %d ≠ 100" % len(marks)

    # ③ 逐卷切分
    OFF = {"本纪": 0, "志": 10, "列传": 40}
    vols = []
    for k, (li, bu, ordn, head, raw) in enumerate(marks):
        end = marks[k + 1][0] if k + 1 < len(marks) else len(lines)
        paras = [l.strip() for l in lines[li + 1:end] if l.strip()]
        no = OFF[bu] + cn2int(ordn)
        juanstr, tbu, tord = toc[no - 1]
        assert tbu == bu and cn2int(tord) == cn2int(ordn), (no, bu, ordn, toc[no - 1])
        # 书口短名：篇名取第一个全角空格/标点前的主名；过长截 7 字
        short = re.split(r"[\u3000（）○，、]", head, 1)[0].strip()
        if len(short) > 7:
            short = short[:7]
        vols.append({
            "no": no,
            "bu": bu,
            "ord": ordn,
            "title": bu + "第" + ordn,     # 卷首第二行：本纪第一
            "head": head,                  # 篇名：武帝上 / 刘穆之  王弘
            "short": short,                # 书口章题
            "juanstr": juanstr,            # 卷一 / 卷一百
            "paras": paras,
        })
    vols.sort(key=lambda v: v["no"])
    return vols


if __name__ == "__main__":
    vols = parse()
    from collections import Counter
    print("卷数", len(vols), "| 部类", dict(Counter(v["bu"] for v in vols)))
    nos = [v["no"] for v in vols]
    print("卷次范围", min(nos), "-", max(nos), "| 连续", nos == list(range(1, 101)))
    bad = [v for v in vols if not v["head"] or not v["paras"]]
    print("篇题或正文为空", len(bad), [(v["no"], v["head"][:20]) for v in bad[:5]])
    han = sum(len(re.findall(r"[\u4e00-\u9fff]", "".join(v["paras"]))) for v in vols)
    print("正文汉字", han)
    L = sorted([(len(v["head"]), v["no"], v["head"][:30]) for v in vols], reverse=True)
    print("最长篇题 top5", L[:5])
    print("书口短名样本", [(v["no"], v["short"]) for v in vols[:3]],
          [(v["no"], v["short"]) for v in vols[-3:]])
    json.dump(vols, open("vols.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("已写 vols.json")
