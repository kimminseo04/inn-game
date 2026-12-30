"""규칙(InnCore)이 놓은 조각, 간판, 등불을 장소별 JSON으로 꺼낸다. 배경은 이 자리를 그대로 따른다.
python3 dump_parts.py <출력 파일>"""
import json, os, subprocess, sys, tempfile
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
SCENES = {"inn_day": (0, 0, 0), "inn_night": (0, 1, 1), "p1": (1, 1, 1), "p2": (2, 1, 1), "p3_day": (3, 0, 1), "p3_night": (3, 1, 1), "p4": (4, 1, 1), "p5": (5, 1, 1)}


def dump():
    exe = os.path.join(tempfile.mkdtemp(), "runner")
    subprocess.check_call(["g++", "-std=c++20", "-O1", os.path.join(ROOT, "Tests/unreal-core/runner.cpp"), os.path.join(ROOT, "Source/InnGame/InnCore.cpp"), os.path.join(ROOT, "Source/InnGame/InnCoreMap.cpp"), "-o", exe])
    out = {}
    for name, (level, night, open_) in SCENES.items():
        # 저장이 있는 상태로 켜고 이어하기를 누른다
        text = "V\t%d\t%d\t0\t3\t%d\t0\t물독\nF 0.016\nP 0\nF 0.016\nP 0\nF 0.016\n" % (level, night, open_)
        lines = subprocess.run([exe], input=text, capture_output=True, text=True).stdout.splitlines()
        out[name] = json.loads([l for l in lines if l.startswith("W")][-1][1:])
        s = out[name]["signs"]
        print(name, len(out[name]["parts"]), [x[0] for x in s])
    return out


if __name__ == "__main__":
    json.dump(dump(), open(sys.argv[1], "w"), ensure_ascii=False)
