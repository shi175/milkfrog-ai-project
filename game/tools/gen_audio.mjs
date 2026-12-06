// 程序化合成游戏音效（不依赖任何外部素材）
// 用法: node gen_audio.mjs <输出目录>
import { writeFileSync, mkdirSync } from 'node:fs';
import { join } from 'node:path';

const outDir = process.argv[2] || '.';
mkdirSync(outDir, { recursive: true });

const SR = 44100;

function buf(seconds) {
  return new Float32Array(Math.ceil(SR * seconds));
}

function writeWav(name, samples, peaks = 1.0) {
  // 归一化 + 软限幅
  let max = 0;
  for (let i = 0; i < samples.length; i++) max = Math.max(max, Math.abs(samples[i]));
  const g = max > 0 ? peaks / max : 1;
  const n = samples.length;
  const data = Buffer.alloc(n * 2);
  for (let i = 0; i < n; i++) {
    let v = Math.tanh(samples[i] * g * 1.05);
    v = Math.max(-1, Math.min(1, v));
    data.writeInt16LE(Math.round(v * 32767), i * 2);
  }
  const h = Buffer.alloc(44);
  h.write('RIFF', 0); h.writeUInt32LE(36 + data.length, 4); h.write('WAVE', 8);
  h.write('fmt ', 12); h.writeUInt32LE(16, 16); h.writeUInt16LE(1, 20);
  h.writeUInt16LE(1, 22); h.writeUInt32LE(SR, 24); h.writeUInt32LE(SR * 2, 28);
  h.writeUInt16LE(2, 32); h.writeUInt16LE(16, 34);
  h.write('data', 36); h.writeUInt32LE(data.length, 40);
  writeFileSync(join(outDir, name), Buffer.concat([h, data]));
  console.log(`${name}  ${(data.length / 1024).toFixed(0)} KB  ${(n / SR).toFixed(2)}s`);
}

const env = (t, a, d) => (t < a ? t / a : Math.exp(-(t - a) / d));

// 1. 拾取：两个上行音，明亮的三角波 + 泛音
function pickup() {
  const s = buf(0.28);
  const notes = [880, 1320];
  for (let i = 0; i < s.length; i++) {
    const t = i / SR;
    let v = 0;
    notes.forEach((f, k) => {
      const st = k * 0.055;
      if (t >= st) {
        const tt = t - st;
        const e = env(tt, 0.006, 0.10);
        v += Math.sin(2 * Math.PI * f * tt) * e * 0.5;
        v += Math.sin(2 * Math.PI * f * 2 * tt) * e * 0.16;
        v += Math.sin(2 * Math.PI * f * 3.01 * tt) * e * 0.07;
      }
    });
    s[i] = v;
  }
  return s;
}

// 2. 跳跃：短促上滑
function jump() {
  const s = buf(0.20);
  for (let i = 0; i < s.length; i++) {
    const t = i / SR;
    const f = 320 + 520 * (t / 0.20) ** 0.6;
    const e = env(t, 0.004, 0.065);
    s[i] = (Math.sin(2 * Math.PI * f * t) * 0.6 + Math.sin(2 * Math.PI * f * 2 * t) * 0.12) * e;
  }
  return s;
}

// 3. 落地：低频闷响 + 一点点噪声
function land() {
  const s = buf(0.22);
  let seed = 12345;
  for (let i = 0; i < s.length; i++) {
    const t = i / SR;
    const f = 150 * Math.exp(-t / 0.09) + 55;
    const e = env(t, 0.002, 0.05);
    seed = (seed * 1103515245 + 12345) & 0x7fffffff;
    const nz = (seed / 0x7fffffff) * 2 - 1;
    s[i] = (Math.sin(2 * Math.PI * f * t) * 0.85 + nz * 0.12 * Math.exp(-t / 0.02)) * e;
  }
  return s;
}

// 4. 胜利：五声琶音
function win() {
  const seq = [523.25, 659.25, 783.99, 1046.5, 1318.5];
  const s = buf(1.5);
  seq.forEach((f, k) => {
    const st = k * 0.11;
    for (let i = Math.floor(st * SR); i < s.length; i++) {
      const tt = i / SR - st;
      const e = env(tt, 0.008, 0.35);
      s[i] += (Math.sin(2 * Math.PI * f * tt) * 0.45 + Math.sin(2 * Math.PI * f * 2 * tt) * 0.12) * e;
    }
  });
  return s;
}

// 5. 失败：下行三音
function lose() {
  const seq = [392, 329.63, 261.63];
  const s = buf(1.4);
  seq.forEach((f, k) => {
    const st = k * 0.19;
    for (let i = Math.floor(st * SR); i < s.length; i++) {
      const tt = i / SR - st;
      const e = env(tt, 0.01, 0.4);
      s[i] += (Math.sin(2 * Math.PI * f * tt) * 0.5 + Math.sin(2 * Math.PI * f * 0.5 * tt) * 0.2) * e;
    }
  });
  return s;
}

// 6. UI 点击
function click() {
  const s = buf(0.09);
  for (let i = 0; i < s.length; i++) {
    const t = i / SR;
    const e = env(t, 0.001, 0.018);
    s[i] = (Math.sin(2 * Math.PI * 1250 * t) * 0.5 + Math.sin(2 * Math.PI * 2400 * t) * 0.2) * e;
  }
  return s;
}

// 7. 环境 BGM：8 秒无缝循环，四和弦 pad + 心跳低音
function bgm() {
  const dur = 8.0;
  const s = buf(dur);
  const chords = [
    [110.0, 164.81, 220.0, 329.63],
    [98.0, 146.83, 196.0, 293.66],
    [123.47, 185.0, 246.94, 370.0],
    [98.0, 146.83, 196.0, 246.94],
  ];
  const per = dur / chords.length;
  for (let i = 0; i < s.length; i++) {
    const t = i / SR;
    const ci = Math.floor(t / per) % chords.length;
    const local = (t % per) / per;
    // 交叉淡入淡出，保证循环点无爆音
    let v = 0;
    for (const f of chords[ci]) {
      v += Math.sin(2 * Math.PI * f * t + Math.sin(2 * Math.PI * 0.3 * t) * 0.4) * 0.11;
      v += Math.sin(2 * Math.PI * f * 2 * t) * 0.03;
    }
    const shape = 0.55 + 0.45 * Math.sin(Math.PI * local);
    // 每个和弦尾部交叉到下一个和弦：末尾 8% 做淡出补偿
    const fade = local > 0.92 ? (1 - local) / 0.08 : 1;
    // 低频脉冲（每 0.5s 一拍，弱）
    const pulse = Math.exp(-((t * 2) % 1) * 6) * 0.22;
    v = v * shape * fade + Math.sin(2 * Math.PI * 55 * t) * pulse;
    s[i] = v * 0.9;
  }
  return s;
}

writeWav('sfx_pickup.wav', pickup(), 0.85);
writeWav('sfx_jump.wav', jump(), 0.7);
writeWav('sfx_land.wav', land(), 0.75);
writeWav('sfx_win.wav', win(), 0.9);
writeWav('sfx_lose.wav', lose(), 0.85);
writeWav('sfx_click.wav', click(), 0.6);
writeWav('bgm_loop.wav', bgm(), 0.55);