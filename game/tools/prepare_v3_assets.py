# -*- coding: utf-8 -*-
"""
prepare_v3_assets.py
1. Subsets OFL CJK fonts (Source Han Serif SC Heavy, Noto Sans SC Medium, SourceCodePro)
   into godot-demo/fonts/ so the exported game has ZERO system font dependencies.
2. Synthesizes expressive procedural WAV sound effects for MilkFrog V3:
   - sfx_laugh.wav (comedic manic rhythmic frog-giggle/cackle)
   - sfx_flop.wav  (rubbery cartoon thud + bounce when MilkFrog flops on its back)
   - sfx_gasp.wav  (quick comedic inhale before roaring laugh)
   - sfx_stamp.wav (crisp resonant wooden seal-stamp thump for result screen)
"""
import math
import os
import re
import struct
import wave
from pathlib import Path
import numpy as np
from fontTools.subset import main as subset_main

ROOT = Path(r"D:\Users\石骐瑞\Documents\deepseek-harness\default-workspace\godot-demo")
FONTS_OUT = ROOT / "fonts"
AUDIO_OUT = ROOT / "audio"
WIN_FONTS = Path(r"C:\Windows\Fonts")


def collect_project_chars() -> str:
    chars = set()
    # Full printable ASCII + common punctuation + symbols + CJK punctuation + numerals
    for cp in range(0x20, 0x7F):
        chars.add(chr(cp))
    extra_symbols = (
        "　、。，．！？：；（）【】《》「」『』—–·•…～∞✿❀★☆✦✧✓✕▲▼◀▶↑↓←→"
        "±×÷≤≥°％‰①②③④⑤⑥ⅠⅡⅢⅣⅤⅥ"
        # Extra UI / settings / ML / cosmetics / achievements / diagnostics vocabulary
        "荷塘游记奶蛙收集大作战送花顺流竞速萤火夜潜莲蓬弹射青荷踏浪锦鲤戏莲"
        "设置音量灵敏度画质低中高自动难度助力模式开关易中难装扮衣橱荷叶帽金铃铛红围巾"
        "莲子印章册通关限时秘藏已解锁装备佩戴卸下默认幽灵回放幽灵舟连击"
        "狂笑倒地抱头拍肚表情短按长按暂停继续重新开始返回主菜单下一篇惜败挑战完成"
        "自适应学习智能推荐提示卡顿重试最佳记录最高得分用时海拔明珠河灯灵珠锦鲤"
        "苍鹭巡逻警觉隐蔽芦荡投石引开落水复归空中驿站金叶弹跃金冠天莲"
        "第一二三四五六七八九十百千万零段最多次落水受击超时未达标调整路线再来一局"
        "按下空格蓄力释放掌舵划桨跃障近路蛙跃冲刺隐蔽显隐提示镜头视角"
        "鼠标键盘手柄操作方案应用保存重置确定取消关闭开启已启用已关闭"
        "经典初版全新升级强化动态模型预测胜率心流区间校准稳定流畅丝滑"
        "晨雾暮色华灯星夜月影水波花瓣金莲银露碧玉翡翠鎏金朱红墨绿绢本"
    )
    chars.update(extra_symbols)

    # Scan all .gd, .json, .tscn files in godot-demo
    for ext in ("*.gd", "*.json", "*.tscn"):
        for p in ROOT.rglob(ext):
            try:
                txt = p.read_text(encoding="utf-8", errors="ignore")
                chars.update(txt)
            except Exception:
                pass

    # Add top ~1500 most common CJK Unified Ideographs from standard range? Keep lean & fast:
    # Include all chars found in scripts + curated set (~1200+ unique chars -> tiny ~300-500 KB TTF!)
    cleaned = "".join(sorted(c for c in chars if ord(c) >= 0x20))
    return cleaned


def subset_fonts():
    FONTS_OUT.mkdir(parents=True, exist_ok=True)
    text = collect_project_chars()
    txt_file = FONTS_OUT / "_charset.txt"
    txt_file.write_text(text, encoding="utf-8")
    print(f"Collected {len(text)} unique glyphs for font subsetting.")

    jobs = [
        (WIN_FONTS / "Source Han Serif SC Heavy (TrueType).ttf", FONTS_OUT / "title_serif.ttf"),
        (WIN_FONTS / "Noto Sans SC Medium (TrueType).otf", FONTS_OUT / "body_sans.otf"),
        (WIN_FONTS / "SourceCodePro-Regular.ttf", FONTS_OUT / "mono_num.ttf"),
    ]
    for src, dst in jobs:
        assert src.exists(), f"Missing system OFL font: {src}"
        args = [
            str(src),
            f"--text-file={txt_file}",
            f"--output-file={dst}",
            "--hinting",
            "--layout-features=*",
            "--glyph-names",
            "--symbol-cmap",
            "--legacy-cmap",
            "--notdef-glyph",
            "--notdef-outline",
            "--recommended-glyphs",
        ]
        try:
            subset_main(args)
        except Exception as exc:
            print(f"  Warning subsetting {src.name} ({exc}); falling back to NotoSerifSC-VF.ttf")
            args[0] = str(WIN_FONTS / "NotoSerifSC-VF.ttf")
            subset_main(args)
        print(f"  Subset {dst.name}: {dst.stat().st_size / 1024:.1f} KB")
    txt_file.unlink(missing_ok=True)


