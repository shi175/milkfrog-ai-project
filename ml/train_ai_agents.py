# -*- coding: utf-8 -*-
"""
train_ai_agents.py
Trains compact 2-layer MLP neural policies (2x32 hidden units, tanh) exported as pure JSON
weights for zero-dependency GDScript forward inference in Godot 4.7.2:
  1. Smart Heron Pursuit Policy (3 difficulty checkpoints: easy/medium/hard)
     Input (6): [rel_x, rel_z, dist_norm, player_speed_norm, in_refuge, patrol_dist_norm]
     Output (3): [move_x, move_z, swoop_logit]
  2. Behavioral-Cloning Race Rival Boat Policy (3 checkpoints: easy/medium/hard)
     Input (5): [lat_norm, gate_side, gate_dist_norm, obs_side, obs_dist_norm]
     Output (3): [steer_cmd, boost_prob, jump_prob]
"""
import json
from pathlib import Path

import numpy as np
from sklearn.metrics import r2_score
from sklearn.neural_network import MLPRegressor

ROOT = Path(r"D:\Users\石骐瑞\Documents\deepseek-harness\default-workspace")
ML_DIR = ROOT / "ml"
GODOT_DATA = ROOT / "godot-demo" / "data"


def export_mlp(mlp: MLPRegressor) -> dict:
    return {
        "layers": [
            {
                "W": [[round(float(x), 5) for x in row] for row in W.tolist()],
                "b": [round(float(x), 5) for x in b.tolist()],
            }
            for W, b in zip(mlp.coefs_, mlp.intercepts_)
        ],
        "activation": "tanh",
    }


def train_heron_policy():
    rng = np.random.default_rng(202601)
    N = 4000
    rel_x = rng.uniform(-1.0, 1.0, N)
    rel_z = rng.uniform(-1.0, 1.0, N)
    dist = np.clip(np.sqrt(rel_x ** 2 + rel_z ** 2), 0.02, 1.4)
    p_spd = rng.uniform(0.0, 1.0, N)
    in_refuge = (rng.random(N) < 0.25).astype(np.float64)
    patrol_dist = rng.uniform(0.0, 1.2, N)

    X = np.column_stack([rel_x, rel_z, dist, p_spd, in_refuge, patrol_dist])
    # Optimal reward-shaped teacher: pursue & intercept player when visible & not too far from patrol;
    # disengage & return to patrol if player is hidden in reed refuge or patrol_dist > 0.95.
    dir_x = rel_x / (dist + 1e-5)
    dir_z = rel_z / (dist + 1e-5)
    chase = ((in_refuge < 0.5) & (dist < 0.85) & (patrol_dist < 0.95)).astype(np.float64)
    # Lead target slightly if player is moving fast
    move_x = np.where(chase > 0.5, dir_x * (0.75 + 0.25 * p_spd), -rel_x * 0.25)
    move_z = np.where(chase > 0.5, dir_z * (0.75 + 0.25 * p_spd), -rel_z * 0.25)
    swoop = np.where((chase > 0.5) & (dist < 0.34), 0.92, -0.85)
    Y = np.column_stack([np.clip(move_x, -1, 1), np.clip(move_z, -1, 1), swoop])

    checkpoints = {}
    scores = {}
    for tier, iters in [("easy", 12), ("medium", 45), ("hard", 160)]:
        mlp = MLPRegressor(
            hidden_layer_sizes=(32, 32),
            activation="tanh",
            max_iter=iters,
            learning_rate_init=0.008,
            random_state=42,
        )
        mlp.fit(X[:3200], Y[:3200])
        pred = mlp.predict(X[3200:])
        r2 = round(float(r2_score(Y[3200:], pred)), 4)
        checkpoints[tier] = export_mlp(mlp)
        scores[tier] = r2
    return checkpoints, scores


def train_race_rival_policy():
    rng = np.random.default_rng(202602)
    N = 4000
    lat = rng.uniform(-1.0, 1.0, N)
    gate_side = rng.choice([-1.0, 0.0, 1.0], N)
    gate_dist = rng.uniform(0.0, 1.0, N)
    obs_side = rng.choice([-1.0, 0.0, 1.0], N)
    obs_dist = rng.uniform(0.0, 1.0, N)

    X = np.column_stack([lat, gate_side, gate_dist, obs_side, obs_dist])
    # Optimal racing behavioral cloning teacher: steer toward upcoming gate, dodge close obstacles, jump if blocked
    target_lat = np.where(gate_dist < 0.65, gate_side * 0.65, 0.0)
    avoid = np.where((obs_dist < 0.32) & (np.abs(lat - obs_side * 0.5) < 0.45), -obs_side * 0.9, 0.0)
    steer = np.clip((target_lat - lat) * 1.4 + avoid, -1.0, 1.0)
    boost = np.where((obs_dist > 0.35) & (np.abs(steer) < 0.45), 0.85, -0.4)
    jump = np.where((obs_dist < 0.22) & (np.abs(lat - obs_side * 0.3) < 0.35), 0.90, -0.90)
    Y = np.column_stack([steer, boost, jump])

    checkpoints = {}
    scores = {}
    for tier, iters in [("easy", 10), ("medium", 40), ("hard", 150)]:
        mlp = MLPRegressor(
            hidden_layer_sizes=(32, 32),
            activation="tanh",
            max_iter=iters,
            learning_rate_init=0.008,
            random_state=42,
        )
        mlp.fit(X[:3200], Y[:3200])
        pred = mlp.predict(X[3200:])
        r2 = round(float(r2_score(Y[3200:], pred)), 4)
        checkpoints[tier] = export_mlp(mlp)
        scores[tier] = r2
    return checkpoints, scores


def main():
    heron_ckpt, heron_r2 = train_heron_policy()
    rival_ckpt, rival_r2 = train_race_rival_policy()

    out = {
        "architecture": "2x32_tanh_mlp_gdscript",
        "heron_policy": heron_ckpt,
        "race_rival_policy": rival_ckpt,
        "validation_r2": {"heron": heron_r2, "race_rival": rival_r2},
    }
    (GODOT_DATA / "ml_agents_policy.json").write_text(
        json.dumps(out, ensure_ascii=False), encoding="utf-8"
    )
    (ML_DIR / "agents_metrics.json").write_text(
        json.dumps({"heron_r2": heron_r2, "race_rival_r2": rival_r2}, indent=2), encoding="utf-8"
    )
    print("OK Trained & exported 2x32 MLP Heron & Race Rival checkpoints:")
    print("  Heron R2:", heron_r2)
    print("  Rival R2:", rival_r2)


if __name__ == "__main__":
    main()
