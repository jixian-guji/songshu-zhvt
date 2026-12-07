# -*- coding: utf-8 -*-
"""扫描宋书底本全部特殊字符，输出待定字清单（PUA / 全角拉丁 / 裸拆字 / 缺字）。"""
import json
import re
import collections
import os

W = os.path.dirname(os.path.abspath(__file__))
os.chdir(W)
vols = json.load(open("vols.json", encoding="utf-8"))

def ctx(s, i, r=22):
    return s[max(0, i - r):i + r].replace("\n", " ")

def scan():
    groups = collections.defaultdict(list)
    for v in vols:
        body = "\n".join(v["paras"])
        for i, ch in enumerate(body):
            o = ord(ch)
            if 0xE000 <= o <= 0xF8FF:
                groups["PUA"].append((v["no"], ch, o, ctx(body, i)))
            elif 0xFF21 <= o <= 0xFF5A:
                groups["全角拉丁"].append((v["no"], ch, o, ctx(body, i)))
            elif ch in "囗□":
                groups["缺字"].append((v["no"], ch, o, ctx(body, i)))
        # 裸部首拆字
        for m in re.finditer(r"[讠钅纟礻衤忄扌犭彳][\u4e00-\u9fff]", body):
            groups["裸拆字"].append((v["no"], m.group(0), 0, ctx(body, m.start())))
    return groups

if __name__ == "__main__":
    g = scan()
    for name, items in g.items():
        c = collections.Counter(x[1] for x in items)
        print("\n========== %s：%d 种 / %d 处 ==========" % (name, len(c), len(items)))
        if name in ("PUA", "全角拉丁"):
            for ch, n in c.most_common():
                ex = next(x[3] for x in items if x[1] == ch)
                print("  U+%04X %-4s ×%-3d  %s" % (ord(ch), ch, n, ex))
        elif name == "裸拆字":
            for ch, n in c.most_common(40):
                print("  %-4s ×%-3d" % (ch, n))
    with open("special_scan.json", "w", encoding="utf-8") as f:
        json.dump({k: [[x[0], x[1], x[2], x[3]] for x in v] for k, v in g.items()},
                  f, ensure_ascii=False, indent=1)
    print("\n已写 special_scan.json")