def write_wav(path: Path, samples: np.ndarray, sr: int = 22050):
    samples = np.clip(samples, -0.98, 0.98)
    pcm = (samples * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())
    print(f"  Audio {path.name}: {len(samples)/sr:.2f}s ({path.stat().st_size / 1024:.1f} KB)")


def synth_audio():
    AUDIO_OUT.mkdir(parents=True, exist_ok=True)
    sr = 22050
    rng = np.random.default_rng(42)

    # 1. sfx_gasp.wav — quick comedic inhale before laughing (0.28s)
    t = np.linspace(0, 0.28, int(sr * 0.28), endpoint=False)
    env = np.sin(np.pi * (t / 0.28)) ** 1.4
    freq = 320 + 520 * (t / 0.28) ** 1.5
    phase = 2 * np.pi * np.cumsum(freq) / sr
    noise = rng.normal(0, 0.28, len(t))
    # Simple bandpass-ish smoothing on noise
    noise = np.convolve(noise, np.ones(7) / 7.0, mode="same")
    gasp = env * (0.45 * np.sin(phase) + 0.18 * np.sin(2 * phase) + 0.55 * noise)
    write_wav(AUDIO_OUT / "sfx_gasp.wav", gasp * 0.72, sr)

    # 2. sfx_laugh.wav — bouncy rhythmic frog-cackle (1.45s, 6 "ha-ha-ha" syllables)
    dur = 1.45
    t = np.linspace(0, dur, int(sr * dur), endpoint=False)
    laugh = np.zeros_like(t)
    syllables = [
        (0.02, 0.16, 460.0, 320.0, 0.95),
        (0.20, 0.15, 510.0, 350.0, 1.00),
        (0.38, 0.15, 540.0, 370.0, 1.00),
        (0.56, 0.16, 580.0, 390.0, 1.05),
        (0.76, 0.19, 520.0, 310.0, 0.92),
        (1.00, 0.24, 440.0, 260.0, 0.78),
    ]
    for start, sdur, f0, f1, amp in syllables:
        mask = (t >= start) & (t < start + sdur)
        lt = (t[mask] - start) / sdur
        s_env = (np.sin(np.pi * lt) ** 0.7) * np.exp(-1.4 * lt)
        f = f0 + (f1 - f0) * (lt ** 1.2) + 28.0 * np.sin(2 * np.pi * 24.0 * lt)
        ph = 2 * np.pi * np.cumsum(f) / sr
        # Formant-like harmonics for quirky frog vocal tone
        sig = (
            0.55 * np.sin(ph)
            + 0.35 * np.sin(2.0 * ph + 0.3)
            + 0.22 * np.sin(3.0 * ph)
            + 0.12 * np.sin(4.0 * ph)
        )
        breath = rng.normal(0, 0.10, len(lt))
        laugh[mask] += amp * s_env * (sig + breath)
    write_wav(AUDIO_OUT / "sfx_laugh.wav", laugh * 0.62, sr)

    # 3. sfx_flop.wav — comical rubbery body flop + belly bounce (0.55s)
    t = np.linspace(0, 0.55, int(sr * 0.55), endpoint=False)
    thud_f = 135.0 * np.exp(-9.0 * t) + 42.0
    thud_ph = 2 * np.pi * np.cumsum(thud_f) / sr
    thud = np.exp(-10.0 * t) * np.sin(thud_ph) * 0.90
    # Secondary rubbery "boing" bounce at t=0.14s
    boing = np.zeros_like(t)
    bm = t >= 0.13
    bt = t[bm] - 0.13
    bf = 160.0 + 90.0 * np.sin(2 * np.pi * 7.0 * bt) * np.exp(-5.0 * bt)
    bph = 2 * np.pi * np.cumsum(bf) / sr
    boing[bm] = np.exp(-7.5 * bt) * np.sin(bph) * 0.45
    slap = np.exp(-38.0 * t) * rng.normal(0, 0.35, len(t))
    write_wav(AUDIO_OUT / "sfx_flop.wav", (thud + boing + slap) * 0.80, sr)

    # 4. sfx_stamp.wav — crisp jade/wood seal stamp impact for result screen (0.38s)
    t = np.linspace(0, 0.38, int(sr * 0.38), endpoint=False)
    f_wood = 190.0 * np.exp(-12.0 * t) + 72.0
    ph = 2 * np.pi * np.cumsum(f_wood) / sr
    wood = np.exp(-11.0 * t) * (0.85 * np.sin(ph) + 0.30 * np.sin(2.8 * ph))
    chime = np.exp(-8.5 * t) * (0.28 * np.sin(2 * np.pi * 880 * t) + 0.18 * np.sin(2 * np.pi * 1320 * t))
    click = np.exp(-65.0 * t) * rng.normal(0, 0.42, len(t))
    write_wav(AUDIO_OUT / "sfx_stamp.wav", (wood + chime + click) * 0.78, sr)


if __name__ == "__main__":
    subset_fonts()
    synth_audio()
    print("OK V3 fonts & audio assets prepared.")
